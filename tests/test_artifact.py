import json

from app.models import Capability


def run_test():
    with open("artifacts/get_savings_balance.json", "r") as file:
        data = json.load(file)

    capability = Capability(**data)

    print("Capability:", capability.name)
    print("Version:", capability.version)
    print("Steps:", len(capability.steps))

    for step in capability.steps:
        print(step.action, step.target)


if __name__ == "__main__":
    run_test()