from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse


app = FastAPI()


MEMBERS = {
    "12345": {
        "name": "John Smith",
        "checking": "$1,250.00",
        "savings": "$4,350.00",
        "credit_card": "$0.00",
        "status": "ACTIVE",
    },

    "67890": {
        "name": "Priya Patel",
        "checking": "$2,100.00",
        "savings": "$8,725.50",
        "credit_card": "$1,240.00",
        "status": "ACTIVE",
    },

    "77777": {
        "name": "Manual Review User",
        "checking": "$500.00",
        "savings": "$9,999.00",
        "credit_card": "$0.00",
        "status": "MANUAL REVIEW",
    },

    "11111": {
        "name": "Negative Balance User",
        "checking": "-$325.75",
        "savings": "$2,400.00",
        "credit_card": "$850.00",
        "status": "ACTIVE",
    },

    "22222": {
        "name": "Credit Card User",
        "checking": "$3,450.00",
        "savings": "$5,200.00",
        "credit_card": "$3,750.00",
        "status": "ACTIVE",
    },

    "66666": {
        "name": "Restricted Account User",
        "checking": "$850.00",
        "savings": "$6,100.00",
        "credit_card": "$0.00",
        "status": "RESTRICTED",
    },

    "88888": {
        "name": "Temporary Error User",
        "checking": "$4,100.00",
        "savings": "$7,800.00",
        "credit_card": "$500.00",
        "status": "ACTIVE",
    },
}


# Used only for the synthetic temporary-error scenario.
# The first search for 88888 fails.
# The second search succeeds.
TEMPORARY_FAILURES = {}


def page(content: str) -> str:
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>LegacyBank Admin</title>

        <style>
            body {{
                font-family: Arial, sans-serif;
                background: #f3f3f3;
                margin: 0;
                padding: 40px;
            }}

            .container {{
                width: 500px;
                margin: auto;
                background: white;
                padding: 30px;
                border: 1px solid #aaa;
            }}

            h1 {{
                margin-top: 0;
            }}

            input {{
                width: 95%;
                padding: 10px;
                margin-top: 8px;
                margin-bottom: 15px;
            }}

            button {{
                padding: 10px 20px;
                cursor: pointer;
            }}

            .error {{
                color: #b00020;
                font-weight: bold;
            }}

            .warning {{
                font-weight: bold;
            }}

            .negative {{
                font-weight: bold;
            }}

            .result {{
                margin-top: 20px;
                padding: 15px;
                background: #eeeeee;
            }}

            .review {{
                margin-top: 20px;
                padding: 15px;
                background: #eeeeee;
                border: 1px solid #aaa;
            }}

            .restricted {{
                margin-top: 20px;
                padding: 15px;
                border: 2px solid #b00020;
            }}
        </style>
    </head>

    <body>
        <div class="container">
            {content}
        </div>
    </body>
    </html>
    """


@app.get("/", response_class=HTMLResponse)
def home():
    return page(
        """
        <h1>LegacyBank Admin</h1>

        <h2>Member Search</h2>

        <form method="post" action="/search">

            <label for="member-id">
                Member ID
            </label>

            <input
                id="member-id"
                name="member_id"
                type="text"
                placeholder="Enter Member ID"
            />

            <button
                id="search-button"
                type="submit"
            >
                Search Member
            </button>

        </form>
        """
    )


@app.post("/search", response_class=HTMLResponse)
def search_member(member_id: str = Form(...)):

    member = MEMBERS.get(member_id)

    # ---------------------------------------------------------
    # Scenario 1:
    # Member does not exist.
    #
    # This is a BUSINESS OUTCOME rather than a system failure.
    # ---------------------------------------------------------

    if not member:
        return page(
            f"""
            <h1>LegacyBank Admin</h1>

            <p class="error" id="member-not-found">
                Member not found
            </p>

            <p>
                Member ID: {member_id}
            </p>

            <a id="return-search" href="/">
                Return to Search
            </a>
            """
        )

    # ---------------------------------------------------------
    # Scenario 2:
    # Human verification is required.
    #
    # Automation must pause and allow a human to operate
    # the same live browser session.
    # ---------------------------------------------------------

    if member_id == "77777":
        return page(
            f"""
            <h1>LegacyBank Admin</h1>

            <div class="review">

                <h2 id="manual-review">
                    Human verification required
                </h2>

                <p>
                    This member requires manual approval
                    before account details can be shown.
                </p>

                <form method="post" action="/approve">

                    <input
                        type="hidden"
                        name="member_id"
                        value="{member_id}"
                    />

                    <button
                        id="human-approve"
                        type="submit"
                    >
                        Approve and Continue
                    </button>

                </form>

            </div>
            """
        )

    # ---------------------------------------------------------
    # Scenario 3:
    # Restricted account.
    #
    # The automation should not blindly continue into
    # sensitive account information.
    # ---------------------------------------------------------

    if member_id == "66666":
        return page(
            f"""
            <h1>LegacyBank Admin</h1>

            <div class="restricted">

                <h2 class="error" id="account-restricted">
                    Account Restricted
                </h2>

                <p>
                    This member account requires additional
                    authorization before account details
                    can be accessed.
                </p>

                <p>
                    Status:
                    <strong id="account-status">
                        RESTRICTED
                    </strong>
                </p>

            </div>

            <br>

            <a id="return-search" href="/">
                Return to Search
            </a>
            """
        )

    # ---------------------------------------------------------
    # Scenario 4:
    # Temporary backend/service problem.
    #
    # First request fails.
    # A retry succeeds.
    # ---------------------------------------------------------

    if member_id == "88888":

        attempt_count = TEMPORARY_FAILURES.get(
            member_id,
            0
        )

        if attempt_count == 0:

            TEMPORARY_FAILURES[member_id] = 1

            return page(
                f"""
                <h1>LegacyBank Admin</h1>

                <p class="error" id="temporary-error">
                    Account service temporarily unavailable
                </p>

                <p>
                    Please retry the request.
                </p>

                <form method="post" action="/search">

                    <input
                        type="hidden"
                        name="member_id"
                        value="{member_id}"
                    />

                    <button
                        id="retry-search"
                        type="submit"
                    >
                        Retry
                    </button>

                </form>
                """
            )

        # Reset after successful retry so the scenario
        # can be demonstrated again later.
        TEMPORARY_FAILURES[member_id] = 0

    # ---------------------------------------------------------
    # Normal member result.
    #
    # This also handles:
    # 12345 normal account
    # 67890 alternate account
    # 11111 negative checking balance
    # 22222 credit-card balance
    # 88888 after successful retry
    # ---------------------------------------------------------

    return member_details_page(
        member_id,
        member
    )


@app.post("/approve", response_class=HTMLResponse)
def approve_member(member_id: str = Form(...)):

    member = MEMBERS.get(member_id)

    if not member:
        return page(
            """
            <h1>LegacyBank Admin</h1>

            <p class="error" id="member-not-found">
                Member not found
            </p>

            <a id="return-search" href="/">
                Return to Search
            </a>
            """
        )

    return member_details_page(
        member_id,
        member
    )


def member_details_page(member_id, member):

    checking_class = ""

    if member["checking"].startswith("-"):
        checking_class = "negative"

    return page(
        f"""
        <h1>Member Details</h1>

        <div class="result">

            <p>
                Member ID:
                <span id="member-id-result">
                    {member_id}
                </span>
            </p>

            <p>
                Name:
                <span id="member-name">
                    {member["name"]}
                </span>
            </p>

            <p>
                Status:
                <span id="account-status">
                    {member["status"]}
                </span>
            </p>

            <p>
                Checking:
                <span
                    id="checking-balance"
                    class="{checking_class}"
                >
                    {member["checking"]}
                </span>
            </p>

            <p>
                Savings:
                <span id="savings-balance">
                    {member["savings"]}
                </span>
            </p>

            <p>
                Credit Card Balance:
                <span id="credit-card-balance">
                    {member["credit_card"]}
                </span>
            </p>

        </div>

        <br>

        <a id="return-search" href="/">
            Return to Search
        </a>
        """
    )