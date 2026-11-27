#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Database and CPM1 API interaction (CPMNuker class).
"""

import sqlite3
import time
import json
import asyncio
import aiohttp
import random
import hashlib
import copy
import requests
from copy import deepcopy
from typing import Any, Dict, List, Optional, Tuple, Callable

from config import (
    FK, LOAD_URL, SAVE_URL, RANK_URL, MAX_MONEY, MAX_COIN, GAME_HEADERS
)
from encryption import (
    decrypt_player_record,
    build_payload,
    FIELD_MAPPING,
)
from cpm1_api import (
    verify_user, cpm1_api, cpm1_get_garage_slot, get_existing_car_ids,
    cpm1_get_cars, SOURCE_ACCOUNT
)


class CPMNuker:
    def __init__(self, db_path: str = "cpm_tokens.db"):
        self.db_path = db_path
        self.cache: Dict[str, Dict[str, Any]] = {}
        self._init_db()
        self._api_client = None

    def _init_db(self):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as c:
            c.execute("""CREATE TABLE IF NOT EXISTS tokens (
                user_id INTEGER PRIMARY KEY,
                auth_token TEXT,
                email TEXT,
                password TEXT,
                refresh_token TEXT,
                firebase_uid TEXT,
                token_expires_at REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")
            c.execute("""CREATE TABLE IF NOT EXISTS user_data (
                cache_key TEXT PRIMARY KEY,
                email TEXT,
                data_json TEXT,
                saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")
            c.execute("""CREATE TABLE IF NOT EXISTS backups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                label TEXT,
                data_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")
            for stmt in (
                "ALTER TABLE tokens ADD COLUMN firebase_uid TEXT",
                "ALTER TABLE tokens ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
                "ALTER TABLE user_data ADD COLUMN saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
            ):
                try:
                    c.execute(stmt)
                except Exception:
                    pass
            c.commit()

    def _ck(self, uid: int, email: Optional[str] = None) -> str:
        if email:
            return f"{uid}_{email}"
        td = self.get_token_data(uid)
        return f"{uid}_{td['email']}" if td and td.get("email") else str(uid)

    def save_token(self, uid: int, auth: str, email: str, pw: Optional[str] = None,
                   rt: Optional[str] = None, fuid: Optional[str] = None):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as c:
            c.execute("""INSERT OR REPLACE INTO tokens
                (user_id, auth_token, email, password, refresh_token, firebase_uid, token_expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (uid, auth, email, pw, rt, fuid, time.time() + 3600))
            c.commit()

    def get_token_data(self, uid: int) -> Optional[Dict[str, Any]]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as c:
            row = c.execute("""SELECT auth_token, email, password, refresh_token, firebase_uid, token_expires_at
                               FROM tokens WHERE user_id=?""", (uid,)).fetchone()
        if not row:
            return None
        return {
            "auth_token": row[0], "email": row[1], "password": row[2],
            "refresh_token": row[3], "firebase_uid": row[4], "token_expires_at": row[5]
        }

    def get_token(self, uid: int) -> Optional[Dict[str, str]]:
        td = self.get_token_data(uid)
        return {"auth_token": td["auth_token"], "email": td["email"]} if td else None

    def update_token(self, uid: int, auth: str, rt: Optional[str] = None):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as c:
            if rt:
                c.execute("UPDATE tokens SET auth_token=?, refresh_token=?, token_expires_at=? WHERE user_id=?",
                          (auth, rt, time.time() + 3600, uid))
            else:
                c.execute("UPDATE tokens SET auth_token=?, token_expires_at=? WHERE user_id=?",
                          (auth, time.time() + 3600, uid))
            c.commit()

    def delete_token(self, uid: int):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as c:
            c.execute("DELETE FROM tokens WHERE user_id=?", (uid,))
            c.commit()
        for key in [k for k in self.cache if k.startswith(str(uid))]:
            del self.cache[key]

    def is_expired(self, uid: int) -> bool:
        td = self.get_token_data(uid)
        return not td or not td.get("token_expires_at") or td["token_expires_at"] < time.time()

    def get_record(self, uid: int, email: Optional[str] = None) -> Dict[str, Any]:
        ck = self._ck(uid, email)
        if ck not in self.cache:
            with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as c:
                row = c.execute("SELECT data_json FROM user_data WHERE cache_key=?", (ck,)).fetchone()
            if row:
                try:
                    self.cache[ck] = json.loads(row[0])
                except Exception:
                    pass
        return self.cache.get(ck, {})

    def set_record(self, uid: int, data: Dict[str, Any], email: Optional[str] = None):
        ck = self._ck(uid, email)
        self.cache[ck] = data
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as c:
            c.execute("INSERT OR REPLACE INTO user_data (cache_key, email, data_json) VALUES (?, ?, ?)",
                      (ck, email, json.dumps(data)))
            c.commit()

    async def _post(self, url: str, payload: Dict[str, Any], headers: Dict[str, str]) -> Optional[Dict[str, Any]]:
        try:
            clean_headers = {k: v for k, v in headers.items() if k.lower() != "host"}
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession(timeout=timeout, connector=aiohttp.TCPConnector(ssl=False)) as s:
                async with s.post(url, json=payload, headers=clean_headers) as resp:
                    text = await resp.text()
                    try:
                        return json.loads(text)
                    except Exception:
                        return {"raw": text, "status": resp.status}
        except Exception as exc:
            print(f"HTTP error: {exc}")
            return None

    async def login(self, email: str, password: str) -> Dict[str, Any]:
        url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FK}"
        headers = {
            "Accept": "*/*",
            "Accept-Encoding": "gzip",
            "Content-Type": "application/json",
            "User-Agent": "UnityPlayer/2022.3.62f2 (UnityWebRequest/1.0, libcurl/8.10.1-DEV)",
            "X-Unity-Version": "2022.3.62f2",
        }
        payload = {"email": email, "password": password, "returnSecureToken": True, "clientType": "CLIENT_TYPE_ANDROID"}
        result = await self._post(url, payload, headers)
        if not result:
            return {"ok": False, "message": "NETWORK_ERROR"}
        if "idToken" in result:
            return {
                "ok": True,
                "message": "OK",
                "auth": result["idToken"],
                "refresh_token": result.get("refreshToken", ""),
                "firebase_uid": result.get("localId", ""),
            }
        err = str(result.get("error", {}).get("message", "")).upper()
        for key in ["EMAIL_NOT_FOUND", "INVALID_PASSWORD", "INVALID_LOGIN_CREDENTIALS", "TOO_MANY_ATTEMPTS", "USER_DISABLED", "INVALID_EMAIL"]:
            if key in err:
                return {"ok": False, "message": key}
        return {"ok": False, "message": f"LOGIN_FAILED: {err[:80]}"}

    async def account_login(self, email: str, password: str) -> Dict[str, Any]:
        try:
            url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FK}"
            payload = {
                "email": email,
                "password": password,
                "returnSecureToken": True,
                "clientType": "CLIENT_TYPE_ANDROID"
            }
            response = requests.post(url, json=payload, timeout=30)
            data = response.json()

            if "idToken" in data:
                return {
                    "ok": True,
                    "auth": data["idToken"],
                    "refresh_token": data.get("refreshToken", ""),
                    "firebase_uid": data.get("localId", ""),
                }
            else:
                error_msg = data.get("error", {}).get("message", "")
                if "EMAIL_NOT_FOUND" in error_msg or "INVALID_EMAIL" in error_msg:
                    return {"ok": False, "message": "EMAIL_NOT_FOUND"}
                elif "INVALID_PASSWORD" in error_msg:
                    return {"ok": False, "message": "INVALID_PASSWORD"}
                elif "TOO_MANY_ATTEMPTS" in error_msg:
                    return {"ok": False, "message": "TOO_MANY_ATTEMPTS"}
                else:
                    return {"ok": False, "message": error_msg}
        except Exception as e:
            return {"ok": False, "message": str(e)}

    async def register_account(self, email: str, password: str) -> Dict[str, Any]:
        try:
            url = f"https://identitytoolkit.googleapis.com/v1/accounts:signUp?key={FK}"
            payload = {
                "email": email,
                "password": password,
                "returnSecureToken": True,
                "clientType": "CLIENT_TYPE_ANDROID"
            }
            response = requests.post(url, json=payload, timeout=30)
            data = response.json()

            if "idToken" not in data:
                error_msg = data.get("error", {}).get("message", "")
                if "EMAIL_EXISTS" in error_msg:
                    return {"ok": False, "message": "EMAIL_ALREADY_EXISTS"}
                elif "WEAK_PASSWORD" in error_msg:
                    return {"ok": False, "message": "WEAK_PASSWORD"}
                elif "INVALID_EMAIL" in error_msg:
                    return {"ok": False, "message": "INVALID_EMAIL"}
                else:
                    return {"ok": False, "message": error_msg}

            auth_token = data["idToken"]
            firebase_uid = data.get("localId", "")
            refresh_token = data.get("refreshToken", "")

            hash_obj = hashlib.md5(firebase_uid.encode())
            web_uid = int(hash_obj.hexdigest()[:12], 16)

            self.save_token(web_uid, auth_token, email, password, refresh_token, firebase_uid)

            init_result = await self.force_init_account(web_uid)
            if not init_result.get("ok"):
                print(f"⚠️ Init warning for {email}: {init_result.get('message')}")

            return {
                "ok": True,
                "message": "Account created successfully!",
                "auth": auth_token,
                "refresh_token": refresh_token,
                "firebase_uid": firebase_uid
            }
        except Exception as e:
            return {"ok": False, "message": f"Registration error: {str(e)}"}

    # ========================================================================
    # ==================== КЛОНИРОВАНИЕ АККАУНТА =============================
    # ========================================================================

    async def clone_account_full(self,
                                 source_email: str,
                                 source_password: str,
                                 target_email: str,
                                 target_password: str,
                                 include_cars: bool = True,
                                 include_local_id: bool = False,
                                 progress_callback: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
        def report(msg):
            if progress_callback:
                try:
                    progress_callback(msg)
                except Exception:
                    pass
            print(f"[CLONE] {msg}")

        if source_email.strip().lower() == target_email.strip().lower():
            return {"ok": False, "message": "Source and target accounts are the same!"}

        try:
            report("Logging into source...")
            src = await self.login(source_email, source_password)
            if not src.get("ok"):
                return {"ok": False, "message": f"Source login failed: {src.get('message')}"}

            src_auth = src["auth"]
            src_fuid = src.get("firebase_uid", "")
            if not src_fuid:
                return {"ok": False, "message": "Source firebase_uid missing"}

            report("Loading source record...")
            src_raw = await self._post(
                LOAD_URL,
                {"data": None},
                {**GAME_HEADERS, "Authorization": f"Bearer {src_auth}"}
            )
            if not src_raw or not src_raw.get("result"):
                return {"ok": False, "message": "Failed to load source data"}

            src_decoded = decrypt_player_record(
                src_raw["result"], src_fuid, source_password, source_email
            )
            if not src_decoded.get("success"):
                return {"ok": False, "message": f"Decrypt failed: {src_decoded.get('message')}"}

            source_record = src_decoded.get("record")
            if not source_record or source_record.get("Name") is None:
                return {"ok": False, "message": "Source record is empty"}

            report("Logging into target...")
            tgt = await self.login(target_email, target_password)
            if not tgt.get("ok"):
                return {"ok": False, "message": f"Target login failed: {tgt.get('message')}"}

            tgt_auth = tgt["auth"]
            tgt_fuid = tgt.get("firebase_uid", "")
            if not tgt_fuid:
                return {"ok": False, "message": "Target firebase_uid missing"}

            # ШАГ 1: Name + money + coin
            report("Step 1: Name + money + coin...")
            ok, msg = await self._send(
                tgt_auth,
                {
                    "Name": source_record.get("Name", ""),
                    "money": source_record.get("money", 0),
                    "coin": source_record.get("coin", 0),
                },
                tgt_fuid, original=None,
                force_fields={"Name", "money", "coin"}
            )
            if not ok:
                return {"ok": False, "message": f"Step 1 failed: {msg}"}
            report("Step 1 OK")

            # ШАГ 2: localID (опционально)
            if include_local_id:
                src_local_id = source_record.get("localID", "")
                if src_local_id:
                    report(f"Step 2: localID ({src_local_id})...")
                    ok, msg = await self._send(
                        tgt_auth, {"localID": src_local_id}, tgt_fuid,
                        original=None, force_fields={"localID"}
                    )
                    report("Step 2 OK" if ok else f"Step 2 skipped: {msg}")
            else:
                report("Step 2 skipped (localID not cloned)")

            # ШАГ 3: прогресс
            report("Step 3: levels + floats + integers...")
            progress_record = {}
            progress_fields = set()

            if source_record.get("LevelsDoneTime"):
                progress_record["LevelsDoneTime"] = source_record["LevelsDoneTime"]
                progress_fields.add("LevelsDoneTime")
            if source_record.get("floats"):
                progress_record["floats"] = source_record["floats"]
                progress_fields.add("floats")
            if source_record.get("integers"):
                progress_record["integers"] = source_record["integers"]
                progress_fields.add("integers")

            if progress_fields:
                ok, msg = await self._send(
                    tgt_auth, progress_record, tgt_fuid,
                    original=None, force_fields=progress_fields
                )
                report("Step 3 OK" if ok else f"Step 3 failed: {msg}")
            else:
                report("Step 3 skipped (nothing to send)")

            # ШАГ 4: инвентарь и косметика
            report("Step 4: inventory + cosmetics...")
            inventory = {}
            inv_fields = set()

            candidates = {
                "boughtFsos": source_record.get("boughtFsos"),
                "favouriteWheels": source_record.get("favouriteWheels"),
                "favouriteVinyls": source_record.get("favouriteVinyls"),
                "favouriteEmojis": source_record.get("favouriteEmojis"),
                "animations": source_record.get("animations"),
                "emojiPacks": source_record.get("emojiPacks"),
                "wheels": source_record.get("wheels"),
                "boughtPoliceLights": source_record.get("boughtPoliceLights"),
                "boughtPoliceSirens": source_record.get("boughtPoliceSirens"),
                "allData": source_record.get("allData"),
                "flags": source_record.get("flags"),
            }
            for k, v in candidates.items():
                if v not in (None, [], {}, ""):
                    inventory[k] = v
                    inv_fields.add(k)

            if inv_fields:
                ok, msg = await self._send(
                    tgt_auth, inventory, tgt_fuid,
                    original=None, force_fields=inv_fields
                )
                report("Step 4 OK" if ok else f"Step 4 failed: {msg}")
            else:
                report("Step 4 skipped (nothing to send)")

            # ШАГ 5: одежда
            report("Step 5: equipment (male + female)...")
            equipment = {}
            eq_fields = set()

            if source_record.get("personEquipmentsMale"):
                equipment["personEquipmentsMale"] = source_record["personEquipmentsMale"]
                eq_fields.add("personEquipmentsMale")
            if source_record.get("personEquipmentsFemale"):
                equipment["personEquipmentsFemale"] = source_record["personEquipmentsFemale"]
                eq_fields.add("personEquipmentsFemale")

            if eq_fields:
                ok, msg = await self._send(
                    tgt_auth, equipment, tgt_fuid,
                    original=None, force_fields=eq_fields
                )
                report("Step 5 OK" if ok else f"Step 5 failed: {msg}")
            else:
                report("Step 5 skipped (nothing to send)")

            # ШАГ 6: МАШИНЫ (через car_clone)
            cars_message = "Cars skipped"
            if include_cars:
                report("Step 6: cloning cars with designs...")

                cars_result = await self.clone_cars_with_designs(
                    source_email, source_password, target_email, target_password,
                    progress_callback=None
                )

                if cars_result.get("ok"):
                    cars_message = cars_result.get("message", "Cars cloned")
                    report(f"Step 6 OK: {cars_message}")
                else:
                    cars_message = f"Cars failed: {cars_result.get('message')}"
                    report(f"Step 6 failed: {cars_message}")
            else:
                report("Step 6 skipped (include_cars=False)")

            return {
                "ok": True,
                "message": f"Account cloned. {cars_message}"
            }

        except Exception as e:
            import traceback
            traceback.print_exc()
            return {"ok": False, "message": f"Clone error: {str(e)}"}"idToken" not in data:
                error_msg = data.get("error", {}).get("message", "")
                if "EMAIL_EXISTS" in error_msg:
                    return {"ok": False, "message": "EMAIL_ALREADY_EXISTS"}
                elif "WEAK_PASSWORD" in error_msg:
                    return {"ok": False, "message": "WEAK_PASSWORD"}
                elif "INVALID_EMAIL" in error_msg:
                    return {"ok": False, "message": "INVALID_EMAIL"}
                else:
                    return {"ok": False, "message": error_msg}

            auth_token = data["idToken"]
            firebase_uid = data.get("localId", "")
            refresh_token = data.get("refreshToken", "")

            hash_obj = hashlib.md5(firebase_uid.encode())
            web_uid = int(hash_obj.hexdigest()[:12], 16)

            self.save_token(web_uid, auth_token, email, password, refresh_token, firebase_uid)

            init_result = await self.force_init_account(web_uid)
            if not init_result.get("ok"):
                print(f"⚠️ Init warning for {email}: {init_result.get('message')}")

            return {
                "ok": True,
                "message": "Account created successfully!",
                "auth": auth_token,
                "refresh_token": refresh_token,
                "firebase_uid": firebase_uid
            }
        except Exception as e:
            return {"ok": False, "message": f"Registration error: {str(e)}"}

    # ========================================================================
    # ==================== КЛОНИРОВАНИЕ АККАУНТА =============================
    # ========================================================================

    async def clone_account_full(self,
                                 source_email: str,
                                 source_password: str,
                                 target_email: str,
                                 target_password: str,
                                 include_cars: bool = True,
                                 include_local_id: bool = False,
                                 progress_callback: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
        def report(msg):
            if progress_callback:
                try:
                    progress_callback(msg)
                except Exception:
                    pass
            print(f"[CLONE] {msg}")

        if source_email.strip().lower() == target_email.strip().lower():
            return {"ok": False, "message": "Source and target accounts are the same!"}

        try:
            report("Logging into source...")
            src = await self.login(source_email, source_password)
            if not src.get("ok"):
                return {"ok": False, "message": f"Source login failed: {src.get('message')}"}

            src_auth = src["auth"]
            src_fuid = src.get("firebase_uid", "")
            if not src_fuid:
                return {"ok": False, "message": "Source firebase_uid missing"}

            report("Loading source record...")
            src_raw = await self._post(
                LOAD_URL,
                {"data": None},
                {**GAME_HEADERS, "Authorization": f"Bearer {src_auth}"}
            )
            if not src_raw or not src_raw.get("result"):
                return {"ok": False, "message": "Failed to load source data"}

            src_decoded = decrypt_player_record(
                src_raw["result"], src_fuid, source_password, source_email
            )
            if not src_decoded.get("success"):
                return {"ok": False, "message": f"Decrypt failed: {src_decoded.get('message')}"}

            source_record = src_decoded.get("record")
            if not source_record or source_record.get("Name") is None:
                return {"ok": False, "message": "Source record is empty"}

            report("Logging into target...")
            tgt = await self.login(target_email, target_password)
            if not tgt.get("ok"):
                return {"ok": False, "message": f"Target login failed: {tgt.get('message')}"}

            tgt_auth = tgt["auth"]
            tgt_fuid = tgt.get("firebase_uid", "")
            if not tgt_fuid:
                return {"ok": False, "message": "Target firebase_uid missing"}

            # ШАГ 1: Name + money + coin
            report("Step 1: Name + money + coin...")
            ok, msg = await self._send(
                tgt_auth,
                {
                    "Name": source_record.get("Name", ""),
                    "money": source_record.get("money", 0),
                    "coin": source_record.get("coin", 0),
                },
                tgt_fuid, original=None,
                force_fields={"Name", "money", "coin"}
            )
            if not ok:
                return {"ok": False, "message": f"Step 1 failed: {msg}"}
            report("Step 1 OK")

            # ШАГ 2: localID (опционально)
            if include_local_id:
                src_local_id = source_record.get("localID", "")
                if src_local_id:
                    report(f"Step 2: localID ({src_local_id})...")
                    ok, msg = await self._send(
                        tgt_auth, {"localID": src_local_id}, tgt_fuid,
                        original=None, force_fields={"localID"}
                    )
                    report("Step 2 OK" if ok else f"Step 2 skipped: {msg}")
            else:
                report("Step 2 skipped (localID not cloned)")

            # ШАГ 3: прогресс
            report("Step 3: levels + floats + integers...")
            progress_record = {}
            progress_fields = set()

            if source_record.get("LevelsDoneTime"):
                progress_record["LevelsDoneTime"] = source_record["LevelsDoneTime"]
                progress_fields.add("LevelsDoneTime")
            if source_record.get("floats"):
                progress_record["floats"] = source_record["floats"]
                progress_fields.add("floats")
            if source_record.get("integers"):
                progress_record["integers"] = source_record["integers"]
                progress_fields.add("integers")

            if progress_fields:
                ok, msg = await self._send(
                    tgt_auth, progress_record, tgt_fuid,
                    original=None, force_fields=progress_fields
                )
                report("Step 3 OK" if ok else f"Step 3 failed: {msg}")
            else:
                report("Step 3 skipped (nothing to send)")

            # ШАГ 4: инвентарь и косметика
            report("Step 4: inventory + cosmetics...")
            inventory = {}
            inv_fields = set()

            candidates = {
                "boughtFsos": source_record.get("boughtFsos"),
                "favouriteWheels": source_record.get("favouriteWheels"),
                "favouriteVinyls": source_record.get("favouriteVinyls"),
                "favouriteEmojis": source_record.get("favouriteEmojis"),
                "animations": source_record.get("animations"),
                "emojiPacks": source_record.get("emojiPacks"),
                "wheels": source_record.get("wheels"),
                "boughtPoliceLights": source_record.get("boughtPoliceLights"),
                "boughtPoliceSirens": source_record.get("boughtPoliceSirens"),
                "allData": source_record.get("allData"),
                "flags": source_record.get("flags"),
            }
            for k, v in candidates.items():
                if v not in (None, [], {}, ""):
                    inventory[k] = v
                    inv_fields.add(k)

            if inv_fields:
                ok, msg = await self._send(
                    tgt_auth, inventory, tgt_fuid,
                    original=None, force_fields=inv_fields
                )
                report("Step 4 OK" if ok else f"Step 4 failed: {msg}")
            else:
                report("Step 4 skipped (nothing to send)")

            # ШАГ 5: одежда
            report("Step 5: equipment (male + female)...")
            equipment = {}
            eq_fields = set()

            if source_record.get("personEquipmentsMale"):
                equipment["personEquipmentsMale"] = source_record["personEquipmentsMale"]
                eq_fields.add("personEquipmentsMale")
            if source_record.get("personEquipmentsFemale"):
                equipment["personEquipmentsFemale"] = source_record["personEquipmentsFemale"]
                eq_fields.add("personEquipmentsFemale")

            if eq_fields:
                ok, msg = await self._send(
                    tgt_auth, equipment, tgt_fuid,
                    original=None, force_fields=eq_fields
                )
                report("Step 5 OK" if ok else f"Step 5 failed: {msg}")
            else:
                report("Step 5 skipped (nothing to send)")

            # ШАГ 6: МАШИНЫ (через car_clone)
            cars_message = "Cars skipped"
            if include_cars:
                report("Step 6: cloning cars with designs...")

                cars_result = await self.clone_cars_with_designs(
                    source_email, source_password, target_email, target_password,
                    progress_callback=None
                )

                if cars_result.get("ok"):
                    cars_message = cars_result.get("message", "Cars cloned")
                    report(f"Step 6 OK: {cars_message}")
                else:
                    cars_message = f"Cars failed: {cars_result.get('message')}"
                    report(f"Step 6 failed: {cars_message}")
            else:
                report("Step 6 skipped (include_cars=False)")

            return {
                "ok": True,
                "message": f"Account cloned. {cars_message}"
            }

        except Exception as e:
            import traceback
            traceback.print_exc()
            return {"ok": False, "message": f"Clone error: {str(e)}"}"idToken" not in data:
                error_msg = data.get("error", {}).get("message", "")
                if "EMAIL_EXISTS" in error_msg:
                    return {"ok": False, "message": "EMAIL_ALREADY_EXISTS"}
                elif "WEAK_PASSWORD" in error_msg:
                    return {"ok": False, "message": "WEAK_PASSWORD"}
                elif "INVALID_EMAIL" in error_msg:
                    return {"ok": False, "message": "INVALID_EMAIL"}
                else:
                    return {"ok": False, "message": error_msg}

            auth_token = data["idToken"]
            firebase_uid = data.get("localId", "")
            refresh_token = data.get("refreshToken", "")

            hash_obj = hashlib.md5(firebase_uid.encode())
            web_uid = int(hash_obj.hexdigest()[:12], 16)

            self.save_token(web_uid, auth_token, email, password, refresh_token, firebase_uid)

            init_result = await self.force_init_account(web_uid)
            if not init_result.get("ok"):
                print(f"⚠️ Init warning for {email}: {init_result.get('message')}")

            return {
                "ok": True,
                "message": "Account created successfully!",
                "auth": auth_token,
                "refresh_token": refresh_token,
                "firebase_uid": firebase_uid
            }
        except Exception as e:
            return {"ok": False, "message": f"Registration error: {str(e)}"}

    # ========================================================================
    # ==================== КЛОНИРОВАНИЕ АККАУНТА =============================
    # ========================================================================

    async def clone_account_full(self,
                                 source_email: str,
                                 source_password: str,
                                 target_email: str,
                                 target_password: str,
                                 include_cars: bool = True,
                                 include_local_id: bool = False,
                                 progress_callback: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
        def report(msg):
            if progress_callback:
                try:
                    progress_callback(msg)
                except Exception:
                    pass
            print(f"[CLONE] {msg}")

        if source_email.strip().lower() == target_email.strip().lower():
            return {"ok": False, "message": "Source and target accounts are the same!"}

        try:
            report("Logging into source...")
            src = await self.login(source_email, source_password)
            if not src.get("ok"):
                return {"ok": False, "message": f"Source login failed: {src.get('message')}"}

            src_auth = src["auth"]
            src_fuid = src.get("firebase_uid", "")
            if not src_fuid:
                return {"ok": False, "message": "Source firebase_uid missing"}

            report("Loading source record...")
            src_raw = await self._post(
                LOAD_URL,
                {"data": None},
                {**GAME_HEADERS, "Authorization": f"Bearer {src_auth}"}
            )
            if not src_raw or not src_raw.get("result"):
                return {"ok": False, "message": "Failed to load source data"}

            src_decoded = decrypt_player_record(
                src_raw["result"], src_fuid, source_password, source_email
            )
            if not src_decoded.get("success"):
                return {"ok": False, "message": f"Decrypt failed: {src_decoded.get('message')}"}

            source_record = src_decoded.get("record")
            if not source_record or source_record.get("Name") is None:
                return {"ok": False, "message": "Source record is empty"}

            report("Logging into target...")
            tgt = await self.login(target_email, target_password)
            if not tgt.get("ok"):
                return {"ok": False, "message": f"Target login failed: {tgt.get('message')}"}

            tgt_auth = tgt["auth"]
            tgt_fuid = tgt.get("firebase_uid", "")
            if not tgt_fuid:
                return {"ok": False, "message": "Target firebase_uid missing"}

            # ШАГ 1: Name + money + coin
            report("Step 1: Name + money + coin...")
            ok, msg = await self._send(
                tgt_auth,
                {
                    "Name": source_record.get("Name", ""),
                    "money": source_record.get("money", 0),
                    "coin": source_record.get("coin", 0),
                },
                tgt_fuid, original=None,
                force_fields={"Name", "money", "coin"}
            )
            if not ok:
                return {"ok": False, "message": f"Step 1 failed: {msg}"}
            report("Step 1 OK")

            # ШАГ 2: localID (опционально)
            if include_local_id:
                src_local_id = source_record.get("localID", "")
                if src_local_id:
                    report(f"Step 2: localID ({src_local_id})...")
                    ok, msg = await self._send(
                        tgt_auth, {"localID": src_local_id}, tgt_fuid,
                        original=None, force_fields={"localID"}
                    )
                    report("Step 2 OK" if ok else f"Step 2 skipped: {msg}")
            else:
                report("Step 2 skipped (localID not cloned)")

            # ШАГ 3: прогресс
            report("Step 3: levels + floats + integers...")
            progress_record = {}
            progress_fields = set()

            if source_record.get("LevelsDoneTime"):
                progress_record["LevelsDoneTime"] = source_record["LevelsDoneTime"]
                progress_fields.add("LevelsDoneTime")
            if source_record.get("floats"):
                progress_record["floats"] = source_record["floats"]
                progress_fields.add("floats")
            if source_record.get("integers"):
                progress_record["integers"] = source_record["integers"]
                progress_fields.add("integers")

            if progress_fields:
                ok, msg = await self._send(
                    tgt_auth, progress_record, tgt_fuid,
                    original=None, force_fields=progress_fields
                )
                report("Step 3 OK" if ok else f"Step 3 failed: {msg}")
            else:
                report("Step 3 skipped (nothing to send)")

            # ШАГ 4: инвентарь и косметика
            report("Step 4: inventory + cosmetics...")
            inventory = {}
            inv_fields = set()

            candidates = {
                "boughtFsos": source_record.get("boughtFsos"),
                "favouriteWheels": source_record.get("favouriteWheels"),
                "favouriteVinyls": source_record.get("favouriteVinyls"),
                "favouriteEmojis": source_record.get("favouriteEmojis"),
                "animations": source_record.get("animations"),
                "emojiPacks": source_record.get("emojiPacks"),
                "wheels": source_record.get("wheels"),
                "boughtPoliceLights": source_record.get("boughtPoliceLights"),
                "boughtPoliceSirens": source_record.get("boughtPoliceSirens"),
                "allData": source_record.get("allData"),
                "flags": source_record.get("flags"),
            }
            for k, v in candidates.items():
                if v not in (None, [], {}, ""):
                    inventory[k] = v
                    inv_fields.add(k)

            if inv_fields:
                ok, msg = await self._send(
                    tgt_auth, inventory, tgt_fuid,
                    original=None, force_fields=inv_fields
                )
                report("Step 4 OK" if ok else f"Step 4 failed: {msg}")
            else:
                report("Step 4 skipped (nothing to send)")

            # ШАГ 5: одежда
            report("Step 5: equipment (male + female)...")
            equipment = {}
            eq_fields = set()

            if source_record.get("personEquipmentsMale"):
                equipment["personEquipmentsMale"] = source_record["personEquipmentsMale"]
                eq_fields.add("personEquipmentsMale")
            if source_record.get("personEquipmentsFemale"):
                equipment["personEquipmentsFemale"] = source_record["personEquipmentsFemale"]
                eq_fields.add("personEquipmentsFemale")

            if eq_fields:
                ok, msg = await self._send(
                    tgt_auth, equipment, tgt_fuid,
                    original=None, force_fields=eq_fields
                )
                report("Step 5 OK" if ok else f"Step 5 failed: {msg}")
            else:
                report("Step 5 skipped (nothing to send)")

            # ШАГ 6: МАШИНЫ (через car_clone)
            cars_message = "Cars skipped"
            if include_cars:
                report("Step 6: cloning cars with designs...")

                cars_result = await self.clone_cars_with_designs(
                    source_email, source_password, target_email, target_password,
                    progress_callback=None
                )

                if cars_result.get("ok"):
                    cars_message = cars_result.get("message", "Cars cloned")
                    report(f"Step 6 OK: {cars_message}")
                else:
                    cars_message = f"Cars failed: {cars_result.get('message')}"
                    report(f"Step 6 failed: {cars_message}")
            else:
                report("Step 6 skipped (include_cars=False)")

            return {
                "ok": True,
                "message": f"Account cloned. {cars_message}"
            }

        except Exception as e:
            import traceback
            traceback.print_exc()
            return {"ok": False, "message": f"Clone error: {str(e)}"}

    async def clone_cars_with_designs(self,
                                      source_email: str,
                                      source_password: str,
                                      target_email: str,
                                      target_password: str,
                                      progress_callback: Optional[Callable[[int, int, int, int], None]] = None,
                                      cpm_id: Optional[str] = None) -> Dict[str, Any]:
        import car_clone

        def report(msg):
            print(f"[CLONE_CARS] {msg}")

        try:
            report("Logging into source...")
            src = await self.login(source_email, source_password)
            if not src.get("ok"):
                return {"ok": False, "message": f"Source login failed: {src.get('message')}"}

            src_token = src["auth"]
            src_uid = src.get("firebase_uid", "")

            report("Loading source cars...")
            src_cars_result = car_clone.fetch_cars(src_token)
            if not src_cars_result.get("success"):
                return {"ok": False, "message": f"Fetch source cars failed: {src_cars_result.get('error')}"}
            source_cars = src_cars_result["cars"]
            if not source_cars:
                return {"ok": False, "message": "Source has no cars"}
            report(f"Source has {len(source_cars)} cars")

            report("Logging into target...")
            tgt = await self.login(target_email, target_password)
            if not tgt.get("ok"):
                return {"ok": False, "message": f"Target login failed: {tgt.get('message')}"}

            tgt_token = tgt["auth"]
            tgt_uid = tgt.get("firebase_uid", "")

            if not cpm_id:
                try:
                    tgt_raw = await self._post(
                        LOAD_URL,
                        {"data": None},
                        {**GAME_HEADERS, "Authorization": f"Bearer {tgt_token}"}
                    )
                    if tgt_raw and tgt_raw.get("result"):
                        tgt_decoded = decrypt_player_record(
                            tgt_raw["result"], tgt_uid, target_password, target_email
                        )
                        if tgt_decoded.get("success"):
                            tgt_record = tgt_decoded.get("record") or {}
                            cpm_id = car_clone.resolve_cpm_id(tgt_record)
                except Exception as e:
                    print(f"[CLONE_CARS] target cpm_id lookup failed: {e}")

            if not cpm_id:
                try:
                    src_raw = await self._post(
                        LOAD_URL,
                        {"data": None},
                        {**GAME_HEADERS, "Authorization": f"Bearer {src_token}"}
                    )
                    if src_raw and src_raw.get("result"):
                        src_decoded = decrypt_player_record(
                            src_raw["result"], src_uid, source_password, source_email
                        )
                        if src_decoded.get("success"):
                            cpm_id = car_clone.resolve_cpm_id(src_decoded.get("record") or {})
                except Exception as e:
                    print(f"[CLONE_CARS] source cpm_id lookup failed: {e}")

            if not cpm_id:
                cpm_id = car_clone.resolve_cpm_id({})

            report(f"Using cpm_id={cpm_id}")

            def sync_progress(done, total, ok, fail):
                if progress_callback:
                    try:
                        progress_callback(done, total, ok, fail)
                    except Exception:
                        pass

            def sync_login(email, password):
                url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FK}"
                payload = {"email": email, "password": password, "returnSecureToken": True, "clientType": "CLIENT_TYPE_ANDROID"}
                try:
                    r = requests.post(url, json=payload, timeout=30)
                    if r.status_code == 200:
                        d = r.json()
                        return {"ok": True, "auth": d.get("idToken"), "firebase_uid": d.get("localId", "")}
                    return {"ok": False, "message": r.text[:120]}
                except Exception as e:
                    return {"ok": False, "message": str(e)[:120]}

            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None,
                lambda: car_clone.clone_cars_sync(
                    tgt_email=target_email,
                    tgt_password=target_password,
                    src_cars_to_clone=source_cars,
                    src_uid=src_uid,
                    tgt_token=tgt_token,
                    tgt_uid=tgt_uid,
                    cpm_id=cpm_id,
                    progress_cb=sync_progress,
                    max_workers=5,
                    login_fn=sync_login,
                )
            )

            if result.get("success"):
                return {
                    "ok": True,
                    "message": f"Cloned {result.get('ok')}/{result.get('total')} cars (cpm_id={result.get('cpm_id')})",
                    "success": result.get("ok", 0),
                    "fail": result.get("fail", 0),
                    "total": result.get("total", 0),
                    "skipped": 0,
                    "actual": result.get("ok", 0),
                    "failed_ids": result.get("failed", []),
                }
            return {
                "ok": False,
                "message": f"Clone failed at {result.get('stage')}: {result.get('error')}",
                "success": result.get("ok", 0),
                "fail": result.get("fail", 0),
                "total": result.get("total", 0),
                "skipped": 0,
                "actual": result.get("ok", 0),
            }

        except Exception as e:
            import traceback
            traceback.print_exc()
            return {"ok": False, "message": f"Clone cars error: {e}"}

    # ========================================================================
    # ==================== ПЕРЕНОС ВИНИЛОВ ===================================
    # ========================================================================
    async def transfer_vinyl(self, uid: int, source_car_id: int, target_car_id: int) -> Dict[str, Any]:
        import car_clone

        await self.load(uid)
        td = self.get_token_data(uid)
        if not td:
            return {"ok": False, "message": "Token not found"}

        email = td.get("email")
        password = td.get("password")
        firebase_uid = td.get("firebase_uid", "")

        if not email or not password:
            return {"ok": False, "message": "Missing credentials"}

        def sync_login(em, pw):
            url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FK}"
            payload = {"email": em, "password": pw, "returnSecureToken": True, "clientType": "CLIENT_TYPE_ANDROID"}
            try:
                r = requests.post(url, json=payload, timeout=30)
                if r.status_code == 200:
                    d = r.json()
                    return {"ok": True, "auth": d.get("idToken"), "firebase_uid": d.get("localId", "")}
                return {"ok": False, "message": r.text[:120]}
            except Exception as e:
                return {"ok": False, "message": str(e)[:120]}

        login_result = sync_login(email, password)
        if not login_result.get("ok"):
            return {"ok": False, "message": "Login failed"}

        token = login_result["auth"]
        if not firebase_uid:
            firebase_uid = login_result.get("firebase_uid", "")

        record = self.get_record(uid, email) or {}
        cpm_id = car_clone.resolve_cpm_id(record)

        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(
            None,
            lambda: car_clone.transfer_vinyls_sync(
                token=token, uid=firebase_uid, record=record, cpm_id=cpm_id,
                source_car_id=int(source_car_id), target_car_id=int(target_car_id),
                login_fn=sync_login, tgt_email=email, tgt_password=password,
            )
        )

        if result.get("success"):
            await self.load(uid, force=True)
            return {"ok": True, "message": "Vinyls transferred successfully"}
        return {"ok": False, "message": result.get("error", "transfer_failed")}

    # ========================================================================
    # ★★★★★ ФУНКЦИЯ МИГАЛОК УДАЛЕНА ИЗ-ЗА АНТИЧИТА ★★★★★
    # ========================================================================
    # (Функция async def install_sirens была полностью удалена)

    # ========================================================================
    # ==================== BULK CLONE (N НОВЫХ АККАУНТОВ) ====================
    # ========================================================================
    async def bulk_clone_to_new_accounts(self,
                                         source_email: str,
                                         source_password: str,
                                         count: int,
                                         progress_callback: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
        import random as _random
        import string as _string

        def report(msg):
            if progress_callback:
                try:
                    progress_callback(msg)
                except Exception:
                    pass
            print(f"[BULK_CLONE] {msg}")

        def gen_email():
            n = _random.randint(8, 12)
            name = ''.join(_random.choice(_string.ascii_lowercase + _string.digits) for _ in range(n))
            domains = ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com"]
            return f"{name}{_random.randint(10, 9999)}@{_random.choice(domains)}"

        def gen_password():
            chars = _string.ascii_letters + _string.digits
            return ''.join(_random.choice(chars) for _ in range(_random.randint(10, 14)))

        count = max(1, min(100, int(count)))
        accounts = []
        success_count = 0
        fail_count = 0

        report(f"📦 Bulk Clone: {count} account(s)")

        for i in range(1, count + 1):
            report(f"[{i}/{count}] Creating new account...")

            target_email = gen_email()
            target_password = gen_password()

            try:
                reg_result = await self.register_account(target_email, target_password)
            except Exception as e:
                reg_result = {"ok": False, "message": str(e)[:120]}

            if not reg_result.get("ok"):
                accounts.append({
                    "email": target_email,
                    "password": target_password,
                    "ok": False,
                    "message": f"Registration failed: {reg_result.get('message')}",
                })
                fail_count += 1
                report(f"[{i}/{count}] ❌ Registration failed: {reg_result.get('message')}")
                continue

            report(f"[{i}/{count}] ✅ Account created: {target_email}")

            try:
                clone_result = await self.clone_account_full(
                    source_email, source_password,
                    target_email, target_password,
                    include_cars=True,
                    include_local_id=False,
                )
                if clone_result.get("ok"):
                    success_count += 1
                    accounts.append({
                        "email": target_email,
                        "password": target_password,
                        "ok": True,
                        "message": clone_result.get("message", "OK"),
                    })
                    report(f"[{i}/{count}] ✅ Cloned successfully: {target_email}")
                else:
                    fail_count += 1
                    accounts.append({
                        "email": target_email,
                        "password": target_password,
                        "ok": False,
                        "message": f"Clone failed: {clone_result.get('message')}",
                    })
                    report(f"[{i}/{count}] ⚠️ Clone failed: {clone_result.get('message')}")
            except Exception as e:
                fail_count += 1
                accounts.append({
                    "email": target_email,
                    "password": target_password,
                    "ok": False,
                    "message": f"Exception: {str(e)[:100]}",
                })
                report(f"[{i}/{count}] ❌ Exception: {e}")

            if i < count:
                # Базовая пауза между аккаунтами + лёгкий разброс,
                # чтобы не долбить Firebase равными интервалами подряд.
                delay = _random.uniform(3.0, 6.0)
                # Каждые 10 аккаунтов — дополнительная длинная пауза,
                # чтобы снизить общую частоту запросов за минуту.
                if i % 10 == 0:
                    delay += _random.uniform(20.0, 30.0)
                    report(f"[{i}/{count}] ⏳ Пауза {delay:.0f} сек (защита от блокировки)...")
                await asyncio.sleep(delay)

        return {
            "ok": success_count > 0,
            "message": f"Cloned {success_count}/{count} accounts successfully",
            "accounts": accounts,
            "success": success_count,
            "fail": fail_count,
            "total": count,
        }

    # ========================================================================
    # ==================== ОСТАЛЬНЫЕ МЕТОДЫ ==================================
    # ========================================================================

    async def force_init_account(self, uid: int) -> Dict[str, Any]:
        try:
            td = self.get_token_data(uid)
            if not td:
                return {"ok": False, "message": "Token not found"}

            email = td.get("email")
            auth_token = td.get("auth_token")
            firebase_uid = td.get("firebase_uid", "")

            if not email:
                return {"ok": False, "message": "Email not found"}
            if not auth_token:
                return {"ok": False, "message": "Auth token not found"}

            initial_data = {
                "Name": f"Player_{email[:8]}",
                "money": 1000,
                "coin": 10,
                "localID": email[:8].upper(),
                "boughtFsos": [],
                "FriendsID": [],
                "LevelsDoneTime": [0.0] * 110,
                "floats": [0.0] * 54,
                "integers": [0] * 120,
                "fcar": [],
                "favouriteWheels": [],
                "favouriteVinyls": [],
                "favouriteEmojis": [],
                "personEquipmentsMale": None,
                "personEquipmentsFemale": None,
                "platesData": None,
                "carIDnStatus": None,
                "allData": "",
                "flags": {},
                "animations": [],
                "emojiPacks": [],
                "wheels": [],
                "boughtPoliceLights": [],
                "boughtPoliceSirens": []
            }

            save_url = "https://europe-west1-cp-multiplayer.cloudfunctions.net/SavePlayerRecordsPartially8"
            headers = {**GAME_HEADERS, "Authorization": f"Bearer {auth_token}"}
            payload = {
                "data": {
                    "data": json.dumps(initial_data),
                    "deviceId": firebase_uid[:8] if firebase_uid else "INIT1234"
                }
            }

            response = requests.post(save_url, json=payload, headers=headers, timeout=30)

            if response.status_code == 200:
                try:
                    resp_data = response.json()
                    res_val = resp_data.get("result")
                    if isinstance(res_val, str):
                        res_val = json.loads(res_val)
                        
                    if res_val == 1:
                        self.set_record(uid, initial_data, email)
                        return {"ok": True, "message": "Account initialized successfully!"}
                    else:
                        return {"ok": False, "message": f"Init failed: {resp_data}"}
                except Exception:
                    return {"ok": False, "message": f"Init failed: {response.text[:100]}"}
            else:
                return {"ok": False, "message": f"HTTP {response.status_code}: {response.text[:100]}"}
        except Exception as e:
            return {"ok": False, "message": str(e)}

    async def debug_account_data(self, uid: int) -> Dict[str, Any]:
        try:
            await self.load(uid, force=True)
            td = self.get_token_data(uid)
            if not td:
                return {"ok": False, "message": "Token not found"}

            email = td.get("email")
            data = self.get_record(uid, email)

            if not data:
                return {"ok": False, "message": "No data found"}

            required_fields = ["Name", "money", "coin", "localID", "floats", "integers"]
            missing_fields = [f for f in required_fields if f not in data]

            return {
                "ok": True,
                "has_data": True,
                "missing_fields": missing_fields,
                "floats_length": len(data.get("floats", [])),
                "integers_length": len(data.get("integers", [])),
                "data_keys": list(data.keys()),
                "name": data.get("Name", "Unknown"),
                "money": data.get("money", 0),
                "coin": data.get("coin", 0)
            }
        except Exception as e:
            return {"ok": False, "message": str(e)}

    async def _refresh(self, uid: int) -> Tuple[bool, str]:
        td = self.get_token_data(uid)
        if not td:
            return False, "NO_TOKEN"
        rt, em, pw = td.get("refresh_token"), td.get("email"), td.get("password")
        if rt:
            try:
                result = await self._post(
                    f"https://securetoken.googleapis.com/v1/token?key={FK}",
                    {"grant_type": "refresh_token", "refresh_token": rt},
                    {"Content-Type": "application/json"},
                )
                if result and result.get("id_token"):
                    self.update_token(uid, result["id_token"], result.get("refresh_token", rt))
                    return True, "OK"
            except Exception:
                pass
        if em and pw:
            result = await self.login(em, pw)
            if result.get("ok"):
                self.save_token(uid, result["auth"], em, pw,
                                result.get("refresh_token", ""), result.get("firebase_uid", ""))
                return True, "OK"
        return False, "REFRESH_FAILED"

    async def get_auth(self, uid: int) -> Tuple[bool, str, str]:
        if self.is_expired(uid):
            ok, msg = await self._refresh(uid)
            if not ok:
                return False, msg, ""
        td = self.get_token_data(uid)
        if td and td.get("auth_token"):
            return True, "OK", td["auth_token"]
        return False, "NO_TOKEN", ""

    async def load(self, uid: int, force: bool = False) -> bool:
        td = self.get_token_data(uid)
        if not td:
            return False
        ck = self._ck(uid)
        if not force and ck in self.cache:
            return True
        ok, msg, auth = await self.get_auth(uid)
        if not ok:
            print(f"load: no valid token for {uid}: {msg}")
            return False
        result = await self._post(LOAD_URL, {"data": None},
                                   {**GAME_HEADERS, "Authorization": f"Bearer {auth}"})
        if not result or not result.get("result"):
            print(f"load: empty/invalid response for {uid}: {str(result)[:200]}")
            return False
        decoded = decrypt_player_record(
            result["result"], td.get("firebase_uid", ""),
            td.get("password", ""), td.get("email", "")
        )
        if decoded.get("success") and decoded.get("record"):
            self.set_record(uid, decoded["record"], td.get("email", ""))
            print(f"Loaded {uid}: {decoded['record'].get('Name')}")
            return True
        print(f"load: decrypt failed for {uid}: {decoded.get('message')}")
        return False

    async def load_account(self, uid: int, force: bool = False) -> bool:
        return await self.load(uid, force)

    def _ok(self, value: Any) -> bool:
        if value in (1, True, "1", "true", "True"):
            return True
        if value in (0, False, None, "0", "false", "False"):
            return False
        if isinstance(value, str):
            text = value.strip().lower()
            if text in ("1", "true", "ok", "success"):
                return True
            if text in ("0", "false", "fail", "error"):
                return False
            try:
                return self._ok(json.loads(text))
            except Exception:
                pass
        if isinstance(value, dict):
            for key in ("result", "ok", "success", "code"):
                if key in value:
                    return self._ok(value[key])
        return False

    async def _send(self, auth: str, record: Dict[str, Any], fuid: str,
                    original: Optional[Dict[str, Any]] = None,
                    force_fields: Optional[set] = None) -> Tuple[bool, str]:
        if not fuid:
            return False, "NO_FIREBASE_UID"
        try:
            payload = build_payload(record, fuid, original, force_fields=force_fields)
            result = await self._post(
                SAVE_URL,
                {"data": {"data": payload, "deviceId": fuid[:8]}},
                {**GAME_HEADERS,
                 "Authorization": f"Bearer {auth}",
                 "Connection": "Keep-Alive",
                 "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 12; Pixel 6 Build/SD1A.210817.036)"},
            )
            if result:
                if self._ok(result):
                    return True, "OK"
                error_msg = str(result)[:160]
                return False, f"SAVE_FAILED: {error_msg}"
            return False, "SAVE_FAILED: No response"
        except Exception as exc:
            return False, str(exc)

    async def _save(self, uid: int, data: Dict[str, Any], force_fields: Optional[set] = None) -> Dict[str, Any]:
        ok, msg, auth = await self.get_auth(uid)
        if not ok:
            return {"ok": False, "message": msg}
        td = self.get_token_data(uid)
        fuid = td.get("firebase_uid", "") if td else ""
        email = td.get("email", "") if td else ""
        original = self.get_record(uid, email) or None

        if not original:
            await self.load(uid, force=True)
            original = self.get_record(uid, email) or None

        ok2, msg2 = await self._send(auth, data, fuid, original, force_fields=force_fields)
        if ok2:
            self.set_record(uid, data, email)
            return {"ok": True, "message": "OK"}
        return {"ok": False, "message": msg2}

    async def _modify(self, uid: int, mods: Dict[str, Any], force_fields: Optional[set] = None) -> Dict[str, Any]:
        await self.load(uid)
        td = self.get_token_data(uid)
        email = td.get("email") if td else None
        data = deepcopy(self.get_record(uid, email))
        if not data or data.get("Name") is None:
            return {"ok": False, "message": "Could not load account data. Try logging in again or refreshing first."}
        for key, value in mods.items():
            if key == "money":
                value = min(int(value), MAX_MONEY)
            if key == "coin":
                value = min(int(value), MAX_COIN)
            data[key] = value
        forced = set(force_fields or mods.keys())
        return await self._save(uid, data, force_fields=forced)

    async def _set_floats(self, uid: int, indices_values: List[Tuple[int, float]]) -> Dict[str, Any]:
        await self.load(uid)
        td = self.get_token_data(uid)
        email = td.get("email") if td else None
        data = deepcopy(self.get_record(uid, email))
        if not data or data.get("Name") is None:
            return {"ok": False, "message": "Could not load account data. Try logging in again or refreshing first."}
        floats = data.get("floats", [])
        max_idx = max(idx for idx, _ in indices_values)
        while len(floats) <= max_idx:
            floats.append(0.0)
        for idx, value in indices_values:
            floats[idx] = float(value)
        data["floats"] = floats
        return await self._save(uid, data, force_fields={"floats"})

    async def _set_integers(self, uid: int, indices_values: List[Tuple[int, int]]) -> Dict[str, Any]:
        await self.load(uid)
        td = self.get_token_data(uid)
        email = td.get("email") if td else None
        data = deepcopy(self.get_record(uid, email))
        if not data or data.get("Name") is None:
            return {"ok": False, "message": "Could not load account data. Try logging in again or refreshing first."}
        integers = data.get("integers", [])
        max_idx = max(idx for idx, _ in indices_values)
        while len(integers) <= max_idx:
            integers.append(0)
        for idx, value in indices_values:
            integers[idx] = int(value)
        data["integers"] = integers
        return await self._save(uid, data, force_fields={"integers"})

    async def set_money(self, uid: int, amount: int) -> Dict[str, Any]:
        return await self._modify(uid, {"money": min(int(amount), MAX_MONEY)}, force_fields={"money"})

    async def set_coin(self, uid: int, amount: int) -> Dict[str, Any]:
        return await self._modify(uid, {"coin": min(int(amount), MAX_COIN)}, force_fields={"coin"})

    async def set_player_name(self, uid: int, name: str) -> Dict[str, Any]:
        return await self._modify(uid, {"Name": str(name)}, force_fields={"Name"})

    async def set_player_id(self, uid: int, pid: str) -> Dict[str, Any]:
        return await self._modify(uid, {"localID": str(pid).upper()}, force_fields={"localID"})

    async def change_player_id(self, uid: int, new_id: str) -> Dict[str, Any]:
        await self.load(uid, force=True)
        td = self.get_token_data(uid)
        email = td.get("email") if td else None
        data = deepcopy(self.get_record(uid, email))
        if not data or data.get("Name") is None:
            return {"ok": False, "message": "Could not load account data. Please login first."}
        new_id_upper = str(new_id).strip().upper()
        if not new_id_upper:
            return {"ok": False, "message": "ID cannot be empty."}
        data["localID"] = new_id_upper
        result = await self._save(uid, data, force_fields={"localID"})
        if result.get("ok"):
            return {"ok": True, "message": f"ID changed successfully to: {new_id_upper}", "new_id": new_id_upper}
        return {"ok": False, "message": result.get("message", "Save failed")}

    async def change_email(self, uid: int, new_email: str) -> Dict[str, Any]:
        await self.load(uid, force=True)
        td = self.get_token_data(uid)
        if not td:
            return {"ok": False, "message": "Token data not found"}
        old_email = td.get("email")
        password = td.get("password")
        if not password:
            return {"ok": False, "message": "Password not found"}
        try:
            login_result = await self.login(old_email, password)
            if not login_result.get("ok"):
                return {"ok": False, "message": "Failed to login with old credentials"}
            url = f"https://identitytoolkit.googleapis.com/v1/accounts:update?key={FK}"
            payload = {"idToken": login_result["auth"], "email": new_email, "returnSecureToken": True}
            result = await self._post(url, payload, {})
            if result and result.get("email"):
                self.save_token(
                    uid,
                    result.get("idToken", login_result["auth"]),
                    new_email,
                    password,
                    result.get("refreshToken", login_result.get("refresh_token", "")),
                    result.get("localId", td.get("firebase_uid", ""))
                )
                return {"ok": True, "message": f"Email changed to {new_email}"}
            return {"ok": False, "message": "Failed to change email"}
        except Exception as e:
            return {"ok": False, "message": str(e)}

    async def change_password(self, uid: int, new_password: str) -> Dict[str, Any]:
        await self.load(uid, force=True)
        td = self.get_token_data(uid)
        if not td:
            return {"ok": False, "message": "Token data not found"}
        email = td.get("email")
        old_password = td.get("password")
        if not email or not old_password:
            return {"ok": False, "message": "Email or password not found"}
        try:
            login_result = await self.login(email, old_password)
            if not login_result.get("ok"):
                return {"ok": False, "message": "Failed to login with old credentials"}
            url = f"https://identitytoolkit.googleapis.com/v1/accounts:update?key={FK}"
            payload = {"idToken": login_result["auth"], "password": new_password, "returnSecureToken": True}
            result = await self._post(url, payload, {})
            if result and result.get("idToken"):
                self.save_token(
                    uid,
                    result["idToken"],
                    email,
                    new_password,
                    result.get("refreshToken", login_result.get("refresh_token", "")),
                    result.get("localId", td.get("firebase_uid", ""))
                )
                return {"ok": True, "message": "Password changed successfully"}
            return {"ok": False, "message": "Failed to change password"}
        except Exception as e:
            return {"ok": False, "message": str(e)}

    async def unlock_w16(self, uid: int) -> Dict[str, Any]:
        return await self._set_floats(uid, [(32, 1.0)])

    async def unlock_horns(self, uid: int) -> Dict[str, Any]:
        return await self._set_floats(uid, [(27, 1.0), (28, 1.0), (29, 1.0), (30, 1.0), (31, 1.0)])

    async def unlock_smoke(self, uid: int) -> Dict[str, Any]:
        return await self._set_floats(uid, [(33, 1.0)])

    async def unlock_animations(self, uid: int) -> Dict[str, Any]:
        await self.load(uid)
        td = self.get_token_data(uid)
        email = td.get("email") if td else None
        data = deepcopy(self.get_record(uid, email))
        if not data or data.get("Name") is None:
            return {"ok": False, "message": "Could not load account data."}
        data["animations"] = sorted(set(data.get("animations", []) + list(range(301))))
        return await self._save(uid, data, force_fields={"animations"})

    async def unlock_wheels(self, uid: int) -> Dict[str, Any]:
        await self.load(uid)
        td = self.get_token_data(uid)
        email = td.get("email") if td else None
        data = deepcopy(self.get_record(uid, email))
        if not data or data.get("Name") is None:
            return {"ok": False, "message": "Could not load account data."}
        data["wheels"] = sorted(set(data.get("wheels", []) + list(range(73, 221))))
        integers = data.get("integers", [])
        while len(integers) < 113:
            integers.append(0)
        for idx in [0, 1, 2, 3, 4, 5, 110, 111, 112]:
            integers[idx] = 1
        data["integers"] = integers
        return await self._save(uid, data, force_fields={"wheels", "integers"})

    async def unlock_houses(self, uid: int) -> Dict[str, Any]:
        return await self._set_integers(uid, [(8, 1), (110, 1), (111, 1), (112, 1)])

    async def complete_all_levels(self, uid: int) -> Dict[str, Any]:
        levels = [0] + [120 if i == 43 else 1 for i in range(1, 110)]
        return await self._modify(uid, {"LevelsDoneTime": levels}, force_fields={"LevelsDoneTime"})

    async def set_rank(self, uid: int) -> Dict[str, Any]:
        await self.load(uid)
        ok, msg, auth = await self.get_auth(uid)
        if not ok:
            return {"ok": True, "message": "OK"}
        rating_data = {"RatingData": {
            "time": 1e22, "cars": 1e16, "car_fix": 1e13, "car_collided": 1e12,
            "car_exchange": 1e13, "car_trade": 1e13, "car_wash": 1e13,
            "slicer_cut": 1e13, "drift_max": 1e14, "drift": 1e14,
            "cargo": 1e5, "delivery": 1e5, "race_win": 3e20,
            "taxi": 1e10, "levels": 10000990000, "gifts": 1e9,
            "fuel": 1e10, "offroad": 1e10, "speed_banner": 1e9,
            "reactions": 1e17, "run": 1e9, "real_estate": 1e9,
            "t_distance": 1e10, "treasure": 1e10, "block_post": 1e10,
            "push_ups": 1e12, "burnt_tire": 1e10, "passanger_distance": 1e8,
        }}
        try:
            await self._post(RANK_URL, {"data": json.dumps(rating_data)},
                             {**GAME_HEADERS, "Authorization": f"Bearer {auth}"})
        except Exception:
            pass
        return {"ok": True, "message": "OK"}

    async def fix_account(self, uid: int) -> Dict[str, Any]:
        await self.load(uid)
        td = self.get_token_data(uid)
        email = td.get("email") if td else None
        data = deepcopy(self.get_record(uid, email))
        if not data or data.get("Name") is None:
            return {"ok": False, "message": "Could not load account data."}
        bugs = 0
        floats = data.get("floats", [])[:54]
        while len(floats) < 54:
            floats.append(0.0)
        fixed_floats = []
        for value in floats:
            if value in (1, 1.0):
                fixed_floats.append(1.0)
            elif isinstance(value, (int, float)) and value > 1:
                bugs += 1
                fixed_floats.append(0.0)
            else:
                fixed_floats.append(float(value) if value else 0.0)
        integers = data.get("integers", [])[:120]
        while len(integers) < 120:
            integers.append(0)
        fixed_integers = []
        for value in integers:
            if value == 1:
                fixed_integers.append(1)
            elif isinstance(value, (int, float)) and value > 1:
                bugs += 1
                fixed_integers.append(0)
            else:
                fixed_integers.append(int(value) if value else 0)
        data["floats"] = fixed_floats
        data["integers"] = fixed_integers
        result = await self._save(uid, data, force_fields={"floats", "integers"})
        return {"ok": True, "bugs_fixed": bugs, "message": f"{bugs} bugs fixed"} if result.get("ok") else {"ok": False, "message": "FIX_FAILED"}

    async def unlock_all_features(self, uid: int) -> Dict[str, Any]:
        feature_calls = [
            ("W16 Engine", self.unlock_w16),
            ("Horns", self.unlock_horns),
            ("Smoke", self.unlock_smoke),
            ("Animations", self.unlock_animations),
            ("Wheels", self.unlock_wheels),
            ("Houses", self.unlock_houses),
            ("All Levels", self.complete_all_levels),
            ("Max Rank", self.set_rank),
        ]
        results = []
        failed = []
        await self.load(uid, force=True)
        for name, fn in feature_calls:
            result = await fn(uid)
            if result.get("ok"):
                results.append(name)
            else:
                failed.append(f"{name}: {result.get('message', 'Failed')}")
        return {
            "ok": not failed,
            "message": f"Unlocked {len(results)}/{len(feature_calls)} features" + ("; " + "; ".join(failed) if failed else ""),
            "results": results,
            "failed": failed,
        }

    async def get_account_info(self, uid: int, force_refresh: bool = False) -> Dict[str, Any]:
        if force_refresh:
            await self.load(uid, force=True)
        else:
            await self.load(uid)
        td = self.get_token_data(uid)
        email = td.get("email") if td else None
        data = self.get_record(uid, email)
        if not data or data.get("Name") is None:
            return {"ok": False, "message": "Could not load account data"}

        car_status = data.get("carIDnStatus") or {}
        statuses = car_status.get("carStatus") or []
        if statuses:
            car_count = sum(1 for s in statuses if isinstance(s, (int, float)) and s > 0)
        else:
            car_count = len(data.get("fcar", []))

        return {
            "ok": True,
            "name": data.get("Name", "Unknown"),
            "money": data.get("money", 0),
            "coin": data.get("coin", 0),
            "localID": data.get("localID", "Unknown"),
            "email": email,
            "car_count": car_count
        }

    async def verify_and_count_cars(self, uid: int) -> Dict[str, Any]:
        await self.load(uid, force=True)
        td = self.get_token_data(uid)
        if not td:
            return {"ok": False, "message": "Token not found"}
        email = td.get("email")
        password = td.get("password")
        if not email or not password:
            return {"ok": False, "message": "Missing credentials"}
        try:
            tok, _ = verify_user(email, password)
            if not tok:
                return {"ok": False, "message": "Failed to login"}
            cars = cpm1_get_cars(tok)
            if cars is None:
                return {"ok": False, "message": "Failed to get cars"}
            car_ids = [car.get('CarID', 0) for car in cars
                       if isinstance(car, dict) and car.get('CarID', 0) >= 0]
            return {"ok": True, "total": len(car_ids), "cars": sorted(car_ids)}
        except Exception as e:
            return {"ok": False, "message": str(e)}

    async def unlock_specific_car(self, uid: int, car_id: int) -> Dict[str, Any]:
        import car_clone

        await self.load(uid)
        td = self.get_token_data(uid)
        if not td:
            return {"ok": False, "message": "Token not found"}

        email = td.get("email")
        password = td.get("password")
        firebase_uid = td.get("firebase_uid", "")

        if not email or not password:
            return {"ok": False, "message": "Missing credentials"}

        try:
            src_token, src_uid = verify_user(SOURCE_ACCOUNT[0], SOURCE_ACCOUNT[1])
            if not src_token:
                return {"ok": False, "message": "Failed to login to source account"}

            src_cars = car_clone.fetch_cars(src_token)
            if not src_cars.get("success"):
                return {"ok": False, "message": f"Fetch source cars failed: {src_cars.get('error')}"}

            target_car = next(
                (c for c in src_cars["cars"] if car_clone.car_id_of(c) == int(car_id)),
                None
            )
            if not target_car:
                return {"ok": False, "message": f"Car ID {car_id} not found in source account"}

            def sync_login(em, pw):
                url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FK}"
                payload = {"email": em, "password": pw, "returnSecureToken": True, "clientType": "CLIENT_TYPE_ANDROID"}
                try:
                    r = requests.post(url, json=payload, timeout=30)
                    if r.status_code == 200:
                        d = r.json()
                        return {"ok": True, "auth": d.get("idToken"), "firebase_uid": d.get("localId", "")}
                    return {"ok": False, "message": r.text[:120]}
                except Exception as e:
                    return {"ok": False, "message": str(e)[:120]}

            tgt_login = sync_login(email, password)
            if not tgt_login.get("ok"):
                return {"ok": False, "message": "Target login failed"}

            tgt_token = tgt_login["auth"]
            tgt_uid = tgt_login.get("firebase_uid", firebase_uid)

            rec = self.get_record(uid, email) or {}
            cpm_id = car_clone.resolve_cpm_id(rec)
            if not cpm_id:
                cpm_id = car_clone.resolve_cpm_id({})

            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None,
                lambda: car_clone.clone_cars_sync(
                    tgt_email=email,
                    tgt_password=password,
                    src_cars_to_clone=[target_car],
                    src_uid=src_uid,
                    tgt_token=tgt_token,
                    tgt_uid=tgt_uid,
                    cpm_id=cpm_id,
                    login_fn=sync_login,
                    max_workers=1,
                )
            )

            if result.get("ok", 0) > 0:
                await self.load(uid, force=True)
                return {"ok": True, "message": f"Car {car_id} unlocked successfully"}
            return {"ok": False, "message": result.get("error", "inject_failed")}
        except Exception as e:
            return {"ok": False, "message": str(e)}

    async def unlock_all_cars(self, uid: int,
                              progress_callback: Optional[Callable[[int, int, int, int], None]] = None) -> Dict[str, Any]:
        import car_clone

        await self.load(uid)
        td = self.get_token_data(uid)
        if not td:
            return {"ok": False, "message": "Token not found"}

        target_email = td.get("email")
        target_password = td.get("password")
        firebase_uid = td.get("firebase_uid", "")

        if not target_email or not target_password:
            return {"ok": False, "message": "Missing credentials"}

        try:
            src_token, src_uid = verify_user(SOURCE_ACCOUNT[0], SOURCE_ACCOUNT[1])
            if not src_token:
                return {"ok": False, "message": "Failed to login to source account"}

            src_cars = car_clone.fetch_cars(src_token)
            if not src_cars.get("success"):
                return {"ok": False, "message": f"Fetch source cars failed: {src_cars.get('error')}"}

            all_cars = src_cars["cars"]
            if not all_cars:
                return {"ok": False, "message": "Source account has no cars"}

            def sync_login(em, pw):
                url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FK}"
                payload = {"email": em, "password": pw, "returnSecureToken": True, "clientType": "CLIENT_TYPE_ANDROID"}
                try:
                    r = requests.post(url, json=payload, timeout=30)
                    if r.status_code == 200:
                        d = r.json()
                        return {"ok": True, "auth": d.get("idToken"), "firebase_uid": d.get("localId", "")}
                    return {"ok": False, "message": r.text[:120]}
                except Exception as e:
                    return {"ok": False, "message": str(e)[:120]}

            tgt_login = sync_login(target_email, target_password)
            if not tgt_login.get("ok"):
                return {"ok": False, "message": "Target login failed"}

            tgt_token = tgt_login["auth"]
            tgt_uid = tgt_login.get("firebase_uid", firebase_uid)

            rec = self.get_record(uid, target_email) or {}
            cpm_id = car_clone.resolve_cpm_id(rec)
            if not cpm_id:
                cpm_id = car_clone.resolve_cpm_id({})

            def sync_progress(done, total, ok, fail):
                if progress_callback:
                    try:
                        progress_callback(done, total, ok, fail)
                    except Exception:
                        pass

            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None,
                lambda: car_clone.clone_cars_sync(
                    tgt_email=target_email,
                    tgt_password=target_password,
                    src_cars_to_clone=all_cars,
                    src_uid=src_uid,
                    tgt_token=tgt_token,
                    tgt_uid=tgt_uid,
                    cpm_id=cpm_id,
                    progress_cb=sync_progress,
                    login_fn=sync_login,
                    max_workers=5,
                )
            )

            await self.load(uid, force=True)

            if result.get("ok", 0) > 0:
                return {
                    "ok": True,
                    "message": f"Unlocked {result.get('ok')}/{result.get('total')} cars",
                    "success": result.get("ok", 0),
                    "fail": result.get("fail", 0),
                    "total": result.get("total", 0),
                    "skipped": 0,
                    "actual": result.get("ok", 0),
                    "failed_ids": result.get("failed", []),
                }
            return {
                "ok": False,
                "message": result.get("error", "unlock_failed"),
                "success": result.get("ok", 0),
                "fail": result.get("fail", 0),
                "total": result.get("total", 0),
                "skipped": 0,
                "actual": result.get("ok", 0),
            }
        except Exception as e:
            return {"ok": False, "message": str(e)}
