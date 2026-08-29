import json

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

from app.models import Capability


def load_capability(file_path):
    with open(file_path, "r") as file:
        data = json.load(file)

    return Capability(**data)


def replay_capability(member_id):
    capability = load_capability(
        "artifacts/discovered_get_savings_balance.json"
    )

    inputs = {
        "member_id": member_id
    }

    outputs = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        try:
            page.goto("http://127.0.0.1:8000")

            for step_number, step in enumerate(capability.steps, start=1):
                print("Running:", step.action, step.target)

                if step.action == "fill":
                    value = step.value

                    if value == "{{member_id}}":
                        value = inputs["member_id"]

                    page.fill(step.target, value)

                elif step.action == "click":
                    page.click(step.target)
                    page.wait_for_load_state("networkidle")

                    # Expected business outcome: member does not exist
                    if page.locator("#member-not-found").count() > 0:
                        message = page.inner_text("#member-not-found")

                        return {
                            "status": "business_outcome",
                            "success": False,
                            "step": step_number,
                            "expected": capability.success_target,
                            "observed": message.strip(),
                            "message": "Member was not found"
                        }

                elif step.action == "extract":
                    page.wait_for_selector(
                        step.target,
                        timeout=5000
                    )

                    value = page.inner_text(step.target)
                    outputs[step.output] = value.strip()

            page.wait_for_selector(
                capability.success_target,
                timeout=5000
            )

            return {
                "status": "success",
                "success": True,
                "outputs": outputs
            }

        except PlaywrightTimeoutError as error:
            return {
                "status": "hard_failure",
                "success": False,
                "message": "Expected page element was not found",
                "error": str(error)
            }

        except Exception as error:
            return {
                "status": "hard_failure",
                "success": False,
                "message": "Replay failed unexpectedly",
                "error": str(error)
            }

        finally:
            browser.close()


if __name__ == "__main__":
    result = replay_capability("67890")

    print()
    print("Replay result:")
    print(json.dumps(result, indent=2))