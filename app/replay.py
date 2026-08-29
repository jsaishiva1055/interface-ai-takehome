import json
from datetime import datetime

from playwright.sync_api import (
    sync_playwright,
    TimeoutError as PlaywrightTimeoutError,
)

from app.models import Capability
from app.safety import check_url, check_action


def load_capability(file_path):
    with open(file_path, "r") as file:
        data = json.load(file)

    return Capability(**data)


def redact_inputs(inputs):
    redacted = {}

    for key, value in inputs.items():
        if key == "member_id":
            redacted[key] = "[REDACTED]"
        else:
            redacted[key] = value

    return redacted


def save_evidence(result):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = f"evidence/replay_{timestamp}.json"

    with open(file_path, "w") as file:
        json.dump(result, file, indent=2)

    print("Evidence saved:", file_path)


def mask_sensitive_elements(page):
    try:
        page.evaluate(
            """
            () => {
                const input = document.querySelector('#member-id');

                if (input) {
                    input.value = '[REDACTED]';
                }

                const result = document.querySelector(
                    '#member-id-result'
                );

                if (result) {
                    result.textContent = '[REDACTED]';
                }
            }
            """
        )
    except Exception:
        pass


def save_failure_screenshot(page):
    mask_sensitive_elements(page)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = f"evidence/failure_{timestamp}.png"

    page.screenshot(
        path=file_path,
        full_page=True
    )

    return file_path


def save_failure_dom(page, sensitive_values=None):
    mask_sensitive_elements(page)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = f"evidence/failure_{timestamp}.html"

    html = page.content()

    if sensitive_values:
        for value in sensitive_values:
            if value:
                html = html.replace(
                    str(value),
                    "[REDACTED]"
                )

    with open(file_path, "w") as file:
        file.write(html)

    return file_path


def run_with_retry(action_function, retries=1):
    for attempt in range(retries + 1):
        try:
            return action_function()

        except PlaywrightTimeoutError:
            if attempt == retries:
                raise

            print("Temporary failure. Retrying...")


def replay_capability(member_id):
    capability = load_capability(
        "artifacts/discovered_get_savings_balance.json"
    )

    inputs = {
        "member_id": member_id
    }

    outputs = {}
    step_logs = []

    current_step = None
    current_target = None

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False
        )

        page = browser.new_page()

        try:
            page.goto(
                "http://127.0.0.1:8000"
            )

            url_allowed, message = check_url(
                page.url
            )

            if not url_allowed:
                raise RuntimeError(message)

            for step_number, step in enumerate(
                capability.steps,
                start=1
            ):
                target = step.target.primary

                current_step = step_number
                current_target = target

                print(
                    "Running:",
                    step.action,
                    target
                )

                action_allowed, message = check_action(
                    step.action
                )

                if not action_allowed:
                    raise RuntimeError(message)

                step_log = {
                    "step": step_number,
                    "action": step.action,
                    "target": target,
                    "target_strategy": step.target.strategy,
                    "status": "started"
                }

                try:
                    if step.action == "fill":
                        value = step.value

                        if value == "{{member_id}}":
                            value = inputs["member_id"]

                        run_with_retry(
                            lambda: page.fill(
                                target,
                                value,
                                timeout=3000
                            )
                        )

                    elif step.action == "click":
                        run_with_retry(
                            lambda: page.click(
                                target,
                                timeout=3000
                            )
                        )

                        page.wait_for_load_state(
                            "networkidle"
                        )

                        url_allowed, message = check_url(
                            page.url
                        )

                        if not url_allowed:
                            raise RuntimeError(message)

                        if (
                            page.locator(
                                "#member-not-found"
                            ).count()
                            > 0
                        ):
                            observed = page.inner_text(
                                "#member-not-found"
                            )

                            step_log["status"] = (
                                "business_outcome"
                            )

                            step_logs.append(
                                step_log
                            )

                            result = {
                                "run_type": "replay",
                                "capability": (
                                    capability.name
                                ),
                                "version": (
                                    capability.version
                                ),
                                "input": redact_inputs(
                                    inputs
                                ),
                                "status": (
                                    "business_outcome"
                                ),
                                "success": False,
                                "step": step_number,
                                "expected": (
                                    capability
                                    .success_condition
                                    .target
                                    .primary
                                ),
                                "observed": (
                                    observed.strip()
                                ),
                                "message": (
                                    "Member was not found"
                                ),
                                "steps": step_logs
                            }

                            save_evidence(result)

                            return result

                    elif step.action == "extract":
                        run_with_retry(
                            lambda: page.wait_for_selector(
                                target,
                                timeout=3000
                            )
                        )

                        value = page.inner_text(
                            target
                        )

                        outputs[
                            step.output
                        ] = value.strip()

                    step_log["status"] = "success"

                    step_logs.append(
                        step_log
                    )

                except Exception as error:
                    step_log["status"] = "failed"
                    step_log["error"] = str(error)

                    step_logs.append(
                        step_log
                    )

                    raise

            success_target = (
                capability
                .success_condition
                .target
                .primary
            )

            run_with_retry(
                lambda: page.wait_for_selector(
                    success_target,
                    timeout=3000
                )
            )

            result = {
                "run_type": "replay",
                "capability": capability.name,
                "version": capability.version,
                "input": redact_inputs(inputs),
                "status": "success",
                "success": True,
                "success_condition": {
                    "target": success_target,
                    "condition": (
                        capability
                        .success_condition
                        .condition
                    )
                },
                "steps": step_logs,
                "outputs": outputs
            }

            save_evidence(result)

            return result

        except PlaywrightTimeoutError as error:
            screenshot = save_failure_screenshot(
                page
            )

            dom = save_failure_dom(
                page,
                sensitive_values=[
                    member_id
                ]
            )

            result = {
                "run_type": "replay",
                "capability": capability.name,
                "version": capability.version,
                "input": redact_inputs(inputs),
                "status": "hard_failure",
                "success": False,
                "step": current_step,
                "expected": current_target,
                "observed": (
                    "Expected target was not found "
                    "before timeout"
                ),
                "message": (
                    "Expected page element was not found"
                ),
                "error": str(error),
                "screenshot": screenshot,
                "dom": dom,
                "steps": step_logs
            }

            save_evidence(result)

            return result

        except Exception as error:
            screenshot = save_failure_screenshot(
                page
            )

            dom = save_failure_dom(
                page,
                sensitive_values=[
                    member_id
                ]
            )

            result = {
                "run_type": "replay",
                "capability": capability.name,
                "version": capability.version,
                "input": redact_inputs(inputs),
                "status": "hard_failure",
                "success": False,
                "step": current_step,
                "expected": current_target,
                "observed": str(error),
                "message": (
                    "Replay failed unexpectedly"
                ),
                "error": str(error),
                "screenshot": screenshot,
                "dom": dom,
                "steps": step_logs
            }

            save_evidence(result)

            return result

        finally:
            browser.close()


if __name__ == "__main__":
    result = replay_capability(
        "67890"
    )

    print()
    print("Replay result:")

    print(
        json.dumps(
            result,
            indent=2
        )
    )