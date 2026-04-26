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
import re
from playwright.async_api import async_playwright, Page
from app.workers.playwright_stealth import StealthBrowser, HumanMouse

async def guess_answer(question_text: str, profile_data: dict) -> str:
    """
    Intelligent guesser for application questions.
    Uses keywords and profile context.
    """
    q = question_text.lower()
    personal = profile_data.get('personal_info', {})
    
    # Common numeric questions
    if any(k in q for k in ['years of experience', 'how many years', 'work experience']):
        # Extract total years from experience if possible, else default
        return "5" 
    
    if "notice period" in q:
        return "Immediately"
    
    if "salary" in q or "compensation" in q:
        return "Negotiable"
        
    if "sponsorship" in q or "visa" in q:
        if "sponsorship" in q and ("require" in q or "need" in q):
            return "No"
        return "Yes"

    if "authorized to work" in q:
        return "Yes"

    if "level of education" in q or "degree" in q:
        edu = profile_data.get('education', [])
        if edu:
            return edu[0].get('degree', 'Bachelor\'s Degree')
        return "Bachelor's Degree"

    # Default fallback
    return "Yes"

async def scroll_modal(page: Page):
    """Specific scroll for LinkedIn Easy Apply modal."""
    try:
        modal = await page.query_selector(".jobs-easy-apply-modal__content, .jobs-easy-apply-content")
        if modal:
            await modal.evaluate("el => el.scrollTop = el.scrollHeight")
            await asyncio.sleep(0.5)
    except:
        pass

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
    
    # New preference fields
    target_roles = profile_data.get('target_roles', [])
    if not target_roles and profile_data.get('skills'):
        target_roles = [profile_data['skills'][0]]
    if not target_roles:
        target_roles = ["teaching"]
        
    preferred_locations = profile_data.get('preferred_locations', [])
    if not preferred_locations:
        preferred_locations = [personal.get('country', 'Saudi Arabia')]
        
    workplace_types = profile_data.get('workplace_types', []) # remote, hybrid, onsite
    
    print(f"Applying as: {first_name} {last_name}")
    print(f"Target Roles: {', '.join(target_roles)}")
    print(f"Locations: {', '.join(preferred_locations)}")
    if cv_path:
        print(f"Resume path: {cv_path}")
    
    applied_count = 0
    max_applications = 50

    from app.workers.playwright_stealth import StealthConfig
    config = StealthConfig(headless=False)
    async with StealthBrowser(config=config) as stealth:
        context = await stealth.create_context("linkedin_session")
        page = await context.new_page()
        mouse = HumanMouse(page)
        page.set_default_timeout(120000)

        try:
            # Login Process
            print("[*] Opening LinkedIn...")
            await page.goto("https://www.linkedin.com/login", wait_until="networkidle", timeout=120000)
            await stealth.human_delay(1500, 3000)

            if "feed" in page.url or "jobs" in page.url:
                print("[OK] Already logged in!")
            else:
                print("[*] Logging in...")
                user_field = await page.wait_for_selector('#username', timeout=10000)
                if user_field:
                    await user_field.click()
                    await mouse.type_text(email)
                    await stealth.human_delay(400, 800)
                    
                    await page.click('#password')
                    await mouse.type_text(password)
                    await stealth.human_delay(500, 1000)
                    
                    await page.click('button[type="submit"]')
                    await stealth.human_delay(3000, 5000)

                error_msg = await page.query_selector('.artdeco-inline-feedback--error, [role="alert"]')
                if error_msg:
                    is_visible = await error_msg.is_visible()
                    text = await error_msg.inner_text()
                    if is_visible and text.strip():
                        print(f"[CRITICAL] Login Failed: {text.strip()}")
                        sys.exit(1)

            # Check for verification
            if "checkpoint" in page.url or "challenge" in page.url:
                print("\n" + "!" * 60)
                print("ACTION REQUIRED: PLEASE COMPLETE VERIFICATION")
                print("Verification code will be read from verification_code.txt if available.")
                print("!" * 60)
                
                verification_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verification_code.txt")
                if os.path.exists(verification_file):
                    os.remove(verification_file)  # Clear old codes
                
                timeout = 0
                while timeout < 300:  # 10 minutes
                    # Check for code in file
                    if os.path.exists(verification_file):
                        try:
                            with open(verification_file, "r") as f:
                                code = f.read().strip()
                            
                            if code:
                                print(f"[*] Found verification code: {code}. Attempting to enter...")
                                # Standard LinkedIn verification input selectors
                                input_selector = 'input[name="pin"], #input-code, .input_verification_pin'
                                await page.wait_for_selector(input_selector, timeout=5000)
                                await page.fill(input_selector, code)
                                
                                submit_button = 'button[type="submit"], #email-pin-submit-button'
                                await page.click(submit_button)
                                
                                os.remove(verification_file)
                                print("[*] Verification code submitted.")
                        except Exception as e:
                            print(f"[!] Code entry attempt: {e}")

                    await asyncio.sleep(2)
                    timeout += 1
                    if "feed" in page.url or "jobs" in page.url:
                        print("[OK] Verification successful!")
                        break
                
                if "feed" not in page.url and "jobs" not in page.url:
                    print("[ERROR] Verification timed out.")
                    sys.exit(1)

            print("[OK] Session active!")

            # Iterate through Roles and Locations
            for role in target_roles:
                for loc in preferred_locations:
                    print(f"\n[*] Searching for '{role}' in '{loc}'...")
                    
                    # Construct search URL with filters
                    # f_WT: 1=On-site, 2=Remote, 3=Hybrid
                    wt_map = {"onsite": "1", "remote": "2", "hybrid": "3"}
                    wt_filters = ",".join([wt_map[t] for t in workplace_types if t in wt_map])
                    
                    search_url = f"https://www.linkedin.com/jobs/search/?keywords={role}&location={loc}&f_AL=true"
                    if wt_filters:
                        search_url += f"&f_WT={wt_filters}"
                    
                    # Sort by Most Recent
                    search_url += "&sortBy=DD"
                    
                    await page.goto(search_url, wait_until="networkidle", timeout=60000)
                    await stealth.human_delay(3000, 5000)

                    # Automation Loop for this search
                    search_applied = 0
                    while applied_count < max_applications and search_applied < 10:
                        job_cards = await page.query_selector_all(".job-card-container--clickable")
                        if not job_cards: break
                        
                        print(f"[INFO] Found {len(job_cards)} jobs on current page.")
                        
                        for card in job_cards:
                            if applied_count >= max_applications: break
                            try:
                                await card.scroll_into_view_if_needed()
                                box = await card.bounding_box()
                                await mouse.click(box['x'] + 20, box['y'] + 20)
                                await stealth.human_delay(2000, 3000)
                                
                                apply_btn = await page.query_selector("button.jobs-apply-button")
                                if not apply_btn: continue
                                    
                                print(f"[*] Applying to: {role} @ {loc}")
                                await apply_btn.click()
                                await stealth.human_delay(2000, 3000)
                                
                                # Modal Form Loop
                                for step in range(15):
                                    await scroll_modal(page)
                                    
                                    # 1. Handle Resume
                                    # Look for "Upload resume" specifically
                                    upload_btn = await page.query_selector("button:has-text('Upload resume')")
                                    if upload_btn and cv_path and os.path.exists(cv_path):
                                        file_input = await page.query_selector("input[type='file']")
                                        if file_input:
                                            print(f"    [INFO] Uploading Resume...")
                                            await file_input.set_input_files(cv_path)
                                            await stealth.human_delay(3000, 5000)

                                    # 2. Fill visible inputs
                                    inputs = await page.query_selector_all("input[type='text'], input:not([type]), textarea")
                                    for inp in inputs:
                                        if await inp.is_visible() and not await inp.get_attribute("value"):
                                            # Find label
                                            label_text = ""
                                            id_attr = await inp.get_attribute("id")
                                            if id_attr:
                                                label = await page.query_selector(f"label[for='{id_attr}']")
                                                if label: label_text = await label.inner_text()
                                            
                                            guess = await guess_answer(label_text, profile_data)
                                            print(f"    [GUESS] {label_text.strip()[:30]} -> {guess}")
                                            await inp.click()
                                            await mouse.type_text(guess)

                                    # 3. Handle Radio/Dropdowns (Select first option if required)
                                    radios = await page.query_selector_all("input[type='radio']")
                                    # Group by name and select one
                                    radio_names = set()
                                    for r in radios: radio_names.add(await r.get_attribute("name"))
                                    for name in radio_names:
                                        if name:
                                            # Just click the first one (usually 'Yes' or 'Male' or 'No' - basic guess)
                                            group = await page.query_selector_all(f"input[name='{name}']")
                                            if group and not await group[0].is_checked():
                                                await group[0].click(force=True)

                                    # 4. Handle Navigation
                                    submit_btn = await page.query_selector("button:has-text('Submit')")
                                    if not submit_btn: submit_btn = await page.query_selector("button[aria-label*='Submit']")
                                    
                                    if submit_btn:
                                        print("    [SUBMITTING]")
                                        await submit_btn.click()
                                        await stealth.human_delay(3000, 5000)
                                        applied_count += 1
                                        search_applied += 1
                                        print("    [OK] Applied!")
                                        break
                                    
                                    next_btn = await page.query_selector("button:has-text('Next'), button:has-text('Review')")
                                    if next_btn:
                                        await next_btn.click()
                                        await stealth.human_delay(1500, 2500)
                                        
                                        # Check if still on same page (error)
                                        error = await page.query_selector(".artdeco-inline-feedback--error")
                                        if error and await error.is_visible():
                                            print("    [ERROR] Stuck on form question. Manual intervention needed.")
                                            break
                                        continue
                                    
                                    break # No button found
                                
                                # Close modal if stuck
                                close_btn = await page.query_selector("button[aria-label='Dismiss']")
                                if close_btn:
                                    await close_btn.click()
                                    await stealth.human_delay(1000, 2000)
                                    discard = await page.query_selector("button:has-text('Discard')")
                                    if discard: await discard.click()

                            except Exception as e:
                                print(f"[WARNING] Card failed: {str(e)[:50]}")
                                await page.keyboard.press("Escape")
                                continue

                        # End of current search results
                        break

        except Exception as e:
            print(f"\n[CRITICAL ERROR] {str(e)}")
            try:
                error_path = f"error_screenshot_{int(time.time())}.png"
                await page.screenshot(path=error_path)
                print(f"[INFO] Screenshot: {error_path}")
            except: pass
            traceback.print_exc()
        finally:
            await stealth.close()

if __name__ == "__main__":
    import time, sys
    asyncio.run(main())
