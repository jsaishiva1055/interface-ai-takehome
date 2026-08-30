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


TEMPORARY_FAILURES = {}


def page(content: str) -> str:
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>LegacyBank Operations</title>

        <style>
            * {{
                box-sizing: border-box;
            }}

            body {{
                font-family:
                    -apple-system,
                    BlinkMacSystemFont,
                    "Segoe UI",
                    Arial,
                    sans-serif;

                background: #f4f6f8;
                margin: 0;
                color: #1f2937;
            }}

            .topbar {{
                background: #153b5b;
                color: white;
                padding: 18px 32px;
                border-bottom: 4px solid #2f7ca8;
            }}

            .topbar-inner {{
                max-width: 900px;
                margin: auto;
            }}

            .brand {{
                font-size: 21px;
                font-weight: 700;
                letter-spacing: 0.2px;
            }}

            .subtitle {{
                font-size: 13px;
                color: #d7e4ed;
                margin-top: 3px;
            }}

            .main {{
                max-width: 760px;
                margin: 45px auto;
                padding: 0 20px;
            }}

            .card {{
                background: white;
                border: 1px solid #d9e0e6;
                border-radius: 8px;
                overflow: hidden;

                box-shadow:
                    0 2px 8px rgba(0, 0, 0, 0.06);
            }}

            .card-header {{
                padding: 22px 26px;
                border-bottom: 1px solid #e5e9ed;
            }}

            .card-header h1 {{
                margin: 0;
                font-size: 21px;
                color: #17324d;
            }}

            .card-header p {{
                margin: 7px 0 0;
                font-size: 14px;
                color: #667788;
            }}

            .card-body {{
                padding: 26px;
            }}

            label {{
                display: block;
                font-size: 13px;
                font-weight: 600;
                margin-bottom: 7px;
                color: #334155;
            }}

            input[type="text"] {{
                width: 100%;
                height: 44px;
                padding: 10px 12px;

                border: 1px solid #b9c4ce;
                border-radius: 5px;

                font-size: 15px;
                outline: none;
            }}

            input[type="text"]:focus {{
                border-color: #2f7ca8;

                box-shadow:
                    0 0 0 2px rgba(47, 124, 168, 0.12);
            }}

            .primary-button {{
                margin-top: 18px;

                background: #176b91;
                color: white;

                border: none;
                border-radius: 5px;

                padding: 11px 20px;

                font-size: 14px;
                font-weight: 600;

                cursor: pointer;
            }}

            .primary-button:hover {{
                background: #125a7b;
            }}

            .secondary-button {{
                background: white;
                color: #176b91;

                border: 1px solid #176b91;
                border-radius: 5px;

                padding: 10px 18px;

                font-size: 14px;
                font-weight: 600;

                cursor: pointer;
            }}

            .secondary-button:hover {{
                background: #f2f8fb;
            }}

            .member-heading {{
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 20px;
            }}

            .member-heading h1 {{
                margin: 0;
            }}

            .status {{
                display: inline-block;

                padding: 5px 10px;

                border-radius: 20px;

                font-size: 11px;
                font-weight: 700;
                letter-spacing: 0.5px;
            }}

            .status-active {{
                background: #e8f5ed;
                color: #17633a;
            }}

            .status-review {{
                background: #fff3d6;
                color: #7a5200;
            }}

            .status-restricted {{
                background: #fde8e8;
                color: #9b1c1c;
            }}

            .member-info {{
                display: grid;

                grid-template-columns:
                    1fr 1fr;

                gap: 18px;

                margin-bottom: 28px;
            }}

            .info-label {{
                font-size: 12px;
                color: #718096;
                margin-bottom: 4px;
            }}

            .info-value {{
                font-size: 15px;
                font-weight: 600;
                color: #263746;
            }}

            .balances-title {{
                font-size: 13px;
                font-weight: 700;

                color: #536475;

                text-transform: uppercase;
                letter-spacing: 0.5px;

                margin-bottom: 10px;
            }}

            .balance-row {{
                display: flex;

                justify-content:
                    space-between;

                align-items: center;

                padding: 15px 0;

                border-bottom:
                    1px solid #edf0f2;
            }}

            .balance-row:last-child {{
                border-bottom: none;
            }}

            .balance-name {{
                font-size: 14px;
                color: #536475;
            }}

            .balance-value {{
                font-size: 16px;
                font-weight: 700;
                color: #1e3548;
            }}

            .negative {{
                color: #b42318;
            }}

            .negative-note {{
                display: block;

                text-align: right;

                margin-top: 3px;

                color: #b42318;

                font-size: 11px;
                font-weight: 600;
            }}

            .notice {{
                border-radius: 6px;

                padding: 18px;

                margin-bottom: 18px;
            }}

            .notice h2 {{
                margin: 0 0 8px;
                font-size: 17px;
            }}

            .notice p {{
                margin: 6px 0;

                font-size: 14px;

                line-height: 1.5;
            }}

            .notice-review {{
                background: #fff8e6;

                border:
                    1px solid #ecd89a;

                color: #624a10;
            }}

            .notice-error {{
                background: #fff1f1;

                border:
                    1px solid #efb4b4;

                color: #7c2020;
            }}

            .notice-temporary {{
                background: #eef6fb;

                border:
                    1px solid #bad8e8;

                color: #214f68;
            }}

            .back-link {{
                display: inline-flex;

                align-items: center;

                gap: 8px;

                margin-top: 24px;

                padding: 10px 16px;

                background: #f8fafc;

                color: #176b91;

                border:
                    1px solid #b8c7d2;

                border-radius: 6px;

                text-decoration: none;

                font-size: 14px;

                font-weight: 600;

                transition: 0.2s ease;
            }}

            .back-link:hover {{
                background: #eaf4f9;

                border-color: #176b91;
            }}

            .footer {{
                max-width: 760px;

                margin:
                    0 auto 30px;

                padding: 0 20px;

                text-align: center;

                color: #8996a3;

                font-size: 11px;
            }}

            @media (max-width: 600px) {{

                .main {{
                    margin-top: 25px;
                }}

                .member-info {{
                    grid-template-columns:
                        1fr;
                }}

                .topbar {{
                    padding: 16px 20px;
                }}
            }}
        </style>
    </head>

    <body>

        <div class="topbar">

            <div class="topbar-inner">

                <div class="brand">
                    LegacyBank Operations
                </div>

                <div class="subtitle">
                    Internal Member Account Console
                </div>

            </div>

        </div>

        <main class="main">
            {content}
        </main>

        <div class="footer">
            Internal system
            &bull;
            Authorized personnel only
        </div>

    </body>
    </html>
    """


@app.get(
    "/",
    response_class=HTMLResponse
)
def home():

    return page(
        """
        <div class="card">

            <div class="card-header">

                <h1>
                    Member Search
                </h1>

                <p>
                    Search for a member to review
                    account information.
                </p>

            </div>

            <div class="card-body">

                <form
                    method="post"
                    action="/search"
                >

                    <label for="member-id">
                        Member ID
                    </label>

                    <input
                        id="member-id"
                        name="member_id"
                        type="text"
                        placeholder="Enter Member ID"
                        autocomplete="off"
                    />

                    <button
                        id="search-button"
                        class="primary-button"
                        type="submit"
                    >
                        Search Member
                    </button>

                </form>

            </div>

        </div>
        """
    )


@app.post(
    "/search",
    response_class=HTMLResponse
)
def search_member(
    member_id: str = Form(...)
):

    member = MEMBERS.get(
        member_id
    )

    # --------------------------------------------------
    # Member not found
    #
    # This is an expected business outcome.
    # --------------------------------------------------

    if not member:

        return page(
            """
            <div class="card">

                <div class="card-header">

                    <h1>
                        Member Search Result
                    </h1>

                </div>

                <div class="card-body">

                    <div
                        class="
                            notice
                            notice-error
                        "
                    >

                        <h2 id="member-not-found">
                            Member not found
                        </h2>

                        <p>
                            No member record was found
                            for the supplied Member ID.
                        </p>

                    </div>

                    <a
                        id="return-search"
                        class="back-link"
                        href="/"
                    >
                        &larr; Return to Search
                    </a>

                </div>

            </div>
            """
        )

    # --------------------------------------------------
    # Human-in-the-loop scenario
    # --------------------------------------------------

    if member_id == "77777":

        return page(
            f"""
            <div class="card">

                <div class="card-header">

                    <div class="member-heading">

                        <h1>
                            Verification Required
                        </h1>

                        <span
                            class="
                                status
                                status-review
                            "
                        >
                            MANUAL REVIEW
                        </span>

                    </div>

                </div>

                <div class="card-body">

                    <div
                        class="
                            notice
                            notice-review
                        "
                    >

                        <h2 id="manual-review">
                            Human verification required
                        </h2>

                        <p>
                            This member requires manual
                            approval before account details
                            can be displayed.
                        </p>

                        <p>
                            Automation should pause and
                            transfer control to an authorized
                            operator.
                        </p>

                    </div>

                    <form
                        method="post"
                        action="/approve"
                    >

                        <input
                            type="hidden"
                            name="member_id"
                            value="{member_id}"
                        />

                        <button
                            id="human-approve"
                            class="primary-button"
                            type="submit"
                        >
                            Approve and Continue
                        </button>

                    </form>

                </div>

            </div>
            """
        )

    # --------------------------------------------------
    # Restricted account scenario
    # --------------------------------------------------

    if member_id == "66666":

        return page(
            """
            <div class="card">

                <div class="card-header">

                    <div class="member-heading">

                        <h1>
                            Account Access
                        </h1>

                        <span
                            id="account-status"
                            class="
                                status
                                status-restricted
                            "
                        >
                            RESTRICTED
                        </span>

                    </div>

                </div>

                <div class="card-body">

                    <div
                        class="
                            notice
                            notice-error
                        "
                    >

                        <h2 id="account-restricted">
                            Account Restricted
                        </h2>

                        <p>
                            Additional authorization is
                            required before account details
                            can be accessed.
                        </p>

                        <p>
                            Automated processing has been
                            stopped for this request.
                        </p>

                    </div>

                    <a
                        id="return-search"
                        class="back-link"
                        href="/"
                    >
                        &larr; Return to Search
                    </a>

                </div>

            </div>
            """
        )

    # --------------------------------------------------
    # Temporary service failure
    #
    # First request fails.
    # Retry succeeds.
    # --------------------------------------------------

    if member_id == "88888":

        attempt_count = (
            TEMPORARY_FAILURES.get(
                member_id,
                0
            )
        )

        if attempt_count == 0:

            TEMPORARY_FAILURES[
                member_id
            ] = 1

            return page(
                f"""
                <div class="card">

                    <div class="card-header">

                        <h1>
                            Account Service
                        </h1>

                    </div>

                    <div class="card-body">

                        <div
                            class="
                                notice
                                notice-temporary
                            "
                        >

                            <h2 id="temporary-error">
                                Temporary Service Issue
                            </h2>

                            <p>
                                Account information is
                                temporarily unavailable.
                            </p>

                            <p>
                                This is a recoverable
                                condition and the request
                                may be retried.
                            </p>

                        </div>

                        <form
                            method="post"
                            action="/search"
                        >

                            <input
                                type="hidden"
                                name="member_id"
                                value="{member_id}"
                            />

                            <button
                                id="retry-search"
                                class="secondary-button"
                                type="submit"
                            >
                                Retry Request
                            </button>

                        </form>

                    </div>

                </div>
                """
            )

        TEMPORARY_FAILURES[
            member_id
        ] = 0

    # --------------------------------------------------
    # Normal successful member result
    # --------------------------------------------------

    return member_details_page(
        member_id,
        member
    )


@app.post(
    "/approve",
    response_class=HTMLResponse
)
def approve_member(
    member_id: str = Form(...)
):

    member = MEMBERS.get(
        member_id
    )

    if not member:

        return page(
            """
            <div class="card">

                <div class="card-header">

                    <h1>
                        Member Search Result
                    </h1>

                </div>

                <div class="card-body">

                    <div
                        class="
                            notice
                            notice-error
                        "
                    >

                        <h2 id="member-not-found">
                            Member not found
                        </h2>

                    </div>

                    <a
                        id="return-search"
                        class="back-link"
                        href="/"
                    >
                        &larr; Return to Search
                    </a>

                </div>

            </div>
            """
        )

    return member_details_page(
        member_id,
        member
    )


def member_details_page(
    member_id,
    member
):

    checking_class = ""

    negative_note = ""

    if member[
        "checking"
    ].startswith("-"):

        checking_class = (
            "negative"
        )

        negative_note = """
            <span class="negative-note">
                Overdrawn
            </span>
        """

    status_class = (
        "status-active"
    )

    if (
        member["status"]
        == "MANUAL REVIEW"
    ):
        status_class = (
            "status-review"
        )

    if (
        member["status"]
        == "RESTRICTED"
    ):
        status_class = (
            "status-restricted"
        )

    return page(
        f"""
        <div class="card">

            <div class="card-header">

                <div class="member-heading">

                    <h1>
                        Member Details
                    </h1>

                    <span
                        id="account-status"
                        class="
                            status
                            {status_class}
                        "
                    >
                        {member["status"]}
                    </span>

                </div>

            </div>

            <div class="card-body">

                <div class="member-info">

                    <div>

                        <div class="info-label">
                            Member ID
                        </div>

                        <div
                            id="member-id-result"
                            class="info-value"
                        >
                            {member_id}
                        </div>

                    </div>

                    <div>

                        <div class="info-label">
                            Member Name
                        </div>

                        <div
                            id="member-name"
                            class="info-value"
                        >
                            {member["name"]}
                        </div>

                    </div>

                </div>

                <div class="balances-title">
                    Account Balances
                </div>

                <div class="balance-row">

                    <span class="balance-name">
                        Checking
                    </span>

                    <div>

                        <span
                            id="checking-balance"
                            class="
                                balance-value
                                {checking_class}
                            "
                        >
                            {member["checking"]}
                        </span>

                        {negative_note}

                    </div>

                </div>

                <div class="balance-row">

                    <span class="balance-name">
                        Savings
                    </span>

                    <span
                        id="savings-balance"
                        class="balance-value"
                    >
                        {member["savings"]}
                    </span>

                </div>

                <div class="balance-row">

                    <span class="balance-name">
                        Credit Card Balance
                    </span>

                    <span
                        id="credit-card-balance"
                        class="balance-value"
                    >
                        {member["credit_card"]}
                    </span>

                </div>

                <a
                    id="return-search"
                    class="back-link"
                    href="/"
                >
                    &larr; Return to Search
                </a>

            </div>

        </div>
        """
    )