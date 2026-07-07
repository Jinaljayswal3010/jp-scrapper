import re
import time
import os
from playwright.sync_api import sync_playwright

def extract_emails(text):
    """Uses Regular Expressions to locate email addresses within text captions."""
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    return re.findall(email_pattern, text)

def run_scraper():
    # Create a local folder to store browser cookies/session data
    user_data_dir = os.path.join(os.getcwd(), "linkedin_profile_session")
    
    with sync_playwright() as p:
        print("[*] Launching browser with session persistence...")
        context = p.chromium.launch_persistent_context(
            user_data_dir,
            headless=False, # Keep False so you can view the execution during your demo
            args=["--disable-blink-features=AutomationControlled"], # Subtly masks automation flags
            viewport={"width": 1280, "height": 720}
        )
        
        page = context.new_page()
        
        # Navigate to home first to check if we are already logged in
        page.goto("https://www.linkedin.com/feed/", timeout=60000)
        time.sleep(3)
        
        # If we see the login button or get redirected, we need to authenticate
        if "login" in page.url or page.locator("text=Sign in").is_visible() or "checkpoint" in page.url:
            print("\n[!] Action Required: You are not logged in or faced a security check.")
            print("[!] Please enter your credentials and solve any CAPTCHAs/Challenges in the browser window.")
            print("[*] Waiting 60 seconds for manual interaction...")
            time.sleep(60) 
        else:
            print("[✔] Saved login session detected! Skipping login phase...")

        # Targeted search query for Java Developer and Contract roles over the last 24 hours
        search_url = "https://www.linkedin.com/search/results/content/?datePosted=%22past-24h%22&keywords=%22Java%20Developer%22%20AND%20%22Contract%22"
        print("[*] Navigating directly to filtered job posts...")
        
        try:
            page.goto(search_url, timeout=60000)
            page.wait_for_load_state("domcontentloaded", timeout=15000)
        except Exception as e:
            print("[!] Initial navigation timed out or was redirected. Checking browser state...")

        # CRITICAL ADDITION: Actively catch if LinkedIn forces a security checkpoint or login bounce mid-transit
        if "checkpoint" in page.url or "login" in page.url:
            print("\n[!] Security challenge or login wall actively blocking the search page!")
            print("[!] Please clear the verification in the browser window right now.")
            print("[*] Waiting an extra 40 seconds for you to resolve it manually...")
            time.sleep(40)
            
            # Attempt to re-route to the target feed now that it's cleared
            print("[*] Retrying navigation to search results...")
            try:
                page.goto(search_url, timeout=60000)
                page.wait_for_load_state("domcontentloaded", timeout=15000)
            except Exception as retry_err:
                print(f"[❌] Retrying failed: {retry_err}. Exiting to prevent execution context crash.")
                context.close()
                return

        # Scroll down dynamically to load newer posts on the infinite feed
        print("[*] Scrolling to load live content...")
        for i in range(4):
            try:
                page.evaluate("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(3)
            except Exception as eval_err:
                # Safe fallback so a temporary context shift doesn't terminate the entire script execution
                print(f"[*] Scrolling briefly interrupted, waiting a moment...")
                time.sleep(3)

        # Looks broadly for update descriptions/feed content elements 
        post_selectors = [
            ".feed-shared-update-v2__description", 
            ".update-components-text", 
            "span.break-words"
        ]
        
        post_elements = []
        for selector in post_selectors:
            elements = page.locator(selector).all()
            if elements:
                post_elements = elements
                break

        found_emails = set()
        print(f"[*] Extracting information from {len(post_elements)} parsed text chunks...")

        for idx, element in enumerate(post_elements):
            try:
                # Dynamically try to click "see more" if it exists in the post element so text isn't cut off
                see_more = element.locator("text=...see more")
                if see_more.is_visible():
                    see_more.click(timeout=1000)
            except:
                pass 

            try:
                text_content = element.inner_text()
                extracted = extract_emails(text_content)
                if extracted:
                    for email in extracted:
                        if "example.com" not in email and "domain.com" not in email:
                            found_emails.add(email.lower().strip())
                            print(f"   [+] Extracted Recruiter Email: {email}")
            except Exception:
                continue

        context.close()
        
        # Output results directly to file structure
        if found_emails:
            with open("recruiter_emails.txt", "w") as file:
                for email in found_emails:
                    file.write(f"{email}\n")
            print(f"\n[✔] Success! Saved {len(found_emails)} distinct recruiter emails to recruiter_emails.txt")
        else:
            print("\n[❌] No recruiter emails found in the captions of recent posts.")
            print("Tip: If the file is empty, try broader keywords inside the script like 'Hiring Java'.")

if __name__ == "__main__":
    run_scraper()