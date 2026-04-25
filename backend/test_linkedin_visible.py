"""
Standalone LinkedIn Auto-Apply Test Script
Run this directly to see the browser and interact with it
"""

import asyncio
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

USER_PROFILE = {
    "first_name": "Mohsen",
    "last_name": "Al-Shamrani",
    "email": "mohsenah.alshamrani1@gmail.com",
    "phone": "+966 559990090",
}

LINKEDIN_EMAIL = "mohsenah.alshamrani1@gmail.com"
LINKEDIN_PASSWORD = "AeGe13579@"

SEARCHES = [
    {"keywords": "teaching", "location": "Saudi Arabia"},
    {"keywords": "Islamic studies teacher", "location": "Saudi Arabia"},
    {"keywords": "religion teacher Islamic", "location": "Saudi Arabia"},
]


async def human_delay(min_ms=500, max_ms=1500):
    import random
    await asyncio.sleep(random.randint(min_ms, max_ms) / 1000)


async def main():
    print("=" * 60)
    print("[AEROAPPLY] LinkedIn Auto-Apply Test")
    print("=" * 60)
    print(f"\nProfile: {USER_PROFILE['first_name']} {USER_PROFILE['last_name']}")
    print(f"Searches: {[s['keywords'] for s in SEARCHES]}")
    print("=" * 60)

    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        # Launch browser - headless=False so you can see it!
        browser = await pw.chromium.launch(
            headless=False,  # VISIBLE!
            args=['--start-maximized']
        )
        context = await browser.new_context(
            viewport={"width": 1400, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = await context.new_page()

        # Add stealth
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        """)

        try:
            # Login
            print("\n[*] Opening LinkedIn login...")
            await page.goto("https://www.linkedin.com/login", timeout=120000)
            print("[*] Waiting for page to fully render...")
            await asyncio.sleep(5)

            # Check if verification is already required (LinkedIn detected automation)
            if "checkpoint" in page.url or "challenge" in page.url:
                print("\n" + "=" * 60)
                print("[!] LINKEDIN VERIFICATION REQUIRED!")
                print("[!] LinkedIn detected automated access")
                print("[!] Please complete verification in the browser window")
                print("[!] Once verified, the script will continue automatically")
                print("[!] Wait for URL to change away from 'checkpoint' or 'challenge'")
                print("=" * 60)
                # Wait for user to complete verification manually
                try:
                    await page.wait_for_url(lambda url: "checkpoint" not in url and "challenge" not in url, timeout=300)
                    print("[OK] Verification complete!")
                except:
                    print("[!] Timeout - please complete verification manually")
                    print("[*] Press Enter in this terminal when done, or complete in browser...")
                    # Wait for user
                    input()

            # Check if already logged in
            if any(x in page.url for x in ["feed", "mynetwork", "jobs"]):
                print("[OK] Already logged in!")
            else:
                # Wait for login form to appear after any verification
                print("[*] Waiting for login form...")

            # Check if already logged in
            if any(x in page.url for x in ["feed", "mynetwork", "jobs"]):
                print("[OK] Already logged in!")
            else:
                print("[*] Waiting for login form...")
                try:
                    await page.wait_for_selector('#username', timeout=20000)
                except:
                    print(f"[!] Current URL: {page.url}")
                    print("[!] Trying alternative selectors...")
                    # Try alternative selectors
                    for sel in ['input[name="session_key"]', 'input[autocomplete="username"]', '#app__ember-wrapper input']:
                        try:
                            await page.wait_for_selector(sel, timeout=3000)
                            print(f"[OK] Found: {sel}")
                            break
                        except:
                            continue
                    else:
                        print("[!] Taking screenshot...")
                        await page.screenshot(path="login_issue.png")
                        print("[!] Saved screenshot as login_issue.png")
                        print("[!] Page content preview:")
                        content = await page.content()
                        print(content[:500])
                        total_applied = 0
                        raise Exception("Login page issue")

                print("[*] Entering credentials...")
                await page.fill('#username', LINKEDIN_EMAIL)
                await human_delay(300, 600)
                await page.fill('#password', LINKEDIN_PASSWORD)
                await human_delay(300, 600)

                print("[*] Clicking login...")
                await page.click('[type="submit"]')
                await human_delay(5000, 8000)

                # Check for verification
                if "checkpoint" in page.url or "challenge" in page.url:
                    print("\n" + "=" * 60)
                    print("[!] VERIFICATION REQUIRED!")
                    print("[!] LinkedIn sent a code to your email/phone")
                    print("[!] Check and enter the code in the browser")
                    print("[!] Waiting up to 3 minutes for verification...")
                    print("=" * 60)
                    # Wait for verification manually in browser
                    try:
                        await page.wait_for_url(lambda url: "checkpoint" not in url and "challenge" not in url and "login" not in url, timeout=180)
                        print("[OK] Verification complete!")
                    except:
                        print("[!] Still on verification page - please complete manually in browser")
                        # Wait a bit more
                        await asyncio.sleep(180)

            print("\n[OK] Logged in!")
            print("\n[*] Starting job search...")

            total_applied = 0

            for search in SEARCHES:
                print(f"\n{'='*60}")
                print(f"[SEARCH] {search['keywords']} in {search['location']}")
                print(f"{'='*60}")

                keywords = search["keywords"].replace(" ", "%20")
                location = search["location"].replace(" ", "%20")
                url = f"https://www.linkedin.com/jobs/search/?keywords={keywords}&location={location}&f_AL=true"

                await page.goto(url, timeout=60000)
                await human_delay(3000, 5000)

                page_title = await page.title()
                print(f"[INFO] Page: {page_title}")

                if "no results" in page_title.lower():
                    print("[SKIP] No results")
                    continue

                applied = 0
                attempts = 0

                while applied < 10 and attempts < 20:
                    attempts += 1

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

                    print(f"\n[{applied + 1}/10] {title}...")

                    try:
                        await job_link.click(timeout=8000)
                        await human_delay(2000, 3000)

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
                                await human_delay(1500, 2500)

                                phone_input = await page.query_selector('input[name="phoneNumber"]')
                                if phone_input:
                                    await phone_input.fill(USER_PROFILE["phone"])
                                    await human_delay(200, 400)

                                submit_btn = await page.query_selector('button[type="submit"]')
                                if not submit_btn:
                                    submit_btn = await page.query_selector('button:has-text("Submit")')

                                if submit_btn:
                                    await submit_btn.click(timeout=5000)
                                    await human_delay(1500, 2500)
                                    print("    [OK] Applied!")
                                    applied += 1
                                    total_applied += 1
                                else:
                                    close_btn = await page.query_selector('[aria-label="Close"]')
                                    if close_btn:
                                        await close_btn.click()
                                    print("    [FORM] Multi-step form")

                    except Exception as e:
                        print(f"    [ERROR] {str(e)[:40]}")

                    await page.evaluate("window.scrollBy(0, 350)")
                    await human_delay(1000, 2000)

                print(f"\n[RESULT] {applied} applications from this search")

            # Summary
            print("\n" + "=" * 60)
            print("[SUMMARY]")
            print("=" * 60)
            print(f"[OK] Total applications: {total_applied}")
            print("=" * 60)

            print("\n[*] Browser stays open for 2 minutes...")
            await asyncio.sleep(120)

        except Exception as e:
            print(f"\n[ERROR] {e}")
        finally:
            await browser.close()

    return total_applied


if __name__ == "__main__":
    print("\n[!] Browser window will appear - don't close it!")
    print("[!] Watch the automation work\n")
    result = asyncio.run(main())
    print(f"\n[DONE] Applied to {result} jobs!")
