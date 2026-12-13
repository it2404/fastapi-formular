import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Answer, Response, Survey
from ..security import is_admin
from ..templating import templates

router = APIRouter()


@router.get("/")
def index(
    request: Request,
    admin: bool = Depends(is_admin),
    db: Session = Depends(get_db),
):
    query = db.query(Survey)
    if not admin:
        query = query.filter(Survey.is_active.is_(True))
    surveys = query.order_by(Survey.created_at.desc()).all()
    return templates.TemplateResponse(
        request,
        "index.html",
        {"surveys": surveys, "is_admin": admin},
    )


@router.get("/s/{survey_id}")
def show_survey(survey_id: int, request: Request, db: Session = Depends(get_db)):
    survey = db.get(Survey, survey_id)
    if survey is None or not survey.is_active:
        raise HTTPException(status_code=404, detail="Dotazník nenalezen")
    return templates.TemplateResponse(
        request, "survey.html", {"survey": survey, "error": None}
    )


@router.post("/s/{survey_id}/submit")
async def submit_survey(
    survey_id: int, request: Request, db: Session = Depends(get_db)
):
    survey = db.get(Survey, survey_id)
    if survey is None or not survey.is_active:
        raise HTTPException(status_code=404, detail="Dotazník nenalezen")

    form = await request.form()
    respondent = str(form.get("respondent") or "").strip()
    missing: list[str] = []
    response = Response(survey_id=survey.id, respondent=respondent)

    for question in survey.questions:
        if question.qtype == "multiple":
            values = [str(v) for v in form.getlist(f"q_{question.id}") if v]
            if question.required and not values:
                missing.append(question.text)
            stored = json.dumps(values, ensure_ascii=False)
        else:
            value = str(form.get(f"q_{question.id}") or "").strip()
            if question.required and not value:
                missing.append(question.text)
            stored = value
        response.answers.append(Answer(question_id=question.id, value=stored))

    if missing:
        return templates.TemplateResponse(
            request,
            "survey.html",
            {
                "survey": survey,
                "error": "Vyplň prosím povinné otázky: " + ", ".join(missing),
            },
            status_code=400,
        )

    db.add(response)
    db.commit()
    return RedirectResponse(url=f"/s/{survey.id}/thanks", status_code=303)


@router.get("/s/{survey_id}/thanks")
def thanks(survey_id: int, request: Request, db: Session = Depends(get_db)):
    survey = db.get(Survey, survey_id)
    if survey is None:
        raise HTTPException(status_code=404, detail="Dotazník nenalezen")
    return templates.TemplateResponse(
        request, "thanks.html", {"survey": survey}
    )
