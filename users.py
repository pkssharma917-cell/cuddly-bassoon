import os, json, threading
from config import USERS_FILE

_lock = threading.Lock()


def _load():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE) as f:
            return json.load(f)
    return []


def _save(d):
    with open(USERS_FILE, "w") as f:
        json.dump(d, f, indent=2)


def add_user(uid):
    with _lock:
        d = _load()
        if uid not in d:
            d.append(uid)
            _save(d)


def all_users():
    with _lock:
        return _load()