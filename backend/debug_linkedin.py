"""
Debug LinkedIn page structure
"""

import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1400, "height": 900})
        page = await context.new_page()

        print("[*] Opening LinkedIn Jobs...")
        search_url = (
            "https://www.linkedin.com/jobs/search/"
            "?keywords=teaching%20english%20education"
            "&location=Saudi%20Arabia"
            "&f_AL=true"
        )

        await page.goto(search_url, timeout=60000)
        await asyncio.sleep(5)

        # Get page title
        print(f"\nPage title: {await page.title()}")

        # Get all links
        print("\n[*] Looking for job links...")

        # Try to find any links containing job IDs
        links = await page.query_selector_all('a[href*="/jobs/"]')
        print(f"Found {len(links)} job links")

        if links:
            for i, link in enumerate(links[:5]):
                href = await link.get_attribute('href')
                text = await link.text_content()
                print(f"  {i+1}. {text[:50]}... -> {href[:80] if href else 'No href'}")

        # Check for job containers
        containers = await page.query_selector_all('[data-job-id]')
        print(f"\nFound {len(containers)} elements with data-job-id")

        # Check for job cards
        cards = await page.query_selector_all('.job-card')
        print(f"Found {len(cards)} .job-card elements")

        # Get HTML structure
        html = await page.content()
        print(f"\nPage HTML length: {len(html)} characters")

        # Save to file
        with open('linkedin_debug.html', 'w', encoding='utf-8') as f:
            f.write(html)
        print("Saved HTML to linkedin_debug.html")

        print("\n[*] Keeping browser open for 30 seconds...")
        await asyncio.sleep(30)

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
