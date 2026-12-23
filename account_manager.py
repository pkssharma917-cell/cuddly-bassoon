import os
import json
import threading
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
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
        self.pairing_code = None

    def _get_service(self):
        try:
            driver_path = ChromeDriverManager().install()
            print(f"[WA] ChromeDriver auto: {driver_path}")
            return Service(driver_path)
        except Exception as e:
            print(f"[WA] Auto driver fail: {e}")
            local = os.path.abspath("chromedriver.exe")
            if os.path.exists(local):
                return Service(local)
            raise RuntimeError("ChromeDriver download fail. Manual chromedriver.exe rakho.")

    def start_and_get_code(self, phone_number: str, timeout=120):
        opts = webdriver.ChromeOptions()
        opts.add_argument(f"--user-data-dir={self.dir}")
        opts.add_argument("--start-maximized")
        opts.add_argument("--disable-blink-features=AutomationControlled")
        opts.add_experimental_option("excludeSwitches", ["enable-automation"])
        opts.add_experimental_option("useAutomationExtension", False)

        try:
            service = self._get_service()
            print(f"[WA] Chrome launch (profile: {self.dir})...")
            self.driver = webdriver.Chrome(service=service, options=opts)
            self.driver.get(WA_URL)
            print("[WA] WhatsApp Web khula.")

            link_btn = WebDriverWait(self.driver, 60).until(
                EC.element_to_be_clickable(
                    (By.XPATH, '//div[@role="button"][contains(., "Link with phone number")]'
                     ' | //button[contains(., "Link with phone number")]'
                     ' | //a[contains(., "Link with phone number")]')
                )
            )
            link_btn.click()
            print("[WA] Link with phone number clicked")

            phone_input = WebDriverWait(self.driver, 30).until(
                EC.presence_of_element_located(
                    (By.XPATH, '//input[@type="tel"] | //input[@aria-label="Phone number"]')
                )
            )
            phone_clean = phone_number.replace("+", "").replace(" ", "").replace("-", "")
            phone_input.clear()
            phone_input.send_keys(phone_clean)
            phone_input.send_keys(Keys.ENTER)
            print(f"[WA] Phone entered: {phone_clean}")

            code_el = WebDriverWait(self.driver, 60).until(
                EC.presence_of_element_located(
                    (By.XPATH, '//div[@data-testid="pairing-code"]'
                     ' | //div[contains(@class,"pairing-code")]'
                     ' | //span[contains(@class,"pairing-code")]'
                     ' | //div[@aria-label="Pairing code"]')
                )
            )
            code = code_el.text.replace("\n", "").replace(" ", "").strip()
            self.pairing_code = code
            print(f"[WA] Pairing code: {code}")
            return True, code

        except Exception as e:
            print(f"[WA] Code generation fail: {e}")
            return False, str(e)

    def wait_for_login(self, timeout=180):
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.ID, "side"))
            )
            self.logged_in = True
            print("[WA] Login successful!")
            return True
        except Exception as e:
            print(f"[WA] Login wait fail: {e}")
            self.logged_in = False
            return False

    def send_message(self, phone, msg):
        if not self.driver:
            raise RuntimeError("Account not started")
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

    def generate_code(self, aid, phone_number):
        if aid not in self.accounts:
            self.accounts[aid] = WhatsAppAccount(aid)
            self._save()
        acc = self.accounts[aid]
        if acc.logged_in:
            return True, "Already logged in"
        return acc.start_and_get_code(phone_number)

    def wait_login(self, aid, timeout=180):
        acc = self.accounts.get(aid)
        if not acc:
            return False, "Account not found"
        return acc.wait_for_login(timeout)

    def list_accounts(self):
        return [{"id": a, "logged_in": x.logged_in} for a, x in self.accounts.items()]

    def get_logged_in(self):
        return [a for a in self.accounts.values() if a.logged_in]

    def shutdown(self):
        for a in self.accounts.values():
            a.close()
