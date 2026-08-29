from playwright.sync_api import sync_playwright

from app.handoff import request_handoff


def run_test():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        page.goto("http://127.0.0.1:8000")

        result = request_handoff(
            goal="Find member savings balance",
            current_step=2,
            reason="Agent needs human help"
        )

        print()
        print("Handoff result:")
        print(result)

        browser.close()


if __name__ == "__main__":
    run_test()