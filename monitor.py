import sys
import time
import requests
import subprocess
from playwright.sync_api import sync_playwright

# --- CONFIGURATION ---
URL = "https://theserverclub.com/?type=vps&provider=&city=&ram=4&cpu=&price=5&arch=&disk=&sort=" # https://vps-in-stock.ovh/
#URL_TEST = "https://theserverclub.com/?type=vps&provider=&city=&ram=4&cpu=&price=15&arch=&disk=&sort="

NTFY_TOPIC = "bazertyfvbnjk876-54678bcd"
CHECK_INTERVAL = 30
# ---------------------

def ensure_playwright_browser():
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            browser.close()
    except Exception:
        print("[*] Missing chromium -> install it")
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
        print("[+] Chromium installed !")

def send_notification(message):
    try:
        requests.post(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=message.encode('utf-8'),
            headers={
                "Title": "OVH Vps-2027 Model1 Available",
                "Priority": "high",
                "Tags": "computer,tada",
                "Click": "https://www.ovhcloud.com/en-ie/vps/configurator/?planCode=vps-2027-model1&"
            }
        )
        print("[+] Notification sended")
    except Exception as e:
        print(f"[-] Error in send : {e}")

def check_website():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        try:
            print(f"Checking {URL}...")
            page.goto(URL, wait_until="networkidle", timeout=30000)
            body_text = page.inner_text("body").lower()
            if not "nothing matches right now" in body_text:
                print("[+] Result found !")
                send_notification(f"Une offre VPS (4Go RAM / <=5$) est disponible sur TheServerClub !\n{URL}")
                return True
            else:
                print("[*] No match found")
                return False
                
        except Exception as e:
            print(f"[-] Error in loading page : {e}")
            return False
        finally:
            browser.close()

if __name__ == "__main__":
    print(f"[*] Starting monitoring ... ({NTFY_TOPIC})")
    ensure_playwright_browser()
    while True:
        found = check_website()
        if found:
            print("[*] Waiting 5 min")
            time.sleep(60 * 5)
        else:
            time.sleep(CHECK_INTERVAL)
