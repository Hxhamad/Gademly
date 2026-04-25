"""
LinkedIn Job Application Automation for AeroApply
Engineered with Advanced Stealth and full profile mapping
"""

import asyncio
import sys
import os
import json
import random
import traceback
from playwright.async_api import async_playwright
from app.workers.playwright_stealth import StealthBrowser, HumanMouse

async def main():
    if len(sys.argv) < 3:
        print("[ERROR] Usage: python linkedin_apply.py <email> <password> [profile_json]")
        return 0

    email = sys.argv[1]
    password = sys.argv[2]
    profile_data = {}
    
    if len(sys.argv) > 3:
        try:
            profile_data = json.loads(sys.argv[3])
            print(f"[INFO] Loaded profile: {profile_data.get('name', 'Unknown')}")
        except:
            print("[WARNING] Could not parse profile JSON")

    print("=" * 60)
    print("[AEROAPPLY] LinkedIn Advanced Stealth Automation")
    print("=" * 60)
    
    personal = profile_data.get('personal_info', {})
    first_name = personal.get('first_name', 'User')
    last_name = personal.get('last_name', '')
    phone = personal.get('phone', '')
    cv_path = profile_data.get('resume_pdf_path', '')
    
    print(f"Applying as: {first_name} {last_name}")
    if cv_path:
        print(f"Resume path: {cv_path}")
    
    applied_count = 0
    max_applications = 25

    # Use the advanced StealthBrowser worker
    from app.workers.playwright_stealth import StealthConfig
    config = StealthConfig(headless=False)
    async with StealthBrowser(config=config) as stealth:
        context = await stealth.create_context("linkedin_session")
        page = await context.new_page()
        mouse = HumanMouse(page)

        try:
            # Go to LinkedIn
            print("[*] Opening LinkedIn...")
            await page.goto("https://www.linkedin.com/login", wait_until="networkidle", timeout=60000)
            await stealth.human_delay(1500, 3000)

            # Check if already logged in
            if "feed" in page.url or "jobs" in page.url:
                print("[OK] Already logged in!")
            else:
                # Fill login form with Human-like movements
                print("[*] Logging in...")
                
                # Username
                user_field = None
                for selector in ['#username', 'input[name="session_key"]', 'input[autocomplete="username"]']:
                    user_field = await page.query_selector(selector)
                    if user_field: break
                
                if user_field:
                    await user_field.click()
                    await mouse.type_text(email)
                    await stealth.human_delay(400, 800)
                
                # Password
                pass_field = None
                for selector in ['#password', 'input[name="session_password"]', 'input[type="password"]']:
                    pass_field = await page.query_selector(selector)
                    if pass_field: break
                
                if pass_field:
                    await pass_field.click()
                    await mouse.type_text(password)
                    await stealth.human_delay(500, 1000)
                
                # Submit
                await page.click('button[type="submit"]')
                await stealth.human_delay(3000, 5000)

                # DETECT LOGIN ERRORS
                error_msg = await page.query_selector('.artdeco-inline-feedback--error, [role="alert"]')
                if error_msg:
                    text = await error_msg.inner_text()
                    print(f"[CRITICAL] Login Failed: {text.strip()}")
                    return 0

            # Check for real verification
            if "checkpoint" in page.url or "challenge" in page.url:
                print("\n" + "!" * 60)
                print("ACTION REQUIRED: PLEASE COMPLETE VERIFICATION IN THE BROWSER")
                print("!" * 60)
                # Wait for user to bypass verification manually
                timeout = 0
                while ("checkpoint" in page.url or "challenge" in page.url or "login" in page.url) and timeout < 30:
                    await asyncio.sleep(2)
                    timeout += 1
                    if "feed" in page.url or "jobs" in page.url:
                        break
                if timeout >= 30:
                    print("[ERROR] Verification timed out.")
                    return 0
                print("[OK] Verification bypassed!")

            print("[OK] Session active!")

            # Search for jobs based on profile skills
            keywords = "teaching"
            if profile_data.get('skills') and len(profile_data['skills']) > 0:
                keywords = profile_data['skills'][0]
            
            location = personal.get('country', 'Saudi Arabia')
            search_url = f"https://www.linkedin.com/jobs/search/?keywords={keywords}&location={location}&f_AL=true"
            
            print(f"[*] Searching: {keywords} in {location}")
            await page.goto(search_url, wait_until="networkidle", timeout=60000)
            await stealth.human_delay(2000, 4000)

            # Automation Loop
            while applied_count < max_applications:
                await page.evaluate("window.scrollBy(0, 500)")
                await stealth.human_delay(1000, 2000)
                
                job_cards = await page.query_selector_all(".job-card-container--clickable")
                if not job_cards: break
                
                print(f"[INFO] Processing {len(job_cards)} job listings...")
                
                for card in job_cards:
                    if applied_count >= max_applications: break
                    try:
                        # Scroll and click
                        await card.scroll_into_view_if_needed()
                        box = await card.bounding_box()
                        await mouse.click(box['x'] + 10, box['y'] + 10)
                        await stealth.human_delay(1500, 2500)
                        
                        apply_btn = await page.query_selector("button.jobs-apply-button")
                        if not apply_btn:
                            apply_btn = await page.query_selector("button:has-text('Easy Apply')")
                        
                        if not apply_btn: continue
                            
                        print(f"[*] Starting application for job {applied_count + 1}...")
                        box = await apply_btn.bounding_box()
                        await mouse.click(box['x'] + box['width']/2, box['y'] + box['height']/2)
                        await stealth.human_delay(1500, 2500)
                        
                        # Handle multi-step form
                        for step in range(12):
                            # Handle Resume Upload
                            file_input = await page.query_selector("input[type='file']")
                            if file_input and cv_path and os.path.exists(cv_path):
                                print(f"    [INFO] Uploading resume: {cv_path}")
                                await file_input.set_input_files(cv_path)
                                await stealth.human_delay(1500, 3000)

                            # Handle common text fields (Phone, etc)
                            phone_field = await page.query_selector("input[name*='phoneNumber']")
                            if phone_field and phone:
                                val = await phone_field.get_attribute("value")
                                if not val: 
                                    await phone_field.click()
                                    await mouse.type_text(phone)

                            # Check for Submit
                            submit_btn = await page.query_selector("button:has-text('Submit')")
                            if not submit_btn: submit_btn = await page.query_selector("button[aria-label*='Submit']")
                            
                            if submit_btn:
                                box = await submit_btn.bounding_box()
                                await mouse.click(box['x'] + box['width']/2, box['y'] + box['height']/2)
                                await stealth.human_delay(2000, 4000)
                                print("    [OK] Applied Successfully!")
                                applied_count += 1
                                try: await page.click("button[aria-label='Dismiss']", timeout=2000)
                                except: pass
                                break
                            
                            # Check for Next / Review
                            next_btn = await page.query_selector("button:has-text('Next')")
                            if not next_btn: next_btn = await page.query_selector("button:has-text('Review')")
                            
                            if next_btn:
                                box = await next_btn.bounding_box()
                                await mouse.click(box['x'] + box['width']/2, box['y'] + box['height']/2)
                                await stealth.human_delay(1200, 2500)
                                
                                # Check for error (means we can't solve the question)
                                error = await page.query_selector(".artdeco-inline-feedback--error")
                                if error:
                                    print("    [SKIP] Form requires manual answer.")
                                    break
                                continue
                                
                            break # No more buttons found
                            
                        # Close/Cancel if still open
                        close_btn = await page.query_selector("button[aria-label='Dismiss']")
                        if close_btn:
                            await close_btn.click()
                            await stealth.human_delay(600, 1000)
                            discard_btn = await page.query_selector("button:has-text('Discard')")
                            if discard_btn: await discard_btn.click()

                    except Exception as e:
                        print(f"[WARNING] Step failed: {str(e)[:50]}")
                        try: await page.keyboard.press("Escape")
                        except: pass
                        continue

                # Finished current list
                break 

            print(f"\n[DONE] Automation complete. Total Applied: {applied_count}")

        except Exception as e:
            print(f"\n[CRITICAL ERROR] {str(e)}")
            traceback.print_exc()
        finally:
            await stealth.close()

if __name__ == "__main__":
    asyncio.run(main())
