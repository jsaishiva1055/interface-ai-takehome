import json

from app.models import (
    Capability,
    InputField,
    OutputField,
    ActionStep,
    TargetSpec,
    SuccessCondition,
)


def make_target(selector):
    return TargetSpec(
        primary=selector,
        strategy="css_id",
        fallback=None
    )


def save_capability(actions, file_path):
    steps = []

    for action in actions:
        if action.action == "fill":
            steps.append(
                ActionStep(
                    action="fill",
                    target=make_target(action.target),
                    value="{{member_id}}"
                )
            )

        elif action.action == "click":
            steps.append(
                ActionStep(
                    action="click",
                    target=make_target(action.target)
                )
            )

        elif action.action == "extract":
            steps.append(
                ActionStep(
                    action="extract",
                    target=make_target(action.target),
                    output="savings_balance"
                )
            )

    capability = Capability(
        name="get_savings_balance",
        version="1.1",
        inputs=[
            InputField(
                name="member_id",
                type="string",
                required=True
            )
        ],
        outputs=[
            OutputField(
                name="savings_balance",
                type="string"
            )
        ],
        steps=steps,
        success_condition=SuccessCondition(
            target=make_target("#savings-balance"),
            condition="visible"
        )
    )

    with open(file_path, "w") as file:
        json.dump(
            capability.model_dump(),
            file,
            indent=2
        )

    print("Capability saved:", file_path)