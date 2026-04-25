"""
LinkedIn Auto-Apply Script - Working Version
Uses correct selectors from actual page structure
"""

import asyncio
from playwright.async_api import async_playwright

USER_PROFILE = {
    "first_name": "Mohsen",
    "last_name": "Al-Shamrani",
    "email": "mohsenah.alshamrani1@gmail.com",
    "phone": "+966 559990090",
}


async def apply_to_job(page, job_link, attempt):
    """Apply to a single job"""
    try:
        # Get job title from href
        href = await job_link.get_attribute('href') or ""
        title = href.split('/jobs/view/')[1].split('-')[0:5]
        title = ' '.join(title)[:40]
        print(f"\n[{attempt}] {title}...")

        # Click on job to open details
        await job_link.click()
        await asyncio.sleep(2)

        # Look for Easy Apply button
        easy_apply_btn = await page.query_selector('button.jobs-apply-button')
        if not easy_apply_btn:
            easy_apply_btn = await page.query_selector('button:has-text("Easy Apply")')

        if not easy_apply_btn:
            print(f"    [SKIP] Not Easy Apply")
            return False

        # Check if already applied
        btn_text = await easy_apply_btn.text_content() or ""
        if "Applied" in btn_text or "already" in btn_text.lower():
            print(f"    [SKIP] Already applied")
            return False

        # Click Apply
        await easy_apply_btn.click()
        await asyncio.sleep(2)

        # Fill phone number
        try:
            phone_input = await page.query_selector('input[name="phoneNumber"]')
            if phone_input:
                await phone_input.fill(USER_PROFILE["phone"])
                await asyncio.sleep(0.5)
        except:
            pass

        # Submit the application
        try:
            # Try to find and click submit button
            submit_btn = await page.query_selector('button[type="submit"]')
            if submit_btn:
                await submit_btn.click()
                await asyncio.sleep(2)
                print(f"    [OK] Applied!")
                return True

            # Try "Submit application" button
            submit_app = await page.query_selector('button:has-text("Submit application")')
            if submit_app:
                await submit_app.click()
                await asyncio.sleep(2)
                print(f"    [OK] Applied!")
                return True

        except:
            pass

        print(f"    [FORM] Form started")
        # Close the dialog
        try:
            close_btn = await page.query_selector('[aria-label="Close"]')
            if close_btn:
                await close_btn.click()
        except:
            pass

        return False

    except Exception as e:
        print(f"    [ERROR] {str(e)[:40]}")
        return False


async def main():
    print("=" * 60)
    print("[AEROAPPLY] LinkedIn Auto-Apply - Working Version")
    print("=" * 60)
    print(f"\nTarget: Teaching jobs in Saudi Arabia")
    print(f"Limit: 25 applications/day")
    print("=" * 60)

    applied = 0
    max_apply = 25
    attempt = 0

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1400, "height": 900})
        page = await context.new_page()

        try:
            # Navigate directly to job search URL
            search_url = (
                "https://www.linkedin.com/jobs/search/"
                "?keywords=teaching%20english%20education"
                "&location=Saudi%20Arabia"
                "&f_AL=true"
            )

            print("\n[*] Opening LinkedIn Jobs...")
            await page.goto(search_url, timeout=60000)
            await asyncio.sleep(4)

            print(f"[OK] Found jobs page")

            print(f"\n[*] Starting applications (max {max_apply})...")
            print("-" * 50)

            while applied < max_apply:
                # Find job links - using actual selector from page
                job_links = await page.query_selector_all('a.base-card__full-link')

                if not job_links:
                    print("\n[INFO] No more jobs in this view")
                    break

                # Process first job
                job_link = job_links[0]
                attempt += 1

                success = await apply_to_job(page, job_link, attempt)
                if success:
                    applied += 1
                    print(f"    Total: {applied}/{max_apply}")

                # Scroll down to load more jobs
                await page.evaluate("window.scrollBy(0, 400)")
                await asyncio.sleep(1.5)

            # Summary
            print("\n" + "=" * 60)
            print("[RESULT]")
            print("=" * 60)
            print(f"[OK] Applications submitted: {applied}")
            print(f"[INFO] Check: mohsenah.alshamrani1@gmail.com")
            print("=" * 60)

            print("\n[*] Browser stays open for 2 minutes...")
            await asyncio.sleep(120)

        except Exception as e:
            print(f"\n[ERROR] {e}")
        finally:
            await browser.close()

    return applied


if __name__ == "__main__":
    print("\n[!] Browser will auto-apply to Easy Apply jobs.")
    print("[!] Press Ctrl+C to stop.\n")
    result = asyncio.run(main())
    print(f"\n[DONE] Applied to {result} jobs!")
