"""
LinkedIn Job Application Automation for AeroApply
Manual verification mode - user completes verification, automation applies to jobs
"""

import asyncio
import sys
from playwright.async_api import async_playwright, Page

# User credentials
LINKEDIN_EMAIL = "mohsenah.alshamrani1@gmail.com"
LINKEDIN_PASSWORD = "AeGe13579@"

# User profile data from CV
USER_PROFILE = {
    "first_name": "Mohsen",
    "last_name": "Al-Shamrani",
    "email": "mohsenah.alshamrani1@gmail.com",
    "phone": "+966 559990090",
    "location": "Saudi Arabia",
    "cv_path": r"C:\Users\Hamad\Downloads\سيرة امي الذاتيه.pdf"
}


async def human_delay(min_ms=200, max_ms=600):
    import random
    await asyncio.sleep(random.randint(min_ms, max_ms) / 1000)


async def main():
    """Main automation function"""
    print("=" * 60)
    print("[AEROAPPLY] LinkedIn Job Application Automation")
    print("=" * 60)
    print(f"\nProfile: {USER_PROFILE['first_name']} {USER_PROFILE['last_name']}")
    print(f"Target: Teaching jobs in Saudi Arabia (Easy Apply)")
    print(f"Daily limit: 25 applications")
    print("=" * 60)

    applied_count = 0
    max_applications = 25

    async with async_playwright() as pw:
        # Launch browser
        browser = await pw.chromium.launch(headless=False)
        context = await browser.new_context(
            viewport={"width": 1400, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )

        page = await context.new_page()

        try:
            # Go to LinkedIn
            print("\n[*] Opening LinkedIn login page...")
            await page.goto("https://www.linkedin.com/login", timeout=60000)
            await human_delay(1000, 2000)

            # Check if already logged in
            if "feed" in page.url or "mynetwork" in page.url:
                print("[OK] Already logged in!")
            else:
                # Fill login form
                print("[*] Filling login form...")
                await page.fill('#username', LINKEDIN_EMAIL)
                await human_delay(200, 400)
                await page.fill('#password', LINKEDIN_PASSWORD)
                await human_delay(200, 400)

                # Click login
                print("[*] Clicking login...")
                await page.click('[type="submit"]')
                await human_delay(3000, 5000)

                # Check for checkpoint/verification
                if "checkpoint" in page.url:
                    print("\n" + "=" * 60)
                    print("[!] VERIFICATION REQUIRED!")
                    print("=" * 60)
                    print("[!] LinkedIn is asking you to verify your identity.")
                    print("[!] Please complete the verification in the browser window.")
                    print("[!] The automation will wait for you...")
                    print("[!] Press ENTER in this terminal when verification is complete.")
                    print("=" * 60)
                    input()  # Wait for user to press Enter

            # Verify we're logged in
            if "checkpoint" in page.url or "login" in page.url:
                print("[ERROR] Still on login page. Please try again.")
                await browser.close()
                return 0

            print("\n[OK] Logged in successfully!")

            # Navigate to job search with direct URL
            print("\n[*] Searching for teaching jobs in Saudi Arabia...")
            search_url = "https://www.linkedin.com/jobs/search/?keywords=teaching&location=Saudi%20Arabia&f_AL=true"
            await page.goto(search_url, timeout=60000)
            await human_delay(3000, 5000)

            print("[OK] Job search page loaded!")

            # Count jobs
            await page.wait_for_timeout(2000)
            all_jobs = await page.query_selector_all('.job-card-container')
            print(f"[INFO] Found {len(all_jobs)} job listings")

            # Check for Easy Apply filter
            try:
                easy_apply_filter = page.locator('button.easy-apply-toggle-filter')
                if await easy_apply_filter.count() > 0:
                    await easy_apply_filter.click()
                    print("[OK] Filtered for Easy Apply jobs")
                    await human_delay(1000, 2000)
            except:
                pass

            # Start applying
            print("\n[*] Starting job applications...")
            print("[*] Each job takes 10-30 seconds...")
            print("[*] Press Ctrl+C to stop anytime")
            print("-" * 50)

            while applied_count < max_applications:
                try:
                    # Get job cards
                    job_cards = await page.query_selector_all('.job-card-container')

                    if not job_cards:
                        print("[WARNING] No more jobs found")
                        break

                    # Get first job
                    job_card = job_cards[0]

                    # Get job title
                    try:
                        title_elem = await job_card.query_selector('.job-card-container__link')
                        if title_elem:
                            title = await title_elem.text_content()
                            title = title.strip()[:50]
                        else:
                            title = "Unknown"
                    except:
                        title = "Unknown"

                    print(f"\n[{applied_count + 1}/{max_applications}] {title}...")

                    # Click job to open details
                    await job_card.click()
                    await human_delay(1500, 2500)

                    # Look for Apply button
                    apply_button = None

                    # Try different button selectors
                    selectors = [
                        'button.jobs-apply-button',
                        'button:has-text("Easy Apply")',
                        '[data-control-name="apply_unified"]'
                    ]

                    for sel in selectors:
                        btn = await page.query_selector(sel)
                        if btn and await btn.is_visible():
                            apply_button = btn
                            break

                    if not apply_button:
                        print("    [SKIP] Not Easy Apply")
                    else:
                        # Click apply
                        await apply_button.click()
                        await human_delay(1000, 2000)

                        # Fill form
                        try:
                            phone_input = await page.query_selector('input[name="phoneNumber"]')
                            if phone_input:
                                await phone_input.fill(USER_PROFILE["phone"])
                                await human_delay(200, 400)
                        except:
                            pass

                        # Look for submit button
                        submit_selectors = [
                            'button:has-text("Submit")',
                            'button:has-text("Send")',
                            '[data-control-name="submit"]'
                        ]

                        submitted = False
                        for sel in submit_selectors:
                            submit_btn = await page.query_selector(sel)
                            if submit_btn and await submit_btn.is_visible():
                                await submit_btn.click()
                                await human_delay(1000, 2000)
                                print("    [OK] Applied!")
                                applied_count += 1
                                submitted = True
                                break

                        if not submitted:
                            # Try Next/Continue
                            next_btn = await page.query_selector('button:has-text("Next")')
                            if next_btn and await next_btn.is_visible():
                                await next_btn.click()
                                await human_delay(500, 1000)
                            print("    [OK] Form started")

                    # Scroll down for next job
                    await page.evaluate("window.scrollBy(0, 400)")
                    await human_delay(500, 1000)

                except Exception as e:
                    print(f"    [WARNING] {str(e)[:50]}")
                    await human_delay(500, 1000)
                    continue

            # Summary
            print("\n" + "=" * 60)
            print("[SUMMARY]")
            print("=" * 60)
            print(f"[OK] Applications submitted: {applied_count}")
            print(f"[INFO] Check mohsenah.alshamrani1@gmail.com for confirmations")
            print("=" * 60)

            print("\n[*] Keeping browser open for review...")
            print("[*] Close browser window to exit")
            await page.wait_for_timeout(60000)

        except KeyboardInterrupt:
            print("\n[INFO] Interrupted by user")
        except Exception as e:
            print(f"\n[ERROR] {str(e)}")
        finally:
            await browser.close()

    return applied_count


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("[INSTRUCTIONS]")
    print("=" * 60)
    print("1. A browser will open with LinkedIn")
    print("2. If verification is required, complete it manually")
    print("3. The automation will start applying to jobs")
    print("4. Press Ctrl+C to stop anytime")
    print("=" * 60 + "\n")

    result = asyncio.run(main())
    print(f"\n[DONE] Finished. Applied to approximately {result} jobs.")
