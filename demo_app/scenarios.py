NORMAL = "normal"
MANUAL_REVIEW = "manual_review"
RESTRICTED = "restricted"
TEMPORARY_ERROR = "temporary_error"

SAVINGS_FROZEN = "savings_frozen"
NO_SAVINGS = "no_savings"
MULTIPLE_SAVINGS = "multiple_savings"

CREDIT_OVER_LIMIT = "credit_over_limit"
CREDIT_PAST_DUE = "credit_past_due"


def get_scenario(member):
    return member.get("scenario", NORMAL)