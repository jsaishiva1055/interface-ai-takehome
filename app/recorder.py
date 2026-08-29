import json

from app.models import Capability, InputField, OutputField, ActionStep


def save_capability(actions, file_path):
    steps = []

    for action in actions:
        if action.action == "fill":
            steps.append(
                ActionStep(
                    action="fill",
                    target=action.target,
                    value="{{member_id}}"
                )
            )

        elif action.action == "click":
            steps.append(
                ActionStep(
                    action="click",
                    target=action.target
                )
            )

        elif action.action == "extract":
            steps.append(
                ActionStep(
                    action="extract",
                    target=action.target,
                    output="savings_balance"
                )
            )

    capability = Capability(
        name="get_savings_balance",
        version="1.0",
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
        success_target="#savings-balance"
    )

    with open(file_path, "w") as file:
        json.dump(
            capability.model_dump(),
            file,
            indent=2
        )

    print("Capability saved:", file_path)