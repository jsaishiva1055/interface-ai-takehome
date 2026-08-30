from fastapi import FastAPI, Form, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from demo_app.data import MEMBERS, TEMPORARY_FAILURES
from demo_app.scenarios import (
    MANUAL_REVIEW,
    RESTRICTED,
    TEMPORARY_ERROR,
    SAVINGS_FROZEN,
    NO_SAVINGS,
    MULTIPLE_SAVINGS,
    CREDIT_OVER_LIMIT,
    CREDIT_PAST_DUE,
    get_scenario,
)


app = FastAPI()

app.mount(
    "/static",
    StaticFiles(directory="demo_app/static"),
    name="static",
)

templates = Jinja2Templates(
    directory="demo_app/templates"
)


@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="search.html",
        context={
            "error_message": None,
        },
    )


@app.post("/search")
def search_member(
    request: Request,
    member_id: str = Form(""),
):
    member_id = member_id.strip()

    if not member_id:
        return templates.TemplateResponse(
            request=request,
            name="search.html",
            context={
                "error_message": (
                    "Please enter a member ID before searching."
                ),
            },
        )

    member = MEMBERS.get(member_id)

    if not member:
        return templates.TemplateResponse(
            request=request,
            name="member_not_found.html",
            context={},
        )

    scenario = get_scenario(member)

    if scenario == MANUAL_REVIEW:
        return templates.TemplateResponse(
            request=request,
            name="manual_review.html",
            context={
                "member_id": member_id,
            },
        )

    if scenario == RESTRICTED:
        return templates.TemplateResponse(
            request=request,
            name="restricted.html",
            context={},
        )

    if scenario == TEMPORARY_ERROR:
        attempt_count = TEMPORARY_FAILURES.get(
            member_id,
            0,
        )

        if attempt_count == 0:
            TEMPORARY_FAILURES[member_id] = 1

            return templates.TemplateResponse(
                request=request,
                name="temporary_error.html",
                context={
                    "member_id": member_id,
                },
            )

        TEMPORARY_FAILURES[member_id] = 0

    if scenario == SAVINGS_FROZEN:
        return templates.TemplateResponse(
            request=request,
            name="savings_frozen.html",
            context={
                "member_id": member_id,
                "member": member,
            },
        )

    if scenario == NO_SAVINGS:
        return templates.TemplateResponse(
            request=request,
            name="no_savings.html",
            context={
                "member_id": member_id,
                "member": member,
            },
        )

    if scenario == MULTIPLE_SAVINGS:
        return templates.TemplateResponse(
            request=request,
            name="multiple_savings.html",
            context={
                "member_id": member_id,
                "member": member,
            },
        )

    if scenario == CREDIT_OVER_LIMIT:
        return templates.TemplateResponse(
            request=request,
            name="credit_over_limit.html",
            context={
                "member_id": member_id,
                "member": member,
            },
        )

    if scenario == CREDIT_PAST_DUE:
        return templates.TemplateResponse(
            request=request,
            name="credit_past_due.html",
            context={
                "member_id": member_id,
                "member": member,
            },
        )

    return render_member_details(
        request,
        member_id,
        member,
    )


@app.post("/approve")
def approve_member(
    request: Request,
    member_id: str = Form(...),
):
    member = MEMBERS.get(member_id)

    if not member:
        return templates.TemplateResponse(
            request=request,
            name="member_not_found.html",
            context={},
        )

    return render_member_details(
        request,
        member_id,
        member,
    )


def render_member_details(
    request: Request,
    member_id: str,
    member: dict,
):
    checking_class = ""

    is_overdrawn = member["checking"].startswith("-")

    if is_overdrawn:
        checking_class = "negative"

    status_class = "status-active"

    if member["status"] == "MANUAL REVIEW":
        status_class = "status-review"

    if member["status"] == "RESTRICTED":
        status_class = "status-restricted"

    return templates.TemplateResponse(
        request=request,
        name="member_details.html",
        context={
            "member_id": member_id,
            "member": member,
            "checking_class": checking_class,
            "is_overdrawn": is_overdrawn,
            "status_class": status_class,
        },
    )