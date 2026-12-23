import os, json, threading
from config import REFERRAL_FILE, REFERRAL_BONUS, REFERRAL_JOIN_BONUS
import credits as credit_store

_lock = threading.Lock()


def _load():
    if os.path.exists(REFERRAL_FILE):
        with open(REFERRAL_FILE) as f:
            return json.load(f)
    return {"referred_by": {}, "counts": {}}


def _save(d):
    with open(REFERRAL_FILE, "w") as f:
        json.dump(d, f, indent=2)


def get_link(bot_username, uid):
    return f"https://t.me/{bot_username}?start=ref_{uid}"


def register(new_uid, ref_uid):
    if new_uid == ref_uid:
        return False, "Self referral not allowed"
    with _lock:
        d = _load()
        if str(new_uid) in d["referred_by"]:
            return False, "Already referred"
        d["referred_by"][str(new_uid)] = str(ref_uid)
        d["counts"][str(ref_uid)] = d["counts"].get(str(ref_uid), 0) + 1
        _save(d)
    credit_store.add_credits(ref_uid, REFERRAL_BONUS)
    credit_store.add_credits(new_uid, REFERRAL_JOIN_BONUS)
    return True, f"+{REFERRAL_BONUS} / +{REFERRAL_JOIN_BONUS}"


def stats(uid):
    with _lock:
        return _load()["counts"].get(str(uid), 0)