import os, json, threading, time
from config import HISTORY_FILE

_lock = threading.Lock()


def _load():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE) as f:
            return json.load(f)
    return []


def _save(d):
    with open(HISTORY_FILE, "w") as f:
        json.dump(d, f, indent=2)


def add(uid, action, detail):
    with _lock:
        d = _load()
        d.append({"user_id": str(uid), "action": action, "detail": detail, "ts": int(time.time())})
        _save(d)


def get_user(uid, limit=20):
    with _lock:
        d = _load()
        return [x for x in d if x["user_id"] == str(uid)][-limit:]