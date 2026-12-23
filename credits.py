import os, json, threading
from config import CREDITS_FILE, DEFAULT_CREDITS

_lock = threading.Lock()


def _load():
    if os.path.exists(CREDITS_FILE):
        with open(CREDITS_FILE) as f:
            return json.load(f)
    return {}


def _save(d):
    with open(CREDITS_FILE, "w") as f:
        json.dump(d, f, indent=2)


def get_credits(uid):
    with _lock:
        d = _load()
        k = str(uid)
        if k not in d:
            d[k] = DEFAULT_CREDITS
            _save(d)
        return d[k]


def add_credits(uid, amt):
    with _lock:
        d = _load()
        k = str(uid)
        d[k] = max(0, d.get(k, 0) + int(amt))
        _save(d)
        return d[k]


def deduct_credit(uid):
    with _lock:
        d = _load()
        k = str(uid)
        cur = d.get(k, 0)
        if cur <= 0:
            return 0
        d[k] = cur - 1
        _save(d)
        return d[k]


def transfer_credits(a, b, amt):
    with _lock:
        d = _load()
        ak, bk = str(a), str(b)
        if d.get(ak, 0) < amt:
            return False, "Insufficient credits"
        d[ak] = d.get(ak, 0) - amt
        d[bk] = d.get(bk, 0) + amt
        _save(d)
        return True, f"Transferred {amt}"