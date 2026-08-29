import json
import os
import re
from datetime import datetime

from dotenv import load_dotenv
from google import genai
from playwright.sync_api import sync_playwright

from app.models import AgentAction
from app.recorder import save_capability
from app.safety import check_url, check_action
from app.handoff import request_handoff


load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is missing. Add it to your .env file."
    )

client = genai.Client(api_key=GEMINI_API_KEY)


def redact_text(text):
    """
    Redact values that may contain sensitive numeric identifiers
    before saving them to evidence.
    """
    if text is None:
        return None

    text = str(text)

    # Redact numeric identifiers with 5 or more digits.
    text = re.sub(
        r"\b\d{5,}\b",
        "[REDACTED]",
        text
    )

    return text


def save_discovery_evidence(
    goal,
    logs,
    status,
    error=None,
    artifact=None
):
    """
    Save a structured discovery log.

    Sensitive runtime values are redacted before persistence.
    """

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = f"evidence/discovery_{timestamp}.json"

    evidence = {
        "run_type": "discovery",
        "model": "gemini-3.6-flash",
        "goal": redact_text(goal),
        "status": status,
        "steps": logs
    }

    if artifact:
        evidence["artifact"] = artifact

    if error:
        evidence["error"] = redact_text(error)

    with open(file_path, "w") as file:
        json.dump(evidence, file, indent=2)

    print("Discovery evidence saved:", file_path)

    return file_path


def observe_page(page):
    """
    Create a small textual observation of the current browser page
    for Gemini.

    This prototype uses DOM-visible text and element information.
    """

    observation = page.evaluate(
        """
        () => {
            const elements = Array.from(
                document.querySelectorAll(
                    'input, button, a, select, textarea, [id]'
                )
            );

            const controls = elements.map((element) => {
                return {
                    tag: element.tagName.toLowerCase(),
                    id: element.id || null,
                    type: element.type || null,
                    text:
                        element.innerText ||
                        element.value ||
                        element.placeholder ||
                        null
                };
            });

            return {
                url: window.location.href,
                title: document.title,
                text: document.body.innerText,
                controls: controls
            };
        }
        """
    )

    return observation


def ask_gemini(goal, observation):
    """
    Ask Gemini to choose exactly one next action.
    """

    prompt = f"""
You are controlling a browser to complete a task.

Goal:
{goal}

Current browser observation:
{json.dumps(observation, indent=2)}

Choose exactly ONE next action.

Allowed actions:

fill
- Use this when text must be entered into an input.
- target must be a CSS selector.
- value must contain the value to type.

click
- Use this to click a button or link.
- target must be a CSS selector.

extract
- Use this when the requested information is visible.
- target must be a CSS selector.
- output should describe the extracted value.

done
- Use this only when the goal has already been completed.

Prefer stable element IDs when available.

Do not invent selectors that are not present in the observation.

Explain briefly in "reason" why this is the correct next action.
"""

    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": AgentAction
        }
    )

    return AgentAction.model_validate_json(response.text)


def make_log_entry(step_number, action):
    """
    Convert Gemini's selected action into a safe structured log entry.
    """

    log_entry = {
        "step": step_number,
        "action": action.action,
        "target": action.target,
        "reason": redact_text(action.reason)
    }

    # Never persist the raw value entered into a form.
    if action.action == "fill":
        log_entry["value"] = "[REDACTED]"

    if action.output:
        log_entry["output"] = action.output

    return log_entry


def run_discovery():
    """
    Run the real Gemini-driven observe -> decide -> act discovery flow.
    """

    goal = "Find the savings balance for member 77777"
    start_url = "http://127.0.0.1:8000"

    max_steps = 10

    discovered_actions = []
    discovery_logs = []

    artifact_path = "artifacts/discovered_get_savings_balance.json"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        try:
            print()
            print("Starting discovery")
            print("Goal:", redact_text(goal))
            print()

            page.goto(start_url)

            # Safety check before doing anything.
            url_allowed, message = check_url(page.url)

            if not url_allowed:
                raise RuntimeError(message)

            for step_number in range(1, max_steps + 1):

                print(f"--- Step {step_number} ---")

                # Observe current browser state.
                observation = observe_page(page)

                # Ask Gemini what to do next.
                action = ask_gemini(
                    goal=goal,
                    observation=observation
                )

                print("Gemini action:", action.action)
                print("Target:", action.target)
                print("Reason:", action.reason)

                log_entry = make_log_entry(
                    step_number,
                    action
                )

                discovery_logs.append(log_entry)

                # Gemini says the task is finished.
                if action.action == "done":
                    print("Gemini marked the goal complete.")
                    break

                # Safety policy check.
                action_allowed, message = check_action(
                    action.action
                )

                if not action_allowed:
                    log_entry["status"] = "blocked_by_policy"

                    raise RuntimeError(message)

                # Make sure Gemini supplied a selector.
                if not action.target:
                    log_entry["status"] = "handoff_required"

                    request_handoff(
                        goal=redact_text(goal),
                        current_step=step_number,
                        reason=(
                            "Agent could not determine a safe "
                            "browser target."
                        )
                    )

                    # We are still using the SAME Playwright page.
                    url_allowed, message = check_url(page.url)

                    if not url_allowed:
                        raise RuntimeError(message)

                    log_entry["status"] = "human_completed"

                    continue

                try:

                    if action.action == "fill":

                        if action.value is None:
                            raise RuntimeError(
                                "Gemini selected fill without a value."
                            )

                        page.fill(
                            action.target,
                            action.value,
                            timeout=3000
                        )

                        discovered_actions.append(action)

                        log_entry["status"] = "success"

                    elif action.action == "click":

                        page.click(
                            action.target,
                            timeout=3000
                        )

                        page.wait_for_load_state(
                            "networkidle"
                        )

                        discovered_actions.append(action)

                        # Check that navigation stayed inside
                        # our configured safety boundary.
                        url_allowed, message = check_url(page.url)

                        if not url_allowed:
                            raise RuntimeError(message)

                        log_entry["status"] = "success"

                        # Special demo condition that requires
                        # a human operator.
                        if (
                            page.locator("#manual-review").count()
                            > 0
                        ):

                            print()
                            print(
                                "Manual review detected."
                            )

                            handoff_log = {
                                "step": step_number,
                                "event": "human_handoff",
                                "reason": (
                                    "Application requires "
                                    "manual human verification."
                                ),
                                "target": "#human-approve",
                                "status": "requested"
                            }

                            discovery_logs.append(
                                handoff_log
                            )

                            request_handoff(
                                goal=redact_text(goal),
                                current_step=step_number,
                                reason=(
                                    "LegacyBank requires "
                                    "human verification before "
                                    "continuing."
                                ),
                                human_action="click",
                                human_target="#human-approve"
                            )

                            # Human used the SAME live browser.
                            # Check the browser is still within
                            # the safety allowlist before giving
                            # control back to the agent.
                            url_allowed, message = check_url(
                                page.url
                            )

                            if not url_allowed:
                                raise RuntimeError(message)

                            handoff_log["status"] = "completed"

                            print()
                            print(
                                "Control returned to agent."
                            )
                            print()

                    elif action.action == "extract":

                        page.wait_for_selector(
                            action.target,
                            timeout=3000
                        )

                        extracted_value = page.inner_text(
                            action.target
                        ).strip()

                        print(
                            "Extracted value:",
                            extracted_value
                        )

                        # Do not persist the actual balance
                        # in discovery logs.
                        log_entry["observed"] = "[REDACTED]"
                        log_entry["status"] = "success"

                        discovered_actions.append(action)

                        # The requested information has been found,
                        # so discovery is complete.
                        print()
                        print("Goal completed.")

                        save_capability(
                            discovered_actions,
                            artifact_path
                        )

                        save_discovery_evidence(
                            goal=goal,
                            logs=discovery_logs,
                            status="success",
                            artifact=artifact_path
                        )

                        return {
                            "status": "success",
                            "output": extracted_value,
                            "artifact": artifact_path
                        }

                except Exception as action_error:

                    log_entry["status"] = "failed"
                    log_entry["error"] = redact_text(
                        str(action_error)
                    )

                    raise

            # If max steps are exhausted without extracting
            # the requested information.
            save_discovery_evidence(
                goal=goal,
                logs=discovery_logs,
                status="failed",
                error="Maximum discovery steps reached"
            )

            return {
                "status": "failed",
                "message": "Maximum discovery steps reached"
            }

        except Exception as error:

            print()
            print("Discovery failed:")
            print(error)

            # Save what happened even when Gemini/API/browser
            # fails. This is useful observability evidence.
            save_discovery_evidence(
                goal=goal,
                logs=discovery_logs,
                status="failed",
                error=str(error)
            )

            return {
                "status": "failed",
                "message": str(error)
            }

        finally:
            browser.close()


if __name__ == "__main__":
    result = run_discovery()

    print()
    print("Discovery result:")
    print(json.dumps(result, indent=2))