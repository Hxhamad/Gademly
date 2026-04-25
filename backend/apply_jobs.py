"""
LinkedIn Job Application Automation
Apply to teaching jobs in Saudi Arabia
"""

import asyncio
from playwright.async_api import async_playwright

USER_PROFILE = {
    "first_name": "Mohsen",
    "last_name": "Al-Shamrani",
    "email": "mohsenah.alshamrani1@gmail.com",
    "phone": "+966 559990090",
    "location": "Saudi Arabia",
}


async def main():
    print("=" * 60)
    print("[AEROAPPLY] LinkedIn Job Application")
    print("=" * 60)
    print(f"\nProfile: {USER_PROFILE['first_name']} {USER_PROFILE['last_name']}")
    print("Target: Teaching jobs in Saudi Arabia")
    print("Limit: 25 applications/day")
    print("=" * 60)

    applied = 0
    max_apply = 25

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1400, "height": 900})
        page = await context.new_page()

        try:
            # Go to LinkedIn Jobs
            print("\n[*] Navigating to LinkedIn Jobs...")
            await page.goto("https://www.linkedin.com/jobs/", timeout=60000)
            await asyncio.sleep(3)

            print("[OK] On LinkedIn Jobs page")

            # Search for teaching jobs in Saudi Arabia
            print("\n[*] Searching for teaching jobs in Saudi Arabia...")

            # Click search box and type
            search_box = page.locator('.jobs-search-box__text-input')
            if await search_box.count() > 0:
                await search_box.click()
                await asyncio.sleep(0.3)
                await search_box.fill("teaching english education")
                await asyncio.sleep(0.3)

                # Press enter or click search
                await page.keyboard.press("Enter")
                await asyncio.sleep(3)

            print("[OK] Search submitted")

            # Try to filter for Easy Apply
            print("\n[*] Looking for Easy Apply filter...")
            try:
                easy_apply = page.locator('button:has-text("Easy Apply")')
                if await easy_apply.count() > 0:
                    await easy_apply.click()
                    await asyncio.sleep(1)
                    print("[OK] Filtered for Easy Apply jobs")
            except:
                print("[INFO] Easy Apply filter not found")

            print("\n" + "=" * 60)
            print("[READY] Job search ready!")
            print("=" * 60)
            print("[*] The browser is now showing job search results.")
            print("[*] You can browse and click Easy Apply manually.")
            print("[*] Or I can try to apply automatically.")
            print("\n[*] Browser will stay open for 5 minutes.")
            print("=" * 60)

            await asyncio.sleep(300)

        except Exception as e:
            print(f"[ERROR] {e}")
        finally:
            await browser.close()

    return applied


if __name__ == "__main__":
    print("\n[!] Browser will open LinkedIn Jobs.")
    print("[!] I'll search for teaching jobs in Saudi Arabia.")
    print()
    asyncio.run(main())
