import os, json, threading
from config import SETTINGS_FILE

_lock = threading.Lock()

DEFAULT_SETTINGS = {
    "btn_add_wa": "➕ Add WhatsApp",
    "btn_bomber": "💣 Send Bomber",
    "btn_accounts": "📋 Accounts",
    "btn_credits": "💰 My Credits",
    "btn_gift": "🎁 Claim Gift",
    "btn_referral": "🤝 Referral",
    "btn_history": "📜 History",
    "btn_buy": "🛒 Buy Credits",
    "btn_transfer": "🔁 Transfer Credits",
    "btn_support": "🆘 Support",
    "btn_info": "ℹ️ Info",
    "btn_admin": "⚙️ Admin Panel",
    "upi_id": "example@upi",
    "upi_qr_url": "",
    "price_per_credit": "1 credit = ₹1",
    "bot_name": "WhatsApp Bomber Bot",
    "bot_details": "Yeh bot WhatsApp messages bhejne ke liye hai. Credits ke hisaab se messages jaate hain.",
    "support_text": "Support ke liye owner ko message bhejein.",
    "font_style": "normal",
}


def _load():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE) as f:
            data = json.load(f)
        return {**DEFAULT_SETTINGS, **data}
    return dict(DEFAULT_SETTINGS)


def _save(d):
    with open(SETTINGS_FILE, "w") as f:
        json.dump(d, f, indent=2)


def get_all():
    with _lock:
        return _load()


def get(k):
    with _lock:
        return _load().get(k, DEFAULT_SETTINGS.get(k))


def set_value(k, v):
    with _lock:
        d = _load()
        d[k] = v
        _save(d)
        return d[k]