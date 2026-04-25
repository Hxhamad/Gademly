"""
LinkedIn Multi-Search Auto-Apply Script
Uses stealth browser to avoid detection
"""

import asyncio
import sys
import io
import os
import time
import random
from playwright.async_api import async_playwright

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

USER_PROFILE = {
    "first_name": "Mohsen",
    "last_name": "Al-Shamrani",
    "email": "mohsenah.alshamrani1@gmail.com",
    "phone": "+966 559990090",
}

LINKEDIN_EMAIL = "mohsenah.alshamrani1@gmail.com"
LINKEDIN_PASSWORD = "AeGe13579@"

SEARCH_CONFIGS = [
    {"name": "General Teaching", "keywords": "teaching", "location": "Saudi Arabia"},
    {"name": "Islamic Studies", "keywords": "Islamic studies teacher", "location": "Saudi Arabia"},
    {"name": "Religion Teacher", "keywords": "religion teacher Islamic", "location": "Saudi Arabia"},
    {"name": "Islamic AR", "keywords": "معلم دين اسلامي", "location": "Saudi Arabia"},
]


async def human_delay(min_ms=300, max_ms=800):
    await asyncio.sleep(random.randint(min_ms, max_ms) / 1000)


async def login_to_linkedin(page):
    print("[*] Opening LinkedIn login...")

    await page.goto("https://www.linkedin.com/login", timeout=120000)
    await human_delay(2000, 4000)

    # Check if already logged in
    if any(x in page.url for x in ["feed", "mynetwork", "jobs"]):
        print("[OK] Already logged in!")
        return True

    # Wait for login form to be ready
    print("[*] Waiting for login form...")
    try:
        # Try multiple selectors for username field
        for sel in ['#username', 'input[name="session_key"]', 'input[autocomplete="username"]']:
            try:
                await page.wait_for_selector(sel, timeout=5000)
                print(f"[OK] Found login field: {sel}")
                break
            except:
                continue
        else:
            # None found, reload and wait longer
            print("[WARNING] Standard selectors not found, reloading...")
            await page.reload()
            await human_delay(2000, 4000)
            await page.wait_for_selector('#username', timeout=30000)
    except Exception as e:
        print(f"[INFO] Current URL: {page.url}")
        print(f"[ERROR] Wait failed: {e}")
        if "feed" in page.url or "mynetwork" in page.url:
            print("[OK] Already logged in!")
            return True
        return False

    # Fill login
    print("[*] Entering credentials...")
    await page.fill('#username', LINKEDIN_EMAIL)
    await human_delay(300, 600)
    await page.fill('#password', LINKEDIN_PASSWORD)
    await human_delay(300, 600)

    print("[*] Clicking login...")
    await page.click('[type="submit"]')
    await human_delay(4000, 7000)

    # Check for checkpoint - wait for verification code file
    if "checkpoint" in page.url or "challenge" in page.url:
        print("\n" + "=" * 60)
        print("[!] LINKEDIN VERIFICATION REQUIRED!")
        print("[!] LinkedIn sent a code to your email/phone")
        print("[!] Check your email or phone for the code")
        print("=" * 60)

        # Wait for code file - user writes code to this file
        code_file = "C:/Users/Hamad/aeroapply/backend/verification_code.txt"
        print(f"\n[*] Write code to: {code_file}")
        print("[*] Waiting...")

        # Wait for file to exist AND have content
        while True:
            if os.path.exists(code_file):
                try:
                    with open(code_file, 'r') as f:
                        code = f.read().strip()
                    if code and len(code) >= 4:
                        os.remove(code_file)
                        print(f"[*] Got code: {code}")
                        break
                except:
                    pass
            await asyncio.sleep(0.1)
        else:
            print("[INFO] No code file found - automation will pause for manual verification")
            print("[*] Complete verification in the browser window manually")
            print("[*] After verification, the script will continue automatically")

            # Wait for URL to change away from checkpoint
            for _ in range(180):  # 3 more minutes
                if "checkpoint" not in page.url and "challenge" not in page.url:
                    print("[OK] Verification complete!")
                    break
                await asyncio.sleep(1)
            else:
                print("[ERROR] Verification timeout")
                return False

        try:
            # Find verification input field
            verify_input = None
            for sel in ['input[name="pin"]', 'input[autocomplete="one-time-code"]', 'input[id="verification-pin"]', 'input.form-control']:
                verify_input = await page.query_selector(sel)
                if verify_input:
                    break

            if verify_input:
                await verify_input.fill(code)
                await human_delay(500, 1000)
                # Click verify button
                for sel in ['button[type="submit"]', 'button:has-text("Verify")', '[data-test="verify"]']:
                    verify_btn = await page.query_selector(sel)
                    if verify_btn:
                        await verify_btn.click()
                        await human_delay(3000, 5000)
                        print("[*] Verification submitted!")
                        break
            else:
                print("[WARNING] Verification input field not found - please complete in browser")
                await asyncio.sleep(60)  # Give user time to complete manually
        except Exception as e:
            print(f"[WARNING] Error: {e}")

    if "checkpoint" in page.url:
        print("[ERROR] Login failed")
        return False

    print("[OK] Logged in!")
    return True


async def search_and_apply(page, config, max_per_search=10):
    keyword = config["keywords"]
    location = config["location"]
    name = config["name"]

    encoded_keywords = keyword.replace(" ", "%20")
    encoded_location = location.replace(" ", "%20")

    search_url = (
        f"https://www.linkedin.com/jobs/search/"
        f"?keywords={encoded_keywords}"
        f"&location={encoded_location}"
        f"&f_AL=true"
    )

    print(f"\n{'='*60}")
    print(f"[SEARCH] {name}")
    print(f"[KEYWORDS] {keyword}")
    print(f"{'='*60}")

    try:
        await page.goto(search_url, timeout=60000)
        await human_delay(2000, 4000)

        page_title = await page.title()
        print(f"[INFO] {page_title}")

        if "no results" in page_title.lower():
            print("[SKIP] No results")
            return 0

        applied = 0
        attempt = 0

        while applied < max_per_search and attempt < 15:
            attempt += 1

            job_links = await page.query_selector_all('a[href*="/jobs/view/"]')

            if not job_links:
                await page.evaluate("window.scrollBy(0, 500)")
                await human_delay(1000, 2000)
                job_links = await page.query_selector_all('a[href*="/jobs/view/"]')
                if not job_links:
                    break

            job_link = job_links[0]
            href = await job_link.get_attribute('href') or ""

            if '/jobs/view/' not in href:
                continue

            job_id = href.split('/jobs/view/')[1].split('?')[0]
            title = job_id.replace('-', ' ')[:45]

            print(f"\n[{applied + 1}/{max_per_search}] {title}...")

            try:
                await job_link.click(timeout=8000)
                await human_delay(1500, 3000)

                # Find Easy Apply button
                easy_apply_btn = None
                for sel in ['button.jobs-apply-button', 'button:has-text("Easy Apply")']:
                    btn = await page.query_selector(sel)
                    if btn and await btn.is_visible():
                        easy_apply_btn = btn
                        break

                if not easy_apply_btn:
                    print("    [SKIP] Not Easy Apply")
                else:
                    btn_text = await easy_apply_btn.text_content() or ""
                    if "Applied" in btn_text or "already" in btn_text.lower():
                        print("    [SKIP] Already applied")
                    else:
                        await easy_apply_btn.click(timeout=5000)
                        await human_delay(1000, 2000)

                        # Fill phone
                        phone_input = await page.query_selector('input[name="phoneNumber"]')
                        if phone_input:
                            await phone_input.fill(USER_PROFILE["phone"])
                            await human_delay(200, 400)

                        # Submit
                        submit_btn = await page.query_selector('button[type="submit"]')
                        if not submit_btn:
                            submit_btn = await page.query_selector('button:has-text("Submit")')

                        if submit_btn:
                            await submit_btn.click(timeout=5000)
                            await human_delay(1000, 2000)
                            print("    [OK] Applied!")
                            applied += 1
                        else:
                            close_btn = await page.query_selector('[aria-label="Close"]')
                            if close_btn:
                                await close_btn.click()
                            print("    [FORM] Multi-step form")

            except Exception as e:
                print(f"    [ERROR] {str(e)[:50]}")

            await page.evaluate("window.scrollBy(0, 350)")
            await human_delay(800, 1500)

        print(f"\n[RESULT] {applied} from '{name}'")
        return applied

    except Exception as e:
        print(f"[ERROR] {str(e)[:60]}")
        return 0


async def main():
    print("=" * 60)
    print("[AEROAPPLY] LinkedIn Multi-Search Auto-Apply")
    print("=" * 60)
    print("\nSearches:")
    for cfg in SEARCH_CONFIGS:
        print(f"  - {cfg['name']}: {cfg['keywords']}")
    print(f"\nMax per search: 10")
    print("=" * 60)

    total_applied = 0

    # Stealth browser args
    browser_args = [
        "--disable-blink-features=AutomationControlled",
        "--no-sandbox",
        "--disable-setuid-sandbox",
        "--disable-dev-shm-usage",
    ]

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=False,
            args=browser_args
        )
        context = await browser.new_context(
            viewport={"width": 1400, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        # Add stealth script
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        try:
            if not await login_to_linkedin(page):
                print("[ERROR] Login failed")
                return 0

            for config in SEARCH_CONFIGS:
                if total_applied >= 40:
                    print("\n[INFO] Daily limit reached")
                    break

                applied = await search_and_apply(page, config, 10)
                total_applied += applied

                if applied > 0:
                    print(f"[PROGRESS] Total: {total_applied}")

            print("\n" + "=" * 60)
            print("[SUMMARY]")
            print(f"[OK] Total: {total_applied} applications")
            print(f"[EMAIL] {USER_PROFILE['email']}")
            print("=" * 60)

            print("\n[*] Browser open for review...")
            await asyncio.sleep(120)

        except Exception as e:
            print(f"\n[ERROR] {e}")
        finally:
            await browser.close()

    return total_applied


if __name__ == "__main__":
    print("\n[!] Opens browser, login, apply to jobs")
    print("[!] Ctrl+C to stop\n")
    result = asyncio.run(main())
    print(f"\n[DONE] {result} applications!")
