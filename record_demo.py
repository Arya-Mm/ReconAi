from playwright.sync_api import sync_playwright
import time
import os

def record_demo():
    print("Starting Playwright to record demo...")
    # Ensure videos directory exists
    os.makedirs("videos", exist_ok=True)
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        # Create a context that records video
        context = browser.new_context(
            record_video_dir="videos/",
            record_video_size={"width": 1920, "height": 1080},
            viewport={"width": 1920, "height": 1080}
        )
        
        page = context.new_page()
        
        try:
            print("Navigating to FastAPI High-Fidelity UI (localhost:8000)...")
            page.goto("http://localhost:8000/", timeout=60000)
            page.wait_for_timeout(3000)
            
            # Scroll down slowly
            page.evaluate("window.scrollBy(0, 500)")
            page.wait_for_timeout(2000)
            page.evaluate("window.scrollBy(0, 500)")
            page.wait_for_timeout(2000)
            
            print("Navigating to Streamlit Backend UI (localhost:8501)...")
            page.goto("http://localhost:8501/", timeout=60000)
            page.wait_for_timeout(3000)
            
            print("Clicking 'Load Demo Dataset'...")
            # Streamlit buttons can be tricky, find by text
            page.locator("text=Load Demo Dataset").click()
            page.wait_for_timeout(2000)
            
            print("Clicking 'Execute Reconciliation Run'...")
            page.locator("text=Execute Reconciliation Run").click()
            
            # Wait for processing to finish (wait for a success metric or just wait 15 seconds)
            print("Waiting for reconciliation to complete...")
            page.wait_for_timeout(15000)
            
            # Scroll to see the table
            page.evaluate("window.scrollBy(0, 600)")
            page.wait_for_timeout(3000)
            
            print("Navigating to Exceptions UI (localhost:8000/exceptions)...")
            page.goto("http://localhost:8000/exceptions", timeout=60000)
            page.wait_for_timeout(4000)
            
        except Exception as e:
            print(f"Error during recording: {e}")
            
        finally:
            print("Closing context and saving video...")
            context.close()
            browser.close()
            print("Video saved in the 'videos/' directory.")

if __name__ == "__main__":
    record_demo()
