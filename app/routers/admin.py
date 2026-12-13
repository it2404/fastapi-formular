import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Survey
from ..schemas import QuestionIn, SurveyIn
from ..security import require_admin
from ..services import build_results, create_survey
from ..templating import templates

router = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])


@router.get("")
def dashboard(request: Request, db: Session = Depends(get_db)):
    surveys = db.query(Survey).order_by(Survey.created_at.desc()).all()
    return templates.TemplateResponse(
        request, "admin_list.html", {"surveys": surveys}
    )


@router.get("/new")
def new_survey(request: Request):
    return templates.TemplateResponse(request, "admin_new.html")


def _parse_questions(raw: str) -> list[QuestionIn]:
    try:
        data = json.loads(raw or "[]")
    except json.JSONDecodeError as exc:
        raise ValueError("Neplatný formát otázek (JSON).") from exc
    if not isinstance(data, list):
        raise ValueError("Otázky musí být pole.")
    questions: list[QuestionIn] = []
    for item in data:
        try:
            questions.append(QuestionIn(**item))
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"Neplatná otázka: {exc}") from exc
    return questions


@router.post("/new")
async def create_survey_form(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    title = str(form.get("title") or "").strip()
    description = str(form.get("description") or "").strip()
    raw_questions = str(form.get("questions_json") or "[]")

    try:
        if not title:
            raise ValueError("Zadej název dotazníku.")
        questions = _parse_questions(raw_questions)
        if not questions:
            raise ValueError("Přidej alespoň jednu otázku.")
        create_survey(
            db,
            SurveyIn(title=title, description=description, questions=questions),
        )
    except ValueError as exc:
        return templates.TemplateResponse(
            request,
            "admin_new.html",
            {
                "error": str(exc),
                "title": title,
                "description": description,
                "questions_json": raw_questions,
            },
            status_code=400,
        )
    return RedirectResponse(url="/admin", status_code=303)


@router.post("/surveys/{survey_id}/toggle")
def toggle_survey(survey_id: int, db: Session = Depends(get_db)):
    survey = db.get(Survey, survey_id)
    if survey is None:
        raise HTTPException(status_code=404, detail="Dotazník nenalezen")
    survey.is_active = not survey.is_active
    db.commit()
    return RedirectResponse(url="/admin", status_code=303)


@router.post("/surveys/{survey_id}/delete")
def delete_survey(survey_id: int, db: Session = Depends(get_db)):
    survey = db.get(Survey, survey_id)
    if survey is None:
        raise HTTPException(status_code=404, detail="Dotazník nenalezen")
    db.delete(survey)
    db.commit()
    return RedirectResponse(url="/admin", status_code=303)


@router.get("/surveys/{survey_id}/results")
def results(survey_id: int, request: Request, db: Session = Depends(get_db)):
    survey = db.get(Survey, survey_id)
    if survey is None:
        raise HTTPException(status_code=404, detail="Dotazník nenalezen")
    data = build_results(survey)
    return templates.TemplateResponse(
        request, "results.html", {"survey": survey, "results": data}
    )
