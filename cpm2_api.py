#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
CPM2 functions: login, king rank, account generation.
"""

import requests
import base64
import random
import string
import os
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

from config import (
    CPM2_API_KEY, CPM2_OG_KEY, CPM2_OG_BASE, CPM2_KEY_ADD,
    CPM2_IV_ADD, CPM2_USER_AGENT
)

# ------------------- DEVICE ID ------------------------------
def gen_device_id():
    return ''.join(random.choice('0123456789abcdef') for _ in range(32))

CPM2_DEVICE_ID = gen_device_id()
_cpm2_session = requests.Session()

# ------------------- CPM2 CRYPTO ----------------------------
class CPM2Crypto:
    def __init__(self, uid):
        self.uid = uid
        self.key = (uid[:8] + CPM2_KEY_ADD).encode()[:16]
        self.iv = (uid[:8] + CPM2_IV_ADD).encode()[:16]
    def encrypt(self, s):
        return base64.b64encode(AES.new(self.key, AES.MODE_CBC, self.iv).encrypt(pad(s.encode(), 16))).decode()

# ------------------- LOGIN ---------------------------------
def cpm2_login(email, pw):
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={CPM2_API_KEY}"
    payload = {"email": email, "password": pw, "returnSecureToken": True, "clientType": "CLIENT_TYPE_ANDROID"}
    try:
        r = requests.post(url, json=payload, timeout=20, verify=False)
        j = r.json()
        if "idToken" in j:
            return {"token": j["idToken"], "uid": j["localId"]}
        return {"error": "Login failed"}
    except:
        return {"error": "Connection error"}

# ------------------- KING RANK ------------------------------
def cpm2_king_rank(email, pw):
    try:
        a = cpm2_login(email, pw)
        if not a or "error" in a:
            return False, f"Login failed: {a.get('error', 'unknown')}"
        token = a["token"]
        uid = a["uid"]
        crypto = CPM2Crypto(uid)
        rating = {
            "cars": 100000, "car_fix": 100000, "car_collided": 100000,
            "car_exchange": 100000, "car_trade": 100000, "car_wash": 100000,
            "slicer_cut": 100000, "drift_max": 100000, "drift": 100000,
            "cargo": 100000, "delivery": 100000, "taxi": 100000,
            "levels": 100000, "gifts": 100000, "fuel": 100000,
            "offroad": 100000, "speed_banner": 100000, "reactions": 100000,
            "police": 100000, "run": 100000, "real_estate": 100000,
            "t_distance": 100000, "treasure": 100000, "block_post": 100000,
            "push_ups": 100000, "burnt_tire": 100000, "passanger_distance": 100000,
            "time": 9999999999, "race_win": 5000
        }
        enc = crypto.encrypt(json.dumps(rating))
        hdrs = {
            "X-Firebase-Token": token,
            "X-Api-Key": CPM2_OG_KEY,
            "Content-Type": "application/json",
            "User-Agent": CPM2_USER_AGENT
        }
        r = _cpm2_session.post(
            f"{CPM2_OG_BASE}/progress-service/v1/rating/update",
            headers=hdrs,
            json={"data": enc},
            timeout=20,
            verify=False
        )
        if r.status_code == 200 and '"code":1' in r.text:
            return True, "Rank upgraded to King (Level 120)"
        return False, "Failed to upgrade rank"
    except Exception as e:
        return False, f"Error: {str(e)}"

# ------------------- GENERATE ACCOUNT -----------------------
def generate_cpm2_account():
    username = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))
    email = f"{username}@flanker.com"
    password = ''.join(random.choices(string.ascii_letters + string.digits, k=12))
    return {"email": email, "password": password}, None