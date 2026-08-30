import json
import sys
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


def redact_evidence(result):
    """
    Create a safe copy before writing replay evidence to disk.

    Runtime outputs are returned to the caller, but sensitive values
    are not persisted in evidence files.
    """

    safe_result = json.loads(
        json.dumps(result)
    )

    if "outputs" in safe_result:
        for key in safe_result["outputs"]:
            safe_result["outputs"][key] = "[REDACTED]"

    return safe_result


def save_evidence(result):
    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    file_path = (
        f"evidence/replay_{timestamp}.json"
    )

    safe_result = redact_evidence(
        result
    )

    with open(file_path, "w") as file:
        json.dump(
            safe_result,
            file,
            indent=2
        )

    print(
        "Evidence saved:",
        file_path
    )


def mask_sensitive_elements(page):
    """
    Mask synthetic member/account data before saving
    screenshots or DOM snapshots.
    """

    try:
        page.evaluate(
            """
            () => {
                const selectors = [
                    '#member-id',
                    '#member-id-result',
                    '#member-name',
                    '#checking-balance',
                    '#savings-balance',
                    '#savings-balance-primary',
                    '#savings-balance-secondary',
                    '#credit-card-balance',
                    '#credit-limit',
                    '#minimum-payment'
                ];

                for (const selector of selectors) {
                    const element =
                        document.querySelector(selector);

                    if (!element) {
                        continue;
                    }

                    if (
                        element.tagName.toLowerCase()
                        === 'input'
                    ) {
                        element.value = '[REDACTED]';
                    } else {
                        element.textContent =
                            '[REDACTED]';
                    }
                }
            }
            """
        )

    except Exception:
        pass


def save_failure_screenshot(page):
    mask_sensitive_elements(page)

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    file_path = (
        f"evidence/failure_{timestamp}.png"
    )

    page.screenshot(
        path=file_path,
        full_page=True
    )

    return file_path


def save_failure_dom(
    page,
    sensitive_values=None
):
    mask_sensitive_elements(page)

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    file_path = (
        f"evidence/failure_{timestamp}.html"
    )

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


def run_with_retry(
    action_function,
    retries=1
):
    """
    Retry Playwright timeout failures once.
    """

    for attempt in range(
        retries + 1
    ):
        try:
            return action_function()

        except PlaywrightTimeoutError:

            if attempt == retries:
                raise

            print(
                "Temporary browser failure. "
                "Retrying..."
            )


def handle_known_runtime_state(
    page,
    capability,
    inputs,
    step_number,
    step_log,
    step_logs
):
    """
    Detect known business and runtime states after search.

    Returns a result when replay should stop.

    Returns None when replay may continue.
    """

    # -----------------------------------------------------
    # MEMBER NOT FOUND
    #
    # Expected business outcome.
    # -----------------------------------------------------

    if (
        page.locator(
            "#member-not-found"
        ).count()
        > 0
    ):
        observed = page.inner_text(
            "#member-not-found"
        ).strip()

        step_log["status"] = (
            "business_outcome"
        )

        step_logs.append(
            step_log
        )

        result = {
            "run_type": "replay",
            "capability": capability.name,
            "version": capability.version,
            "input": redact_inputs(inputs),
            "status": "business_outcome",
            "success": False,
            "step": step_number,
            "expected": (
                capability
                .success_condition
                .target
                .primary
            ),
            "observed": observed,
            "message": (
                "Member was not found"
            ),
            "steps": step_logs
        }

        save_evidence(result)

        return result

    # -----------------------------------------------------
    # RESTRICTED ACCOUNT
    #
    # A human or higher-privilege workflow is required.
    # -----------------------------------------------------

    if (
        page.locator(
            "#account-restricted"
        ).count()
        > 0
    ):
        observed = page.inner_text(
            "#account-restricted"
        ).strip()

        step_log["status"] = (
            "escalation_required"
        )

        step_logs.append(
            step_log
        )

        result = {
            "run_type": "replay",
            "capability": capability.name,
            "version": capability.version,
            "input": redact_inputs(inputs),
            "status": "escalation_required",
            "success": False,
            "step": step_number,
            "expected": (
                capability
                .success_condition
                .target
                .primary
            ),
            "observed": observed,
            "message": (
                "Restricted account requires "
                "additional authorization"
            ),
            "steps": step_logs
        }

        save_evidence(result)

        return result

    # -----------------------------------------------------
    # SAVINGS FROZEN
    #
    # Savings balance cannot be accessed without
    # additional authorization.
    # -----------------------------------------------------

    if (
        page.locator(
            "#savings-frozen"
        ).count()
        > 0
    ):
        step_log["status"] = (
            "escalation_required"
        )

        step_logs.append(
            step_log
        )

        result = {
            "run_type": "replay",
            "capability": capability.name,
            "version": capability.version,
            "input": redact_inputs(inputs),
            "status": "escalation_required",
            "success": False,
            "step": step_number,
            "expected": (
                capability
                .success_condition
                .target
                .primary
            ),
            "observed": (
                "Savings account access is frozen"
            ),
            "message": (
                "Savings balance requires "
                "additional authorization"
            ),
            "steps": step_logs
        }

        save_evidence(result)

        return result

    # -----------------------------------------------------
    # NO SAVINGS ACCOUNT
    #
    # Expected business outcome.
    # -----------------------------------------------------

    if (
        page.locator(
            "#no-savings-account"
        ).count()
        > 0
    ):
        step_log["status"] = (
            "business_outcome"
        )

        step_logs.append(
            step_log
        )

        result = {
            "run_type": "replay",
            "capability": capability.name,
            "version": capability.version,
            "input": redact_inputs(inputs),
            "status": "business_outcome",
            "success": False,
            "step": step_number,
            "expected": (
                capability
                .success_condition
                .target
                .primary
            ),
            "observed": (
                "No savings account found"
            ),
            "message": (
                "Member does not have "
                "a savings account"
            ),
            "steps": step_logs
        }

        save_evidence(result)

        return result

    # -----------------------------------------------------
    # MULTIPLE SAVINGS ACCOUNTS
    #
    # Do not guess which savings account was intended.
    # -----------------------------------------------------

    if (
        page.locator(
            "#multiple-savings-accounts"
        ).count()
        > 0
    ):
        step_log["status"] = (
            "clarification_required"
        )

        step_logs.append(
            step_log
        )

        result = {
            "run_type": "replay",
            "capability": capability.name,
            "version": capability.version,
            "input": redact_inputs(inputs),
            "status": "clarification_required",
            "success": False,
            "step": step_number,
            "expected": (
                capability
                .success_condition
                .target
                .primary
            ),
            "observed": (
                "Multiple savings accounts found"
            ),
            "message": (
                "A specific savings account "
                "must be selected"
            ),
            "steps": step_logs
        }

        save_evidence(result)

        return result

    # No terminal runtime state.
    return None


def collect_business_warnings(
    page,
    step_log
):
    """
    Detect non-blocking business conditions.

    These conditions are important, but they should not stop
    a savings-balance lookup when the savings balance is still
    available.
    """

    warnings = []

    if (
        page.locator(
            "#credit-card-over-limit"
        ).count()
        > 0
    ):
        warnings.append(
            "credit_card_over_limit"
        )

    if (
        page.locator(
            "#credit-card-past-due"
        ).count()
        > 0
    ):
        warnings.append(
            "credit_card_payment_past_due"
        )

    if warnings:
        step_log[
            "business_warnings"
        ] = warnings

    return warnings


def handle_temporary_error(
    page,
    step_log
):
    """
    Detect the synthetic temporary service failure.

    Retry through the application once.
    """

    if (
        page.locator(
            "#temporary-error"
        ).count()
        == 0
    ):
        return False

    print()
    print(
        "Recoverable condition detected:"
    )
    print(
        "Account service temporarily "
        "unavailable"
    )
    print(
        "Retrying application request..."
    )

    step_log[
        "recoverable_condition"
    ] = (
        "temporary_service_error"
    )

    step_log[
        "recovery_action"
    ] = (
        "retry"
    )

    page.click(
        "#retry-search",
        timeout=3000
    )

    page.wait_for_load_state(
        "networkidle"
    )

    return True


def replay_capability(member_id):
    capability = load_capability(
        "artifacts/"
        "discovered_get_savings_balance.json"
    )

    inputs = {
        "member_id": member_id
    }

    outputs = {}
    step_logs = []
    business_warnings = []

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

            url_allowed, message = (
                check_url(page.url)
            )

            if not url_allowed:
                raise RuntimeError(
                    message
                )

            for step_number, step in enumerate(
                capability.steps,
                start=1
            ):

                target = (
                    step.target.primary
                )

                current_step = step_number
                current_target = target

                print(
                    "Running:",
                    step.action,
                    target
                )

                action_allowed, message = (
                    check_action(
                        step.action
                    )
                )

                if not action_allowed:
                    raise RuntimeError(
                        message
                    )

                step_log = {
                    "step": step_number,
                    "action": step.action,
                    "target": target,
                    "target_strategy": (
                        step.target.strategy
                    ),
                    "status": "started"
                }

                try:

                    # ----------------------------------
                    # FILL
                    # ----------------------------------

                    if step.action == "fill":

                        value = step.value

                        if (
                            value
                            == "{{member_id}}"
                        ):
                            value = inputs[
                                "member_id"
                            ]

                        run_with_retry(
                            lambda: page.fill(
                                target,
                                value,
                                timeout=3000
                            )
                        )

                    # ----------------------------------
                    # CLICK
                    # ----------------------------------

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

                        url_allowed, message = (
                            check_url(
                                page.url
                            )
                        )

                        if not url_allowed:
                            raise RuntimeError(
                                message
                            )

                        # --------------------------
                        # Recoverable condition
                        # --------------------------

                        recovered = (
                            handle_temporary_error(
                                page,
                                step_log
                            )
                        )

                        if recovered:

                            url_allowed, message = (
                                check_url(
                                    page.url
                                )
                            )

                            if not url_allowed:
                                raise RuntimeError(
                                    message
                                )

                            step_log[
                                "recovery_status"
                            ] = "success"

                        # --------------------------
                        # Known terminal outcomes
                        # --------------------------

                        runtime_result = (
                            handle_known_runtime_state(
                                page=page,
                                capability=capability,
                                inputs=inputs,
                                step_number=step_number,
                                step_log=step_log,
                                step_logs=step_logs
                            )
                        )

                        if runtime_result:
                            return runtime_result

                        # --------------------------
                        # Non-blocking warnings
                        # --------------------------

                        warnings = (
                            collect_business_warnings(
                                page,
                                step_log
                            )
                        )

                        for warning in warnings:
                            if (
                                warning
                                not in business_warnings
                            ):
                                business_warnings.append(
                                    warning
                                )

                    # ----------------------------------
                    # EXTRACT
                    # ----------------------------------

                    elif step.action == "extract":

                        run_with_retry(
                            lambda:
                            page.wait_for_selector(
                                target,
                                timeout=3000
                            )
                        )

                        value = (
                            page.inner_text(
                                target
                            )
                        )

                        outputs[
                            step.output
                        ] = value.strip()

                    step_log[
                        "status"
                    ] = "success"

                    step_logs.append(
                        step_log
                    )

                except Exception as error:

                    step_log[
                        "status"
                    ] = "failed"

                    step_log[
                        "error"
                    ] = str(error)

                    step_logs.append(
                        step_log
                    )

                    raise

            # --------------------------------------
            # SUCCESS CHECKPOINT
            # --------------------------------------

            success_target = (
                capability
                .success_condition
                .target
                .primary
            )

            run_with_retry(
                lambda:
                page.wait_for_selector(
                    success_target,
                    timeout=3000
                )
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
                "status": "success",
                "success": True,
                "success_condition": {
                    "target": (
                        success_target
                    ),
                    "condition": (
                        capability
                        .success_condition
                        .condition
                    )
                },
                "steps": step_logs,
                "outputs": outputs
            }

            if business_warnings:
                result[
                    "business_warnings"
                ] = business_warnings

            save_evidence(
                result
            )

            return result

        # ------------------------------------------
        # PLAYWRIGHT TIMEOUT / HARD FAILURE
        # ------------------------------------------

        except PlaywrightTimeoutError as error:

            screenshot = (
                save_failure_screenshot(
                    page
                )
            )

            dom = save_failure_dom(
                page,
                sensitive_values=[
                    member_id
                ]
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
                "status": "hard_failure",
                "success": False,
                "step": current_step,
                "expected": current_target,
                "observed": (
                    "Expected target was not "
                    "found before timeout"
                ),
                "message": (
                    "Expected page element "
                    "was not found"
                ),
                "error": str(error),
                "screenshot": screenshot,
                "dom": dom,
                "steps": step_logs
            }

            save_evidence(
                result
            )

            return result

        # ------------------------------------------
        # UNEXPECTED HARD FAILURE
        # ------------------------------------------

        except Exception as error:

            screenshot = (
                save_failure_screenshot(
                    page
                )
            )

            dom = save_failure_dom(
                page,
                sensitive_values=[
                    member_id
                ]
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

            save_evidence(
                result
            )

            return result

        finally:
            browser.close()


if __name__ == "__main__":

    # Examples:
    #
    # python -m app.replay 12345
    # python -m app.replay 66666
    # python -m app.replay 88888
    # python -m app.replay 99999
    # python -m app.replay 33333
    # python -m app.replay 44444
    # python -m app.replay 55555
    # python -m app.replay 55556
    # python -m app.replay 55557

    member_id = "67890"

    if len(sys.argv) > 1:
        member_id = sys.argv[1]

    print()
    print(
        "Replaying capability for member:",
        "[REDACTED]"
    )
    print()

    result = replay_capability(
        member_id
    )

    print()
    print("Replay result:")

    print(
        json.dumps(
            result,
            indent=2
        )
    )