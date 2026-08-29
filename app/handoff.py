import json
from datetime import datetime


def save_handoff_evidence(data):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = f"evidence/handoff_{timestamp}.json"

    with open(file_path, "w") as file:
        json.dump(data, file, indent=2)

    print("Handoff evidence saved:", file_path)


def request_handoff(goal, current_step, reason):
    print()
    print("HUMAN HANDOFF REQUESTED")
    print("Goal:", goal)
    print("Current step:", current_step)
    print("Reason:", reason)

    handoff_data = {
        "type": "human_handoff",
        "goal": goal,
        "current_step": current_step,
        "reason": reason,
        "status": "waiting_for_human"
    }

    print()
    print("Human now has control of the same browser session.")
    print("Complete the required action in the browser.")
    print("Then return here and press Enter.")

    input()

    handoff_data["status"] = "completed"
    handoff_data["result"] = "Human completed intervention"

    save_handoff_evidence(handoff_data)

    return handoff_data