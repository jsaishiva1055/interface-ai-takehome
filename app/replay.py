import json

from playwright.sync_api import sync_playwright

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

        page.goto("http://127.0.0.1:8000")

        for step in capability.steps:
            print("Running:", step.action, step.target)

            if step.action == "fill":
                value = step.value

                if value == "{{member_id}}":
                    value = inputs["member_id"]

                page.fill(step.target, value)

            elif step.action == "click":
                page.click(step.target)
                page.wait_for_load_state("networkidle")

            elif step.action == "extract":
                page.wait_for_selector(step.target)

                value = page.inner_text(step.target)
                outputs[step.output] = value.strip()

        page.wait_for_selector(capability.success_target)

        browser.close()

    return outputs


if __name__ == "__main__":
    result = replay_capability("67890")

    print()
    print("Replay result:")
    print(result)