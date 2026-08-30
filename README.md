Yes — copy everything below and replace the **entire contents of your `README.md`** with it. This is a complete README based on your current one, but simplified and updated for the new scenarios. 

````markdown
# Interface.ai Take-Home

This project is a small prototype of an AI-powered browser automation system.

For the demo, I created a fake internal banking application called **LegacyBank Operations**. It represents a legacy application that does not have an API.

The main task is simple:

> Find the savings balance for a member using their member ID.

The system first uses Gemini to understand and complete the task in the browser. After the task succeeds, the steps are saved as a reusable capability. The same capability can then be replayed for other members without using Gemini again.

All member names, account information, and balances used in this project are synthetic test data.

---

## How It Works

There are two main parts: **Discovery** and **Replay**.

### Discovery

During discovery, Gemini observes the current page and decides what action should happen next.

Playwright performs the action in the real browser.

The basic flow is:

```text
Goal
  ↓
Observe Page
  ↓
Gemini Decides Next Action
  ↓
Safety Check
  ↓
Playwright Performs Action
  ↓
Observe Again
  ↓
Task Completed
  ↓
Save Capability
```

The successful workflow is saved as a structured JSON capability.

This means I do not need to save or replay the raw Gemini conversation.

---

### Replay

Replay uses the saved capability directly.

```text
Member ID
  ↓
Saved Capability
  ↓
Safety Checks
  ↓
Playwright
  ↓
Verify Result
  ↓
Structured Result
```

Gemini is **not used during replay**.

This makes replay predictable and easier to debug.

---

## Human Handoff

Member `77777` demonstrates the human handoff flow.

When the agent searches for this member, LegacyBank asks for manual verification.

The agent pauses and keeps the same browser session open.

The human can then:

1. Click **Approve and Continue** in the browser.
2. Return to the terminal.
3. Press Enter.

The agent gets control again, observes the updated page, and continues the task.

A handoff record is also saved in the `evidence/` directory.

---

## Capability Artifact

After a successful discovery run, the workflow is saved here:

```text
artifacts/discovered_get_savings_balance.json
```

The current capability version is `1.1`.

The capability contains:

- Input fields
- Output fields
- Ordered browser actions
- UI targets/selectors
- Success condition
- Version number

For example, the member ID is stored as:

```text
{{member_id}}
```

It is not hardcoded to the member used during discovery.

Because of this, the same capability can be replayed using different member IDs.

A simplified capability looks like this:

```json
{
  "name": "get_savings_balance",
  "version": "1.1",
  "inputs": [
    {
      "name": "member_id",
      "type": "string",
      "required": true
    }
  ],
  "outputs": [
    {
      "name": "savings_balance",
      "type": "string"
    }
  ],
  "steps": [
    {
      "action": "fill",
      "target": {
        "primary": "#member-id",
        "strategy": "css_id"
      },
      "value": "{{member_id}}"
    },
    {
      "action": "click",
      "target": {
        "primary": "#search-button",
        "strategy": "css_id"
      }
    },
    {
      "action": "extract",
      "target": {
        "primary": "#savings-balance",
        "strategy": "css_id"
      },
      "output": "savings_balance"
    }
  ],
  "success_condition": {
    "target": {
      "primary": "#savings-balance",
      "strategy": "css_id"
    },
    "condition": "visible"
  }
}
```

---

## Deterministic Replay

Replay loads the saved capability and performs the recorded actions using Playwright.

For example:

```bash
python -m app.replay 12345
```

A successful result looks like:

```json
{
  "status": "success",
  "success": true,
  "outputs": {
    "savings_balance": "$4,350.00"
  }
}
```

Before returning success, replay checks that the expected result is actually available on the page.

The runtime result can contain the real balance, but sensitive output values are redacted before evidence is saved to disk.

---

## Replay Scenarios

I added different synthetic members to test how replay behaves in different situations.

| Member ID | Scenario | Replay Result |
|---|---|---|
| `12345` | Normal account | Success |
| `11111` | Negative checking balance | Success |
| `22222` | Credit card balance present | Success |
| `77777` | Manual verification | Human handoff |
| `88888` | Temporary service error | Retry and continue |
| `66666` | Restricted account | `escalation_required` |
| `99999` | Member not found | `business_outcome` |
| `33333` | Savings account frozen | `escalation_required` |
| `44444` | No savings account | `business_outcome` |
| `55555` | Multiple savings accounts | `clarification_required` |
| `55556` | Credit card over limit | Success with warning |
| `55557` | Credit card payment past due | Success with warning |

These scenarios help test more than just the happy path.

---

## Error Handling

Replay does not treat every unexpected screen as the same type of failure.

### Member Not Found

If a member does not exist, replay returns:

```text
business_outcome
```

This is a valid business result, not a system crash.

### Temporary Service Error

Member `88888` shows a temporary service error on the first lookup.

Replay recognizes the problem, retries the application request, and continues the workflow.

### Restricted or Frozen Account

A restricted account or frozen savings account requires additional authorization.

Replay stops and returns:

```text
escalation_required
```

### Multiple Savings Accounts

If a member has multiple savings accounts, replay does not guess which balance the user wants.

It returns:

```text
clarification_required
```

### Non-Blocking Warnings

Some conditions are important but do not prevent the savings balance task from completing.

For example:

```text
credit_card_over_limit
credit_card_payment_past_due
```

Replay records these as business warnings and still returns the savings balance.

### Hard Failure

If an expected UI element cannot be found or another unrecoverable browser error happens, replay returns:

```text
hard_failure
```

For debugging, the system can also save a screenshot and DOM snapshot.

---

## Safety

The automation is restricted to the local LegacyBank application.

Allowed host:

```text
127.0.0.1:8000
```

Only known application routes and supported browser actions are allowed.

Supported actions include:

```text
fill
click
extract
```

Risky actions such as the following are blocked:

```text
transfer_money
submit_payment
delete
```

Safety checks run before browser actions and around navigation.

Member IDs are redacted from saved replay evidence.

Extracted output values are also redacted before being saved.

For example:

```json
{
  "outputs": {
    "savings_balance": "[REDACTED]"
  }
}
```

Known member and balance information is also masked before failure screenshots or DOM snapshots are saved.

No real banking credentials, customer information, or real banking websites are used in this project.

---

## Evidence

Execution evidence is saved in:

```text
evidence/
```

Depending on the run, evidence can include:

- Discovery logs
- Replay results
- Human handoff records
- Business outcomes
- Retry information
- Capability examples
- Failure screenshots
- Failure DOM snapshots

This makes it easier to understand what happened during a run and debug problems.

---

## Project Structure

```text
interface-ai-takehome/

├── app/
│   ├── agent.py
│   ├── recorder.py
│   ├── replay.py
│   ├── models.py
│   ├── safety.py
│   └── handoff.py
│
├── demo_app/
│   ├── main.py
│   ├── data.py
│   ├── scenarios.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── search.html
│   │   ├── member_details.html
│   │   ├── member_not_found.html
│   │   ├── manual_review.html
│   │   ├── restricted.html
│   │   ├── temporary_error.html
│   │   ├── savings_frozen.html
│   │   ├── no_savings.html
│   │   ├── multiple_savings.html
│   │   ├── credit_over_limit.html
│   │   └── credit_past_due.html
│   │
│   └── static/
│       └── styles.css
│
├── artifacts/
├── evidence/
├── tests/
├── requirements.txt
├── REPORT.md
└── README.md
```

The `app/` folder contains the automation system.

The `demo_app/` folder contains the synthetic LegacyBank application used as the automation target.

---

## Setup

### 1. Create a Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 3. Configure Gemini

Create a `.env` file in the project root:

```text
GEMINI_API_KEY=your_api_key_here
```

The real `.env` file is ignored by Git.

---

## Start LegacyBank

In the first terminal:

```bash
source .venv/bin/activate
python -m uvicorn demo_app.main:app --reload --port 8000
```

The application will run locally at:

```text
http://127.0.0.1:8000
```

---

## Run Discovery

Open a second terminal:

```bash
source .venv/bin/activate
python -m app.agent
```

Gemini observes the live application and decides what browser action to perform next.

The current discovery example uses member `77777`, which intentionally triggers human handoff.

When manual verification appears:

1. Click **Approve and Continue** in the browser.
2. Return to the terminal.
3. Press Enter.

The agent then continues in the same browser session.

After discovery succeeds, the capability is saved to:

```text
artifacts/discovered_get_savings_balance.json
```

Discovery evidence is saved under:

```text
evidence/
```

---

## Run Replay

Replay uses the saved capability and does not require Gemini decisions.

### Normal Account

```bash
python -m app.replay 12345
```

### Temporary Service Error

```bash
python -m app.replay 88888
```

### Restricted Account

```bash
python -m app.replay 66666
```

### Member Not Found

```bash
python -m app.replay 99999
```

### Savings Account Frozen

```bash
python -m app.replay 33333
```

### No Savings Account

```bash
python -m app.replay 44444
```

### Multiple Savings Accounts

```bash
python -m app.replay 55555
```

### Credit Card Over Limit

```bash
python -m app.replay 55556
```

### Credit Card Payment Past Due

```bash
python -m app.replay 55557
```

---

## Technologies

This project uses:

- Python
- FastAPI
- Playwright
- Gemini 3.6 Flash
- Pydantic
- Jinja2
- JSON artifacts and evidence files

---

## Gemini API Note

Gemini is required only during discovery.

API availability or quota limits can sometimes affect a discovery run.

Once a capability has already been created, deterministic replay does not depend on Gemini.
````

That is the **full README**, so you can select everything inside the block and paste it directly into `README.md`.
