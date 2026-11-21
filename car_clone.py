#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
car_clone.py — Рабочий механизм клонирования машин CPM1.
"""

import struct
import json
import base64
import zlib
import re
import uuid
import random
import string
import time
import math
from typing import Any, Dict, List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

try:
    import brotli
    HAS_BROTLI = True
except ImportError:
    brotli = None
    HAS_BROTLI = False

from encryption import make_xor_key, xor_bytes
from config import FK, SAVE_URL, GAME_HEADERS

CPM_CARS_FETCH_URL = "https://europe-west1-cp-multiplayer.cloudfunctions.net/GetAllCars2"
CPM_CARS_SAVE_URL = "https://europe-west1-cp-multiplayer.cloudfunctions.net/SaveCarsPartially8"


# ─────────────────────────────────────────────────────────────
def _is_save_success(text: str) -> bool:
    if not text:
        return False
    try:
        data = json.loads(text)
    except Exception:
        return False

    def _extract(d, depth=0):
        if depth > 6:
            return None
        if isinstance(d, dict):
            r = d.get("result")
            if r is None:
                for k in ("data", "payload", "response"):
                    if isinstance(d.get(k), (dict, str)):
                        res = _extract(d[k], depth + 1)
                        if res is not None:
                            return res
                if d.get("code") in (1, "1", True):
                    return 1
                return None
            if isinstance(r, bool):
                return int(r)
            if isinstance(r, (int, float)):
                return int(r)
            if isinstance(r, str):
                s = r.strip()
                if s in ("1", "true", "True", "ok", "success", "OK"):
                    return 1
                if s in ("0", "false", "False", "fail", "error", ""):
                    return 0
                try:
                    return _extract(json.loads(s), depth + 1)
                except Exception:
                    return None
            if isinstance(r, dict):
                return _extract(r, depth + 1)
            if isinstance(r, list) and len(r) > 0:
                return _extract(r[0], depth + 1)
            return None
        if isinstance(d, str):
            try:
                return _extract(json.loads(d), depth + 1)
            except Exception:
                return None
        return None

    return _extract(data) == 1


def ios_headers(token: str) -> Dict[str, str]:
    return {
        'accept': '*/*',
        'authorization': f'Bearer {token}',
        'content-type': 'application/json; charset=utf-8',
        'user-agent': 'CarParking/265 CFNetwork/3860.600.12 Darwin/25.5.0',
        'x-client-platform': 'IOS',
        'x-client-version': '4.9.10',
        'x-client-deviceid': str(uuid.uuid4()).upper(),
        'x-request-nonce': str(uuid.uuid4()),
        'x-unity-version': '2022.3.62f2',
        'accept-encoding': 'gzip',
        'connection': 'Keep-Alive',
    }


CPM_FIELD_NAMES = {
    1: 'CarID', 2: 'dataVersion', 3: 'vectors', 4: 'floats', 5: 'gears',
    6: 'typeToInstall', 7: 'BoughtParts', 8: 'texts', 9: 'flagID',
    10: 'fsoData', 11: 'installedPoliceLights', 12: 'Vynils', 13: 'WindowVinyls',
}


def _write_mp_string(s) -> bytes:
    if s is None or s == "":
        return struct.pack("<i", 0)
    sb = str(s).encode("utf-8")
    return struct.pack("<ii", -len(sb) - 1, len(sb)) + sb


def _looks_like_base64(val) -> bool:
    if not isinstance(val, str):
        return False
    if len(val) < 4 or len(val) % 4 != 0:
        return False
    return bool(re.match(r'^[A-Za-z0-9+/]+={0,2}$', val))


def _deserialize_string_list(b64: str) -> List[str]:
    if not b64 or not isinstance(b64, str):
        return []
    try:
        compressed = base64.b64decode(b64)
    except Exception:
        return []
    try:
        decompressed = brotli.decompress(compressed)
    except Exception:
        try:
            decompressed = zlib.decompress(compressed, zlib.MAX_WBITS | 16)
        except Exception:
            decompressed = compressed
    if not decompressed or len(decompressed) < 4:
        return []
    out, pos = [], 4
    count = struct.unpack_from("<i", decompressed, 0)[0]
    if count <= 0 or count > 100000:
        return []
    for _ in range(count):
        if pos + 4 > len(decompressed):
            break
        marker = struct.unpack_from("<i", decompressed, pos)[0]
        pos += 4
        if marker == 0:
            out.append("")
            continue
        if marker == -1:
            break
        if marker < -1:
            byte_len = -marker - 1
            if pos + 4 > len(decompressed):
                break
            pos += 4
        else:
            byte_len = marker
        if pos + byte_len > len(decompressed):
            break
        s = decompressed[pos:pos + byte_len].decode("utf-8", errors="replace")
        pos += byte_len
        out.append(s.replace("\x00", "").strip())
    return out


# ★ НОВАЯ ФУНКЦИЯ: Модификация мигалок напрямую в Base64
def _modify_sirens_b64(b64_str, siren_array):
    if not b64_str:
        return b64_str
    try:
        compressed = base64.b64decode(b64_str)
        raw = brotli.decompress(compressed)
        # Перезаписываем массив (count + ints)
        new_raw = struct.pack("<i", len(siren_array))
        for v in siren_array:
            new_raw += struct.pack("<i", v)
        new_compressed = brotli.compress(new_raw)
        return base64.b64encode(new_compressed).decode('ascii')
    except Exception as e:
        print(f"[SIRENS] Failed to modify: {e}")
        return b64_str


# ★ НОВАЯ ФУНКЦИЯ: Модификация винилов напрямую в Base64
def _modify_vynils_b64(b64_str, target_car_id):
    if not b64_str:
        return b64_str
    try:
        compressed = base64.b64decode(b64_str)
        raw = brotli.decompress(compressed)
        if len(raw) >= 4:
            # Заменяем последние 4 байта (CarID) на новый
            new_raw = raw[:-4] + struct.pack("<i", int(target_car_id))
            new_compressed = brotli.compress(new_raw)
            return base64.b64encode(new_compressed).decode('ascii')
    except Exception as e:
        print(f"[VYNILS] Failed to modify: {e}")
    return b64_str


def _is_readonly_cpm_id(v) -> bool:
    if not isinstance(v, str):
        return False
    x = v.strip().upper()
    return len(x) == 8 and bool(re.match(r'^[A-Z]{2}\d{6}$', x))


def _generate_random_cpm_id() -> str:
    L, D = string.ascii_uppercase, string.digits
    return ''.join(random.choice(L) for _ in range(2)) + ''.join(random.choice(D) for _ in range(6))


def resolve_cpm_id(record: dict) -> str:
    val = (record or {}).get("localID")
    if not val or not _is_readonly_cpm_id(val):
        val = _generate_random_cpm_id()
    return str(val).strip().upper()


def generated_id_from_car(car: dict) -> Optional[str]:
    for k in ("generatedID", "generatedId", "carGeneratedID", "carGeneratedId"):
        v = car.get(k)
        if v and isinstance(v, str):
            return v
    texts = car.get("texts")
    if isinstance(texts, str):
        try:
            texts = _deserialize_string_list(texts)
        except Exception:
            texts = []
    if isinstance(texts, list):
        for v in texts:
            if v and isinstance(v, str) and '_' in v and re.search(r'\d', v):
                return v
    return None


def car_id_of(item) -> Optional[int]:
    if not isinstance(item, dict):
        return None
    raw = item.get('CarID', item.get('carID', item.get('carId', item.get('ID', item.get('id')))))
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def normalize_car_physics(car: dict) -> dict:
    if not isinstance(car, dict):
        return car

    floats = car.get("floats")
    if isinstance(floats, list):
        out = []
        for v in floats:
            try:
                f = float(v)
            except Exception:
                f = 0.0
            if math.isnan(f) or math.isinf(f):
                f = 0.0
            if abs(f) > 1e4:
                f = max(-1e4, min(1e4, f))
            out.append(f)
        for idx in (5, 6, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 35, 36, 37, 38, 39, 43):
            if idx < len(out) and abs(out[idx]) > 80:
                out[idx] = max(-20.0, min(20.0, out[idx]))
        if len(out) > 19 and abs(out[19]) > 1e6:
            out[19] = 0.0
        car["floats"] = out

    gears = car.get("gears")
    if isinstance(gears, list):
        gout = []
        for v in gears:
            try:
                f = float(v)
            except Exception:
                f = -10.0
            if math.isnan(f) or math.isinf(f):
                f = -10.0
            if abs(f) > 50:
                f = max(-50.0, min(50.0, f))
            gout.append(f)
        car["gears"] = gout

    vectors = car.get("vectors")
    if isinstance(vectors, list):
        vout = []
        for idx, vec in enumerate(vectors):
            if not isinstance(vec, dict):
                vout.append({"x": 0.0, "y": 0.0, "z": 0.0})
                continue
            try: x = float(vec.get("x") if vec.get("x") is not None else 0)
            except Exception: x = 0.0
            try: y = float(vec.get("y") if vec.get("y") is not None else 0)
            except Exception: y = 0.0
            try: z = float(vec.get("z") if vec.get("z") is not None else 0)
            except Exception: z = 0.0
            if math.isnan(x) or math.isinf(x): x = 0.0
            if math.isnan(y) or math.isinf(y): y = 0.0
            if math.isnan(z) or math.isinf(z): z = 0.0

            def soft(v):
                if abs(v) <= 5.0: return v
                if abs(v) > 200: return max(-30.0, min(30.0, v))
                if abs(v) > 50: return max(-15.0, min(15.0, v))
                return v

            if idx <= 2 and abs(y) > 10:
                y = max(-2.0, min(2.0, y))
            x, y, z = soft(x), soft(y), soft(z)
            vout.append({"x": x, "y": y, "z": z})
        car["vectors"] = vout

    vyn = car.get("Vynils")
    if isinstance(vyn, dict) and isinstance(vyn.get("allVynils"), list):
        fixed = []
        for vinyl in vyn["allVynils"]:
            if not isinstance(vinyl, dict):
                continue
            nv = dict(vinyl)
            for fn in ("position", "scaleRotation", "iconPosition"):
                vec = nv.get(fn)
                if not isinstance(vec, dict):
                    continue
                try:
                    x = float(vec.get("x") if vec.get("x") is not None else 0)
                    y = float(vec.get("y") if vec.get("y") is not None else 0)
                    z = float(vec.get("z") if vec.get("z") is not None else 0)
                except Exception:
                    x = y = z = 0.0
                if any(math.isnan(a) or math.isinf(a) for a in (x, y, z)):
                    x = y = z = 0.0
                if abs(x) > 500: x = max(-100.0, min(100.0, x))
                if abs(y) > 500: y = max(-100.0, min(100.0, y))
                if abs(z) > 1e6: z = max(-3600.0, min(3600.0, z))
                nv[fn] = {"x": x, "y": y, "z": z}
            try:
                if "color" in nv and nv["color"] is not None:
                    nv["color"] = int(nv["color"]) & 0xFFFFFFFF
            except Exception:
                nv["color"] = 0
            try:
                if "packedData" in nv and nv["packedData"] is not None:
                    nv["packedData"] = int(nv["packedData"])
            except Exception:
                pass
            fixed.append(nv)
        vyn = dict(vyn)
        vyn["allVynils"] = fixed
        try:
            vyn["CarID"] = int(car.get("CarID") or vyn.get("CarID") or 0)
        except Exception:
            pass
        car["Vynils"] = vyn

    for junk in ("source_slot", "sourceSlot", "one_car"):
        car.pop(junk, None)
    return car


def prepare_car(stock_car: dict, cpm_id: str) -> dict:
    car_copy = json.loads(json.dumps(stock_car))
    car_id = int(car_copy.get("CarID") or 0)
    for junk in ("source_slot", "sourceSlot", "one_car", "car_id"):
        car_copy.pop(junk, None)
    if isinstance(car_copy.get("Vynils"), dict):
        car_copy["Vynils"]["CarID"] = car_id
    texts = car_copy.get("texts")
    if isinstance(texts, str):
        try:
            texts = _deserialize_string_list(texts)
        except Exception:
            texts = []
    if not isinstance(texts, list):
        texts = []
    while len(texts) < 4:
        texts.append('')
    orig = texts[2]
    if isinstance(orig, str) and '_' in orig:
        parts = orig.split('_')
        texts[2] = f"{cpm_id}_" + "_".join(parts[1:])
    else:
        texts[2] = f"{cpm_id}_{car_id}XX000"
    car_copy["texts"] = texts
    return normalize_car_physics(car_copy)


def build_car_entries(cars: List[dict], cpm_id: str) -> List[List]:
    entries = []
    for car in cars:
        try:
            cid = int(car.get("CarID"))
        except Exception:
            continue
        if cid < 0:
            continue
        gen = generated_id_from_car(car) or f"{cpm_id}_{cid}XX000"
        entries.append([cid, gen])
    return entries


def entries_to_sparse(car_entries: List[List]) -> dict:
    if not car_entries:
        return {"carGeneratedIDs": [], "carStatus": []}
    ids = []
    for e in car_entries:
        try:
            ids.append(int(e[0]))
        except Exception:
            pass
    ids = [i for i in ids if i >= 0]
    if not ids:
        return {"carGeneratedIDs": [], "carStatus": []}
    max_id = max(ids)
    gen_ids = [''] * (max_id + 1)
    statuses = [0] * (max_id + 1)
    for e in car_entries:
        try:
            cid = int(e[0])
        except Exception:
            continue
        if 0 <= cid <= max_id:
            gen_ids[cid] = str(e[1]) if e[1] is not None else ''
            statuses[cid] = 1
    return {"carGeneratedIDs": gen_ids, "carStatus": statuses}


def sanitize_car_for_encoding(car: dict) -> dict:
    clean = {}
    for key, value in car.items():
        if isinstance(value, str) and _looks_like_base64(value):
            clean[key] = value
            continue
        if key == 'floats':
            arr = value if isinstance(value, list) else []
            out = []
            for v in arr:
                try: out.append(float(v))
                except Exception: out.append(0.0)
            while len(out) < 48:
                out.append(0.0)
            clean[key] = out
        elif key == 'gears':
            arr = value if isinstance(value, list) else []
            out = []
            for v in arr:
                try: out.append(float(v))
                except Exception: out.append(-10.0)
            clean[key] = out
        elif key == 'vectors':
            arr = value if isinstance(value, list) else []
            out = []
            for vec in arr:
                if isinstance(vec, dict):
                    try: x = float(vec.get('x') or 0)
                    except Exception: x = 0.0
                    try: y = float(vec.get('y') or 0)
                    except Exception: y = 0.0
                    try: z = float(vec.get('z') or 0)
                    except Exception: z = 0.0
                    out.append({'x': x, 'y': y, 'z': z})
                else:
                    out.append({'x': 0.0, 'y': 0.0, 'z': 0.0})
            clean[key] = out
        elif key in ('typeToInstall', 'BoughtParts', 'fsoData', 'installedPoliceLights'):
            arr = value if isinstance(value, list) else []
            out = []
            for v in arr:
                try: out.append(int(v))
                except Exception: out.append(0)
            clean[key] = out
        elif key == 'texts':
            arr = value if isinstance(value, list) else []
            clean[key] = [str(v) if v is not None else '' for v in arr]
        elif key == 'Vynils':
            if isinstance(value, dict) and isinstance(value.get('allVynils'), list):
                fc = int(value.get('_fieldCount', 2) or 2)
                if fc < 2:
                    fc = 2
                nv = {'_fieldCount': fc, 'allVynils': [], 'CarID': int(car.get('CarID', 0) or 0)}
                if isinstance(value.get('_remainingHex'), str):
                    nv['_remainingHex'] = value['_remainingHex']
                for vinyl in value['allVynils']:
                    if not isinstance(vinyl, dict):
                        continue
                    cv = {'_fieldCount': int(vinyl.get('_fieldCount', 6) or 6)}
                    for fn in ('position', 'scaleRotation', 'iconPosition'):
                        vec = vinyl.get(fn) or {}
                        if not isinstance(vec, dict):
                            vec = {}
                        try: x = float(vec.get('x') or 0)
                        except Exception: x = 0.0
                        try: y = float(vec.get('y') or 0)
                        except Exception: y = 0.0
                        try: z = float(vec.get('z') or 0)
                        except Exception: z = 0.0
                        cv[fn] = {'x': x, 'y': y, 'z': z}
                    cv['text'] = str(vinyl.get('text', '') or '')
                    cv['color'] = int(vinyl['color']) & 0xFFFFFFFF if vinyl.get('color') is not None else 0
                    cv['packedData'] = int(vinyl['packedData']) if vinyl.get('packedData') is not None else 0
                    nv['allVynils'].append(cv)
                clean[key] = nv
            else:
                clean[key] = value
        elif key == 'WindowVinyls':
            if isinstance(value, list):
                out = []
                for vinyl in value:
                    if not isinstance(vinyl, dict):
                        continue
                    cv = {'_fieldCount': int(vinyl.get('_fieldCount', 6) or 6)}
                    for fn in ('position', 'scaleRotation', 'iconPosition'):
                        vec = vinyl.get(fn) or {}
                        if not isinstance(vec, dict):
                            vec = {}
                        try: x = float(vec.get('x') or 0)
                        except Exception: x = 0.0
                        try: y = float(vec.get('y') or 0)
                        except Exception: y = 0.0
                        try: z = float(vec.get('z') or 0)
                        except Exception: z = 0.0
                        cv[fn] = {'x': x, 'y': y, 'z': z}
                    cv['text'] = str(vinyl.get('text', '') or '')
                    cv['color'] = int(vinyl['color']) & 0xFFFFFFFF if vinyl.get('color') is not None else 0
                    cv['packedData'] = int(vinyl['packedData']) if vinyl.get('packedData') is not None else 0
                    out.append(cv)
                clean[key] = out
            else:
                clean[key] = value
        elif key in ('CarID', 'dataVersion', 'flagID'):
            try: clean[key] = int(value)
            except Exception: clean[key] = 0
        else:
            clean[key] = value
    return clean


def encode_field_value_binary(name: str, value) -> bytes:
    if name == 'vectors':
        if not isinstance(value, list):
            value = []
        buf = struct.pack("<i", len(value))
        for vec in value:
            x = float(vec.get('x') or 0) if isinstance(vec, dict) else 0.0
            y = float(vec.get('y') or 0) if isinstance(vec, dict) else 0.0
            z = float(vec.get('z') or 0) if isinstance(vec, dict) else 0.0
            buf += struct.pack("<fff", x, y, z)
        return buf
    if name in ('floats', 'gears'):
        if not isinstance(value, list):
            value = []
        buf = struct.pack("<i", len(value))
        for v in value:
            try: f = float(v)
            except Exception: f = 0.0
            buf += struct.pack("<f", f)
        return buf
    if name in ('typeToInstall', 'BoughtParts', 'fsoData', 'installedPoliceLights'):
        if not isinstance(value, list):
            value = []
        buf = struct.pack("<i", len(value))
        for v in value:
            try: iv = int(v)
            except Exception: iv = 0
            buf += struct.pack("<i", iv)
        return buf
    if name == 'texts':
        if not isinstance(value, list):
            value = []
        buf = struct.pack("<i", len(value))
        for v in value:
            buf += _write_mp_string(str(v) if v is not None else '')
        return buf
    if name == 'Vynils':
        if not isinstance(value, dict) or not isinstance(value.get('allVynils'), list):
            return b""
        fc = int(value.get('_fieldCount', 2) or 2)
        parts = [bytes([fc & 0xFF])]
        if fc == 0:
            return b"".join(parts)
        parts.append(struct.pack("<i", len(value['allVynils'])))
        for vinyl in value['allVynils']:
            if not isinstance(vinyl, dict):
                parts.append(bytes([0]))
                continue
            vfc = int(vinyl.get('_fieldCount', 6) or 6)
            parts.append(bytes([vfc & 0xFF]))
            if vfc == 0:
                continue
            for fn in ('position', 'scaleRotation', 'iconPosition'):
                vec = vinyl.get(fn) if isinstance(vinyl.get(fn), dict) else {}
                x = float(vec.get('x') or 0)
                y = float(vec.get('y') or 0)
                z = float(vec.get('z') or 0)
                parts.append(struct.pack("<fff", x, y, z))
            parts.append(_write_mp_string(str(vinyl.get('text', '') or '')))
            parts.append(struct.pack("<I", int(vinyl.get('color', 0) or 0) & 0xFFFFFFFF))
            try: pd = int(vinyl.get('packedData', 0) or 0)
            except Exception: pd = 0
            parts.append(struct.pack("<q", pd))
        if fc >= 2:
            carid = value.get('CarID')
            if carid is None and isinstance(value.get('_remainingHex'), str) and value['_remainingHex']:
                try:
                    hx = bytes.fromhex(value['_remainingHex'])
                    carid = struct.unpack_from("<i", hx, 0)[0]
                except Exception:
                    carid = 0
            try:
                carid = int(carid) if carid is not None else 0
            except Exception:
                carid = 0
            parts.append(struct.pack("<i", carid))
        return b"".join(parts)
    if name == 'WindowVinyls':
        if not isinstance(value, list):
            value = []
        parts = [struct.pack("<i", len(value))]
        for vinyl in value:
            if not isinstance(vinyl, dict):
                parts.append(bytes([0]))
                continue
            vfc = int(vinyl.get('_fieldCount', 6) or 6)
            parts.append(bytes([vfc & 0xFF]))
            if vfc == 0:
                continue
            for fn in ('position', 'scaleRotation', 'iconPosition'):
                vec = vinyl.get(fn) if isinstance(vinyl.get(fn), dict) else {}
                x = float(vec.get('x') or 0)
                y = float(vec.get('y') or 0)
                z = float(vec.get('z') or 0)
                parts.append(struct.pack("<fff", x, y, z))
            parts.append(_write_mp_string(str(vinyl.get('text', '') or '')))
            parts.append(struct.pack("<I", int(vinyl.get('color', 0) or 0) & 0xFFFFFFFF))
            try: pd = int(vinyl.get('packedData', 0) or 0)
            except Exception: pd = 0
            parts.append(struct.pack("<q", pd))
        return b"".join(parts)
    return b""


def encode_car_to_memorypack(car: dict) -> bytes:
    fields = []
    for fid, name in CPM_FIELD_NAMES.items():
        if name in car and car[name] is not None:
            fields.append((fid, name, car[name]))
    fields.sort(key=lambda x: x[0])
    parts = [struct.pack("<i", len(fields))]
    for fid, name, value in fields:
        parts.append(struct.pack("<h", fid))
        if name in ('CarID', 'dataVersion', 'flagID'):
            try: iv = int(value)
            except Exception: iv = 0
            parts.append(_write_mp_string(str(iv)))
        elif isinstance(value, str) and _looks_like_base64(value):
            parts.append(_write_mp_string(value))
        else:
            binv = encode_field_value_binary(name, value)
            try:
                compressed = brotli.compress(binv, quality=4)
            except Exception:
                compressed = brotli.compress(binv)
            parts.append(_write_mp_string(base64.b64encode(compressed).decode('ascii')))
    return b"".join(parts)


def encrypt_car_for_save(car: dict, uid: str) -> str:
    car = normalize_car_physics(car)
    clean = sanitize_car_for_encoding(car)
    key = make_xor_key(uid)
    mp = encode_car_to_memorypack(clean)
    compressed = brotli.compress(mp, quality=4)
    encrypted = xor_bytes(compressed, key)
    return "__ver1__" + base64.b64encode(encrypted).decode('ascii')


_session = requests.Session()


def fetch_cars(token: str) -> dict:
    try:
        resp = _session.post(CPM_CARS_FETCH_URL, json={"data": ""}, headers=ios_headers(token), timeout=20)
        if not (200 <= resp.status_code < 300):
            return {"success": False, "error": f"HTTP {resp.status_code}", "status": resp.status_code, "cars": []}
        parsed = resp.json() if resp.text else {}
        if isinstance(parsed, str):
            try:
                parsed = json.loads(parsed)
            except Exception:
                pass
        raw_result = None
        if isinstance(parsed, dict):
            if parsed.get("result") is not None:
                raw_result = parsed["result"]
            elif isinstance(parsed.get("data"), dict) and parsed["data"].get("result") is not None:
                raw_result = parsed["data"]["result"]
        if raw_result is None:
            return {"success": True, "cars": []}
        cars = []
        try:
            cars = json.loads(raw_result)
        except Exception:
            m = re.search(r'\[\s*\{[\s\S]*\}\s*\]', str(raw_result))
            if m:
                try:
                    cars = json.loads(m.group(0))
                except Exception:
                    pass
        return {"success": True, "cars": cars if isinstance(cars, list) else []}
    except Exception as e:
        return {"success": False, "error": str(e), "cars": []}


def save_car_encrypted(token: str, car: dict, uid: str, retries: int = 2) -> dict:
    try:
        payload = encrypt_car_for_save(car, uid)
    except Exception as e:
        return {"success": False, "error": f"encode:{str(e)[:80]}"}

    headers = ios_headers(token)
    last = {"success": False, "error": "max_retries"}
    for attempt in range(1, retries + 1):
        try:
            resp = _session.post(CPM_CARS_SAVE_URL, json={"data": payload}, headers=headers, timeout=20)
            if resp.status_code in (401, 403):
                return {"success": False, "auth": True, "status": resp.status_code, "error": f"HTTP {resp.status_code}"}
            if resp.status_code >= 300:
                last = {"success": False, "status": resp.status_code, "error": f"HTTP {resp.status_code}"}
            else:
                if _is_save_success(resp.text):
                    return {"success": True, "status": resp.status_code, "data": resp.text}
                last = {
                    "success": False,
                    "status": resp.status_code,
                    "error": f"body_reject: {resp.text[:160]}"
                }
        except Exception as e:
            last = {"success": False, "error": str(e)[:120]}
        if attempt < retries:
            time.sleep(0.5)
    return last


def save_car_status(token: str, fuid: str, car_entries: List[List]) -> dict:
    from encryption import build_payload
    sparse = entries_to_sparse(car_entries)
    record = {"carIDnStatus": sparse}
    try:
        payload = build_payload(record, fuid, original=None, force_fields={"carIDnStatus"})
    except Exception as e:
        return {"success": False, "message": f"build_payload: {e}"}

    headers = {**GAME_HEADERS, "Authorization": f"Bearer {token}", "Connection": "Keep-Alive"}
    try:
        r = _session.post(
            SAVE_URL,
            json={"data": {"data": payload, "deviceId": fuid[:8]}},
            headers=headers,
            timeout=30,
        )
        if _is_save_success(r.text):
            return {"success": True, "message": "OK"}
        return {"success": False, "message": f"HTTP {r.status_code}: {r.text[:160]}"}
    except Exception as e:
        return {"success": False, "message": str(e)[:120]}


# ─────────────────────────────────────────────────────────────
# UPDATE существующей машины
# ─────────────────────────────────────────────────────────────
def _car_field_equal(car: dict, field_name: str, expected) -> bool:
    actual = car.get(field_name)
    if actual == expected:
        return True
    if isinstance(actual, list) and isinstance(expected, list):
        return sorted(actual) == sorted(expected)
    return False


def update_car_fields(
    token: str,
    uid: str,
    car: dict,
    fields_update: Dict[str, Any],
    login_fn=None,
    tgt_email: str = None,
    tgt_password: str = None,
) -> dict:
    car_id = car_id_of(car)
    if car_id is None:
        return {"success": False, "error": "no_car_id"}

    def _check():
        r = fetch_cars(token)
        if not r.get("success"):
            return None
        for c in r["cars"]:
            if car_id_of(c) == car_id:
                for k, v in fields_update.items():
                    if not _car_field_equal(c, k, v):
                        return False
                return True
        return None

    # Попытка 1: обычный save
    new_car = json.loads(json.dumps(car))
    for k, v in fields_update.items():
        new_car[k] = v
    if isinstance(new_car.get("Vynils"), dict):
        new_car["Vynils"]["CarID"] = car_id

    r1 = save_car_encrypted(token, new_car, uid, retries=1)
    if r1.get("auth") and login_fn:
        lr = login_fn(tgt_email, tgt_password)
        if lr.get("ok"):
            token = lr["auth"]
            r1 = save_car_encrypted(token, new_car, uid, retries=1)

    if r1.get("success"):
        time.sleep(3.0)
        if _check():
            return {"success": True, "method": "save_ok"}

    # Попытка 2: с dataVersion + 1
    new_car2 = json.loads(json.dumps(car))
    for k, v in fields_update.items():
        new_car2[k] = v
    if isinstance(new_car2.get("Vynils"), dict):
        new_car2["Vynils"]["CarID"] = car_id
    new_car2["dataVersion"] = int(new_car2.get("dataVersion", 0) or 0) + 1

    r2 = save_car_encrypted(token, new_car2, uid, retries=1)
    if r2.get("auth") and login_fn:
        lr = login_fn(tgt_email, tgt_password)
        if lr.get("ok"):
            token = lr["auth"]
            r2 = save_car_encrypted(token, new_car2, uid, retries=1)

    if r2.get("success"):
        time.sleep(3.0)
        if _check():
            return {"success": True, "method": "bump_version"}

    return {"success": False, "error": "update_not_applied_by_server"}


# ─────────────────────────────────────────────────────────────
# КЛОНИРОВАНИЕ (не трогает существующие)
# ─────────────────────────────────────────────────────────────
def clone_cars_sync(
    tgt_email: str,
    tgt_password: str,
    src_cars_to_clone: List[dict],
    src_uid: Optional[str] = None,
    tgt_token: Optional[str] = None,
    tgt_uid: Optional[str] = None,
    cpm_id: Optional[str] = None,
    existing_tgt_cars: Optional[List[dict]] = None,
    progress_cb=None,
    max_workers: int = 5,
    login_fn=None,
) -> dict:
    result = {
        "success": False, "ok": 0, "fail": 0, "skipped": 0,
        "total": len(src_cars_to_clone),
        "stage": "INIT", "failed": [], "tgt_token": tgt_token, "tgt_uid": tgt_uid,
    }

    if not tgt_token or not tgt_uid:
        if login_fn is None:
            result["stage"] = "LOGIN"
            result["error"] = "no_login_fn_and_no_token"
            return result
        lr = login_fn(tgt_email, tgt_password)
        if not lr.get("ok"):
            result["stage"] = "LOGIN"
            result["error"] = lr.get("message", "login_fail")
            return result
        tgt_token, tgt_uid = lr["auth"], lr["firebase_uid"]

    if existing_tgt_cars is None:
        r = fetch_cars(tgt_token)
        if not r.get("success") and r.get("status") in (401, 403) and login_fn:
            lr = login_fn(tgt_email, tgt_password)
            if lr.get("ok"):
                tgt_token, tgt_uid = lr["auth"], lr["firebase_uid"]
                r = fetch_cars(tgt_token)
        if not r.get("success"):
            result["stage"] = "FETCH_TGT"
            result["error"] = r.get("error", "fetch_fail")
            return result
        existing_tgt_cars = r["cars"]

    result["tgt_token"] = tgt_token
    result["tgt_uid"] = tgt_uid

    if not cpm_id:
        cpm_id = _generate_random_cpm_id()

    existing_ids = set()
    for c in existing_tgt_cars:
        cid = car_id_of(c)
        if cid is not None:
            existing_ids.add(cid)

    prepared_new = []
    for car in src_cars_to_clone:
        cid = car_id_of(car)
        if cid is not None and cid in existing_ids:
            result["skipped"] += 1
            continue
        try:
            c2 = json.loads(json.dumps(car))
            prepared_new.append(prepare_car(c2, cpm_id))
        except Exception as e:
            result["failed"].append({"CarID": cid, "stage": "PREPARE", "error": str(e)[:120]})

    if not prepared_new:
        result["success"] = True
        result["stage"] = "DONE"
        result["cpm_id"] = cpm_id
        return result

    merged_entries = []
    for c in existing_tgt_cars:
        cid = car_id_of(c)
        if cid is None or cid < 0:
            continue
        gen = generated_id_from_car(c) or ''
        merged_entries.append([cid, gen])
    for c in prepared_new:
        cid = car_id_of(c)
        if cid is None or cid < 0:
            continue
        gen = generated_id_from_car(c) or f"{cpm_id}_{cid}XX000"
        merged_entries.append([cid, gen])

    sr = save_car_status(tgt_token, tgt_uid, merged_entries)
    if not sr.get("success") and login_fn:
        lr = login_fn(tgt_email, tgt_password)
        if lr.get("ok"):
            tgt_token, tgt_uid = lr["auth"], lr["firebase_uid"]
            result["tgt_token"] = tgt_token
            result["tgt_uid"] = tgt_uid
            sr = save_car_status(tgt_token, tgt_uid, merged_entries)
    if not sr.get("success"):
        result["stage"] = "STATUS_SAVE"
        result["error"] = sr.get("message", "status_fail")
        return result

    ok = 0
    total = len(prepared_new)

    def _task(car_data):
        nonlocal tgt_token, tgt_uid
        res = save_car_encrypted(tgt_token, car_data, tgt_uid, retries=2)
        if not res.get("success") and res.get("auth") and login_fn:
            lr = login_fn(tgt_email, tgt_password)
            if lr.get("ok"):
                tgt_token, tgt_uid = lr["auth"], lr["firebase_uid"]
                res = save_car_encrypted(tgt_token, car_data, tgt_uid, retries=2)
        return car_data.get("CarID"), res

    done = 0
    with ThreadPoolExecutor(max_workers=max(1, int(max_workers))) as ex:
        futures = [ex.submit(_task, car) for car in prepared_new]
        for fut in as_completed(futures):
            cid, sr2 = fut.result()
            done += 1
            if sr2.get("success"):
                ok += 1
            else:
                result["failed"].append({
                    "CarID": cid,
                    "stage": "CAR_SAVE",
                    "error": sr2.get("error", "unknown")
                })
            if progress_cb:
                try:
                    progress_cb(done, total, ok, total - ok)
                except Exception:
                    pass

    result["ok"] = ok
    result["fail"] = total - ok
    result["success"] = ok > 0 or (total == 0 and result["skipped"] > 0)
    result["stage"] = "DONE"
    result["cpm_id"] = cpm_id
    return result


# ─────────────────────────────────────────────────────────────
# УСТАНОВКА МИГАЛОК
# ─────────────────────────────────────────────────────────────
def install_sirens_on_all_cars(
    token: str,
    uid: str,
    record: dict,
    cpm_id: str,
    siren_ids: Optional[List[int]] = None,
    login_fn=None,
    tgt_email: str = None,
    tgt_password: str = None,
    progress_cb=None,
    max_workers: int = 3,
) -> dict:
    if siren_ids is None:
        siren_ids = [0] * 28
        siren_ids[11] = 4

    r = fetch_cars(token)
    if not r.get("success") and login_fn:
        lr = login_fn(tgt_email, tgt_password)
        if lr.get("ok"):
            token = lr["auth"]
            r = fetch_cars(token)
    if not r.get("success"):
        return {"success": False, "error": r.get("error", "fetch_fail"),
                "ok": 0, "fail": 0, "total": 0, "failed_ids": []}

    cars = r["cars"]
    if not cars:
        return {"success": False, "error": "No cars in garage",
                "ok": 0, "fail": 0, "total": 0, "failed_ids": []}

    total = len(cars)
    ok_count = 0
    fail_count = 0
    failed_ids = []

    def _task(car):
        cid = car_id_of(car)
        try:
            # ★ Модифицируем Base64 строку напрямую
            current_sirens = car.get("installedPoliceLights")
            if isinstance(current_sirens, str) and current_sirens:
                new_sirens = _modify_sirens_b64(current_sirens, siren_ids)
            else:
                # Если пусто, создаем с нуля
                new_raw = struct.pack("<i", len(siren_ids))
                for v in siren_ids:
                    new_raw += struct.pack("<i", v)
                new_sirens = base64.b64encode(brotli.compress(new_raw)).decode('ascii')

            res = update_car_fields(
                token=token, uid=uid, car=car,
                fields_update={"installedPoliceLights": new_sirens},
                login_fn=login_fn, tgt_email=tgt_email, tgt_password=tgt_password,
            )
            return cid, res
        except Exception as e:
            return cid, {"success": False, "error": str(e)[:120]}

    done = 0
    with ThreadPoolExecutor(max_workers=max(1, int(max_workers))) as ex:
        futures = [ex.submit(_task, car) for car in cars]
        for fut in as_completed(futures):
            cid, sr = fut.result()
            done += 1
            if sr.get("success"):
                ok_count += 1
            else:
                fail_count += 1
                failed_ids.append(cid)
            if progress_cb:
                try:
                    progress_cb(done, total, ok_count, fail_count)
                except Exception:
                    pass

    return {
        "success": ok_count > 0,
        "ok": ok_count,
        "fail": fail_count,
        "total": total,
        "failed_ids": failed_ids,
        "error": None if ok_count > 0 else "update_not_applied_by_server",
    }


# ─────────────────────────────────────────────────────────────
# ПЕРЕНОС ВИНИЛОВ
# ─────────────────────────────────────────────────────────────
def transfer_vinyls_sync(
    token: str,
    uid: str,
    record: dict,
    cpm_id: str,
    source_car_id: int,
    target_car_id: int,
    login_fn=None,
    tgt_email: str = None,
    tgt_password: str = None,
) -> dict:
    r = fetch_cars(token)
    if not r.get("success") and login_fn:
        lr = login_fn(tgt_email, tgt_password)
        if lr.get("ok"):
            token = lr["auth"]
            r = fetch_cars(token)
    if not r.get("success"):
        return {"success": False, "error": r.get("error", "fetch_fail")}

    cars = r["cars"]
    src_car = next((c for c in cars if car_id_of(c) == int(source_car_id)), None)
    tgt_car = next((c for c in cars if car_id_of(c) == int(target_car_id)), None)
    if not src_car:
        return {"success": False, "error": f"Source car {source_car_id} not found"}
    if not tgt_car:
        return {"success": False, "error": f"Target car {target_car_id} not found"}
    if source_car_id == target_car_id:
        return {"success": False, "error": "Source and target are the same car"}

    fields_update = {}
    
    # ★ Модифицируем Base64 строку винила кузова
    if "Vynils" in src_car:
        v = src_car["Vynils"]
        if isinstance(v, str):
            fields_update["Vynils"] = _modify_vynils_b64(v, target_car_id)
        elif isinstance(v, dict):
            v_dict = json.loads(json.dumps(v))
            v_dict["CarID"] = int(target_car_id)
            fields_update["Vynils"] = v_dict

    # Винил окон просто копируем как строку
    if "WindowVinyls" in src_car:
        w = src_car["WindowVinyls"]
        if isinstance(w, str):
            fields_update["WindowVinyls"] = w
        elif isinstance(w, list):
            fields_update["WindowVinyls"] = json.loads(json.dumps(w))

    if not fields_update:
        return {"success": False, "error": "Source car has no vinyls"}

    result = update_car_fields(
        token=token, uid=uid, car=tgt_car,
        fields_update=fields_update,
        login_fn=login_fn, tgt_email=tgt_email, tgt_password=tgt_password,
    )

    if result.get("success"):
        return {"success": True, "message": "Vinyls transferred successfully"}
    return {"success": False, "error": result.get("error", "transfer_failed")}