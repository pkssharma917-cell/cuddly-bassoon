import os, json, threading, random, string
from config import GIFTCODES_FILE

_lock = threading.Lock()


def _load():
    if os.path.exists(GIFTCODES_FILE):
        with open(GIFTCODES_FILE) as f:
            return json.load(f)
    return {}


def _save(d):
    with open(GIFTCODES_FILE, "w") as f:
        json.dump(d, f, indent=2)


def generate_code(credits, max_uses=1):
    code = "GIFT-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
    with _lock:
        d = _load()
        d[code] = {"credits": credits, "max_uses": max_uses, "used_by": []}
        _save(d)
    return code


def claim_code(uid, code):
    with _lock:
        d = _load()
        code = code.strip().upper()
        if code not in d:
            return False, "Invalid code"
        e = d[code]
        if str(uid) in e["used_by"]:
            return False, "Already claimed"
        if len(e["used_by"]) >= e["max_uses"]:
            return False, "Expired"
        e["used_by"].append(str(uid))
        _save(d)
        return True, e["credits"]


def list_codes():
    with _lock:
        return _load()