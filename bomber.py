import threading, time
from config import MESSAGE_DELAY
import credits as credit_store
import history


class Bomber:
    def __init__(self, am):
        self.am = am
        self.running = False
        self.thread = None
        self.stop_event = threading.Event()
        self.sent = 0
        self.target = 0
        self.failed = 0

    def start(self, uid, phone, msg, count):
        if self.running:
            return False, "Already running"
        if count <= 0:
            return False, "Count > 0"
        bal = credit_store.get_credits(uid)
        if bal < count:
            return False, f"Credits kam. Available: {bal}, chahiye: {count}"
        accounts = self.am.get_logged_in()
        if not accounts:
            return False, "Koi account logged in nahi"
        self.running = True
        self.stop_event.clear()
        self.sent = 0
        self.target = count
        self.failed = 0
        self.thread = threading.Thread(
            target=self._run, args=(uid, accounts, phone, msg, count), daemon=True
        )
        self.thread.start()
        return True, f"{count} msgs, {len(accounts)} accounts"

    def _run(self, uid, accounts, phone, msg, count):
        idx = 0
        n = len(accounts)
        try:
            while not self.stop_event.is_set() and self.sent < count:
                if credit_store.get_credits(uid) <= 0:
                    break
                acc = accounts[idx % n]
                idx += 1
                if not acc.logged_in:
                    continue
                try:
                    acc.send_message(phone, msg)
                    credit_store.deduct_credit(uid)
                    self.sent += 1
                except Exception:
                    self.failed += 1
                    time.sleep(1)
                    continue
                time.sleep(MESSAGE_DELAY)
        finally:
            self.running = False
            history.add(uid, "bomber", f"{phone} {self.sent}/{count}")

    def stop(self):
        self.stop_event.set()
        self.running = False

    def status(self):
        return {"running": self.running, "sent": self.sent,
                "target": self.target, "failed": self.failed}