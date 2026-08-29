import os

from dotenv import load_dotenv
from google import genai
from playwright.sync_api import sync_playwright

from app.handoff import request_handoff
from app.models import AgentAction
from app.recorder import save_capability
from app.safety import check_url, check_action


load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


def get_page_observation(page):
    return page.locator("body").evaluate("""
        body => {
            const elements = body.querySelectorAll(
                "input, button, a, h1, h2, h3, p, div, span"
            );

            return Array.from(elements)
                .map(element => {
                    const tag = element.tagName.toLowerCase();
                    const id = element.id ? `#${element.id}` : "";
                    const type = element.type || "";
                    const name = element.name || "";
                    const text = (element.innerText || element.value || "")
                        .trim()
                        .replace(/\\s+/g, " ");

                    if (!id && !text && !name) {
                        return null;
                    }

                    return `${tag} id="${id}" type="${type}" name="${name}" text="${text}"`;
                })
                .filter(Boolean)
                .join("\\n");
        }
    """)


def ask_gemini(goal, observation):
    prompt = f"""
You are controlling a browser.

Your goal is:
{goal}

This is the current live page:

{observation}

Choose exactly ONE next action.

Available actions:

fill
- Type into an input.
- target must be a CSS selector visible in the page.
- value must contain what should be typed.

click
- Click a button or link.
- target must be a CSS selector visible in the page.

extract
- Read the final information needed for the goal.
- target must be a CSS selector visible in the page.
- output should describe what is being extracted.

done
- Use only when the goal has been completed.

Do not invent selectors.
Only use IDs that appear in the live page observation.

Return one structured action.
"""

    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": AgentAction,
        },
    )

    return AgentAction.model_validate_json(response.text)


def run_discovery():
    goal = "Find the savings balance for member 77777"

    discovered_actions = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        page.goto("http://127.0.0.1:8000")

        # Check starting URL
        url_allowed, message = check_url(page.url)

        if not url_allowed:
            browser.close()
            raise RuntimeError(message)

        for step_number in range(10):
            observation = get_page_observation(page)

            print()
            print("PAGE OBSERVATION")
            print(observation)

            action = ask_gemini(goal, observation)

            print()
            print("STEP:", step_number + 1)
            print("ACTION:", action.action)
            print("TARGET:", action.target)
            print("VALUE:", action.value)
            print("REASON:", action.reason)

            # Safety check before executing the action
            if action.action != "done":
                action_allowed, message = check_action(action.action)

                if not action_allowed:
                    print()
                    print("SAFETY BLOCK:", message)
                    browser.close()
                    return

            # If Gemini points to something that does not exist,
            # ask a human to intervene in the same browser.
            if (
                action.action != "done"
                and action.target
                and page.locator(action.target).count() == 0
            ):
                handoff_result = request_handoff(
                    goal=goal,
                    current_step=step_number + 1,
                    reason=f"Target not found: {action.target}"
                )

                print()
                print(
                    "Human handoff:",
                    handoff_result["status"]
                )

                continue

            discovered_actions.append(action)

            if action.action == "fill":
                page.fill(
                    action.target,
                    action.value
                )

            elif action.action == "click":
                page.click(action.target)
                page.wait_for_load_state("networkidle")

                # Check URL after navigation
                url_allowed, message = check_url(page.url)

                if not url_allowed:
                    print()
                    print("SAFETY BLOCK:", message)
                    browser.close()
                    return

                # Detect LegacyBank manual-review state
                if page.locator("#manual-review").count() > 0:
                    handoff_result = request_handoff(
                        goal=goal,
                        current_step=step_number + 1,
                        reason="LegacyBank requires human verification",
                        human_action="click",
                        human_target="#human-approve"
                    )

                    print()
                    print(
                        "Human handoff:",
                        handoff_result["status"]
                    )

                    # Human changes the SAME browser.
                    # Continue the loop so Gemini sees the new page.
                    continue

            elif action.action == "extract":
                value = page.inner_text(action.target)

                print()
                print("EXTRACTED VALUE:", value)
                print("Discovery complete")
                break

            elif action.action == "done":
                print()
                print("Discovery complete")
                break

        browser.close()

    save_capability(
        discovered_actions,
        "artifacts/discovered_get_savings_balance.json"
    )


if __name__ == "__main__":
    run_discovery()