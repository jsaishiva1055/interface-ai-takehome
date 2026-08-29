from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse

app = FastAPI()

MEMBERS = {
    "12345": {
        "name": "John Smith",
        "checking": "$1,250.00",
        "savings": "$4,350.00",
    },
    "67890": {
        "name": "Priya Patel",
        "checking": "$2,100.00",
        "savings": "$8,725.50",
    },
}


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

            .result {{
                margin-top: 20px;
                padding: 15px;
                background: #eeeeee;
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
                Checking:
                <span id="checking-balance">
                    {member["checking"]}
                </span>
            </p>

            <p>
                Savings:
                <span id="savings-balance">
                    {member["savings"]}
                </span>
            </p>

        </div>

        <br>

        <a id="return-search" href="/">
            Return to Search
        </a>
        """
    )