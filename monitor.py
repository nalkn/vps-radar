import sys, time, subprocess, requests
from playwright.sync_api import sync_playwright

# --- CONFIGURATION ---
URL = "https://vps-in-stock.ovh/"
TARGET_MODEL = "vps-2027-model1"
IGNORE_HORS_FR = True
ONLY_FRANCE_DC = False
FR_DC_PREFIXES = ("gra", "sbg")  # ("gra", "sbg", "rbx", "par", "eu-west-par", "eu-west-gra", "eu-west-sbg", "eu-west-rbx")

NTFY_TOPIC = "bazertyfvbnjk876-54678bcd"
CHECK_INTERVAL = 30
# ---------------------

def ensure_browser():
    try:
        with sync_playwright() as p:
            p.chromium.launch(headless=True).close()
    except Exception:
        print("[*] Installing chromium...")
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)

def notify(title, msg, urgent=False):
    try:
        requests.post(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=msg.encode("utf-8"),
            headers={
                "Title": title,
                "Priority": "urgent" if urgent else "default",
                "Tags": "rotating_light,fr,computer" if urgent else "warning,computer",
                "Click": f"https://www.ovhcloud.com/fr/vps/configurator/?planCode={TARGET_MODEL}&",
            },
        )
        print("[+] Notification sent")
    except Exception as e:
        print(f"[!] Send error: {e}")

def check_website():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_context(locale="fr-FR", timezone_id="Europe/Paris").new_page()
        try:
            print(f"[*] Checking {URL}...")
            page.goto(URL, wait_until="networkidle", timeout=30000)
            page.wait_for_selector("section.card.model", timeout=15000)

            card = next(
                (c for c in page.locator("section.card.model").all()
                 if TARGET_MODEL in (c.locator(".model-head").text_content() or "")
                 and f"{TARGET_MODEL}.LZ" not in (c.locator(".model-head").text_content() or "")),
                None,
            )
            if not card:
                return False

            results = []
            for row in card.locator("table.stock-table tbody tr").all():
                if "display:none" in (row.get_attribute("style") or "").replace(" ", "").lower():
                    continue
                cells = row.locator("td").all()
                if len(cells) < 2:
                    continue

                loc = (cells[0].locator("b").text_content() or "").strip()
                code = (cells[0].locator("span.code").text_content() or "").strip()
                status = " ".join((cells[1].text_content() or "").split())

                if not any(k in status for k in ("Disponible", "Available")):
                    continue

                hors_fr = "Hors FR" in status or "Not in FR" in status
                cmd_fr = ("Commander" in status or "Order" in status) and not hors_fr
                in_fr = code.startswith(FR_DC_PREFIXES)

                if (IGNORE_HORS_FR and not cmd_fr) or (ONLY_FRANCE_DC and not in_fr):
                    continue

                tag = "[FR]" if in_fr else ("[COMMANDABLE FR]" if cmd_fr else "[HORS FR]")
                results.append((cmd_fr, f"{tag} {loc} ({code})"))

            if not results:
                print("[*] Aucun stock retenu")
                return False

            urgent = any(cmd for cmd, _ in results)
            details = "\n".join(desc for _, desc in results)
            print(f"[+] Match found:\n{details}")
            notify(
                "DISPO COMMANDABLE (FR) : OVH VPS-1 2027 !" if urgent else "OVH VPS-1 2027 Dispo (Hors FR)",
                f"Disponibilité VPS-1 2027 :\n{details}\n\n{URL}",
                urgent,
            )
            return True
        except Exception as e:
            print(f"[!] Error: {e}")
            return False
        finally:
            browser.close()

if __name__ == "__main__":
    print(f"[*] Starting monitoring... ({NTFY_TOPIC})")
    ensure_browser()
    while True:
        time.sleep(300 if check_website() else CHECK_INTERVAL)
