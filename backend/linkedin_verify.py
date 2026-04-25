"""
LinkedIn Verification Script - Enter code 404182
"""

import asyncio
from playwright.async_api import async_playwright

LINKEDIN_EMAIL = "mohsenah.alshamrani1@gmail.com"
LINKEDIN_PASSWORD = "AeGe13579@"
VERIFICATION_CODE = "404182"


async def main():
    print("=" * 60)
    print("[AEROAPPLY] LinkedIn Verification")
    print("=" * 60)
    print(f"\nVerification code: {VERIFICATION_CODE}")
    print("=" * 60)

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1400, "height": 900})
        page = await context.new_page()

        try:
            print("\n[*] Opening LinkedIn login...")
            await page.goto("https://www.linkedin.com", timeout=60000)
            await asyncio.sleep(3)

            # Check if already logged in
            if "login" not in page.url:
                print("[OK] Already logged in!")
            else:
                print("[*] Logging in...")
                # Try different selectors for login form
                try:
                    await page.wait_for_selector('#username', timeout=5000)
                    await page.fill('#username', LINKEDIN_EMAIL)
                    await asyncio.sleep(0.3)
                    await page.fill('#password', LINKEDIN_PASSWORD)
                    await asyncio.sleep(0.3)
                    await page.click('[type="submit"]')
                    print("[OK] Login submitted")
                    await asyncio.sleep(5)
                except:
                    print("[WARNING] Standard login form not found, trying alternatives...")

            # Check for verification
            print(f"\n[*] Current URL: {page.url}")

            if "checkpoint" in page.url or "challenge" in page.url or "verify" in page.url:
                print("\n" + "=" * 60)
                print("[!] VERIFICATION REQUIRED")
                print("=" * 60)

                await asyncio.sleep(2)

                # Try to find verification input
                selectors_to_try = [
                    'input[id*="verification"]',
                    'input[placeholder*="code" i]',
                    'input[id*="code"]',
                    'input[name*="pin"]',
                    'input[type="text"][maxlength="6"]',
                    '.verification-input input',
                    '#email-pin'
                ]

                for selector in selectors_to_try:
                    try:
                        inputs = await page.query_selector_all(selector)
                        for inp in inputs:
                            if await inp.is_visible():
                                print(f"[OK] Found input: {selector}")
                                await inp.fill(VERIFICATION_CODE)
                                await asyncio.sleep(0.5)

                                # Try to submit
                                await page.keyboard.press("Enter")
                                print("[OK] Code submitted!")
                                break
                    except:
                        pass

                print("[*] Waiting for verification to process...")
                await asyncio.sleep(5)

            # Check final state
            print(f"\n[*] Final URL: {page.url}")

            if "feed" in page.url or "mynetwork" in page.url:
                print("\n[OK] LOGIN SUCCESSFUL!")
                print("[*] You are now logged into LinkedIn!")
            else:
                print("\n[!] Please complete login manually in the browser.")
                print("[!] Enter verification code: 404182")
                print("[!] Then navigate to jobs search.")

            print("\n" + "=" * 60)
            print("[*] Browser will stay open for 3 minutes.")
            print("[*] Complete any remaining verification manually.")
            print("[*] Then you can search and apply for jobs!")
            print("=" * 60)

            await asyncio.sleep(180)

        except Exception as e:
            print(f"[ERROR] {e}")
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
