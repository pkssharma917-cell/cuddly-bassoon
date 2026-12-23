import os, json, threading, time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from config import CHROME_PROFILE_BASE, WA_URL, ACCOUNTS_FILE


class WhatsAppAccount:
    def __init__(self, aid):
        self.id = aid
        self.dir = os.path.abspath(os.path.join(CHROME_PROFILE_BASE, aid))
        os.makedirs(self.dir, exist_ok=True)
        self.driver = None
        self.lock = threading.Lock()
        self.logged_in = False

    def start_and_login(self, timeout=120):
        opts = webdriver.ChromeOptions()
        opts.add_argument(f"--user-data-dir={self.dir}")
        opts.add_argument("--start-maximized")
        opts.add_argument("--disable-blink-features=AutomationControlled")
        opts.add_experimental_option("excludeSwitches", ["enable-automation"])
        opts.add_experimental_option("useAutomationExtension", False)
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=opts)
        self.driver.get(WA_URL)
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.ID, "side"))
            )
            self.logged_in = True
            return True
        except Exception:
            self.logged_in = False
            return False

    def send_message(self, phone, msg):
        if not self.driver:
            raise RuntimeError("Not started")
        p = phone.replace("+", "").replace(" ", "").replace("-", "")
        url = f"{WA_URL}send?phone={p}&text={msg}"
        with self.lock:
            self.driver.get(url)
            btn = WebDriverWait(self.driver, 30).until(
                EC.element_to_be_clickable(
                    (By.XPATH, '//button[@aria-label="Send"] | //span[@data-icon="send"]')
                )
            )
            btn.click()
            time.sleep(2)
        return True

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None


class AccountManager:
    def __init__(self):
        self.accounts = {}
        self._load()

    def _load(self):
        if os.path.exists(ACCOUNTS_FILE):
            with open(ACCOUNTS_FILE) as f:
                data = json.load(f)
            for aid in data.get("accounts", []):
                self.accounts[aid] = WhatsAppAccount(aid)

    def _save(self):
        with open(ACCOUNTS_FILE, "w") as f:
            json.dump({"accounts": list(self.accounts.keys())}, f)

    def add_account(self, aid):
        if aid in self.accounts:
            acc = self.accounts[aid]
            if acc.logged_in:
                return True, "Already logged in"
            ok = acc.start_and_login()
            return ok, "Logged in" if ok else "QR timeout"
        acc = WhatsAppAccount(aid)
        self.accounts[aid] = acc
        self._save()
        ok = acc.start_and_login()
        return ok, "Logged in" if ok else "QR timeout"

    def list_accounts(self):
        return [{"id": a, "logged_in": x.logged_in} for a, x in self.accounts.items()]

    def get_logged_in(self):
        return [a for a in self.accounts.values() if a.logged_in]

    def shutdown(self):
        for a in self.accounts.values():
            a.close()