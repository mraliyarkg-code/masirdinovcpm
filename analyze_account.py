import sys
import base64
import struct
import car_clone
from cpm1_api import verify_user

try:
    import brotli
except ImportError:
    brotli = None

def parse_b64_field(b64_str):
    if not isinstance(b64_str, str) or not b64_str:
        return "Пусто"
    try:
        raw = base64.b64decode(b64_str)
        try: raw = brotli.decompress(raw)
        except: pass
        
        # Пробуем прочитать как массив чисел (int)
        if len(raw) >= 4:
            count = struct.unpack_from("<i", raw, 0)[0]
            if 0 <= count < 1000 and len(raw) == 4 + count * 4:
                vals = list(struct.unpack_from(f"<{count}i", raw, 4))
                return f"Массив чисел: {vals}"
        
        # Пробуем прочитать как массив строк
        if len(raw) >= 4:
            count = struct.unpack_from("<i", raw, 0)[0]
            if 0 <= count < 1000:
                vals = []
                pos = 4
                for _ in range(count):
                    if pos + 4 > len(raw): break
                    marker = struct.unpack_from("<i", raw, pos)[0]
                    pos += 4
                    if marker == 0: vals.append("")
                    elif marker < -1:
                        byte_len = -marker - 1
                        if pos + 4 > len(raw): break
                        pos += 4
                        vals.append(raw[pos:pos+byte_len].decode('utf-8', errors='replace'))
                        pos += byte_len
                    else:
                        vals.append(raw[pos:pos+marker].decode('utf-8', errors='replace'))
                        pos += marker
                return f"Массив строк: {vals}"
                
        return f"Неизвестно (Hex): {raw[:20].hex()}"
    except Exception as e:
        return f"Ошибка: {str(e)}"

def analyze(email, password):
    print(f"🔐 Логинимся...")
    token, uid = verify_user(email, password)
    if not token: return

    res = car_clone.fetch_cars(token)
    cars = res.get("cars", [])
    print(f"✅ Найдено машин: {len(cars)}\n")

    for car in cars:
        cid = car_clone.car_id_of(car)
        print(f"🚗 Машина ID: {cid}")
        
        vynils = car.get("Vynils")
        window_vynils = car.get("WindowVinyls")
        sirens = car.get("installedPoliceLights")
        bought_parts = car.get("BoughtParts", [])

        print(f"   🎨 Vynils: {type(vynils).__name__} | {parse_b64_field(vynils) if isinstance(vynils, str) else vynils}")
        print(f"   🪟 WindowVinyls: {type(window_vynils).__name__} | {parse_b64_field(window_vynils) if isinstance(window_vynils, str) else window_vynils}")
        print(f"   🚨 Sirens: {type(sirens).__name__} | {parse_b64_field(sirens) if isinstance(sirens, str) else sirens}")
        print(f"   📦 BoughtParts: {type(bought_parts).__name__} | {parse_b64_field(bought_parts) if isinstance(bought_parts, str) else bought_parts}")
        print("-" * 40)

if __name__ == "__main__":
    analyze(sys.argv[1], sys.argv[2])