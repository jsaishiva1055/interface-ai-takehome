from playwright.sync_api import sync_playwright


def run_test():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        # Open the bank page
        page.goto("http://127.0.0.1:8000")

        # Search for a member
        page.fill("#member-id", "12345")
        page.click("#search-button")

        # Wait for the result
        page.wait_for_selector("#savings-balance")

        # Read the result
        name = page.inner_text("#member-name")
        balance = page.inner_text("#savings-balance")

        print("Member:", name)
        print("Savings balance:", balance)

        # Save one screenshot for evidence
        page.screenshot(path="evidence/playwright_test.png")

        browser.close()


if __name__ == "__main__":
    run_test()