from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import __version__
from ..database import get_db
from ..models import Survey
from ..schemas import ResponseIn, SurveyIn, SurveyOut
from ..security import require_admin
from ..services import build_results, create_survey, save_response

router = APIRouter(prefix="/api", tags=["api"])


def _survey_detail(survey: Survey) -> dict:
    return {
        "id": survey.id,
        "title": survey.title,
        "description": survey.description,
        "is_active": survey.is_active,
        "created_at": survey.created_at,
        "questions": [
            {
                "id": q.id,
                "text": q.text,
                "qtype": q.qtype,
                "required": q.required,
                "options": q.option_list,
            }
            for q in survey.questions
        ],
    }


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@router.get("/surveys", response_model=list[SurveyOut])
def list_surveys(active_only: bool = True, db: Session = Depends(get_db)):
    query = db.query(Survey)
    if active_only:
        query = query.filter(Survey.is_active.is_(True))
    return query.order_by(Survey.created_at.desc()).all()


@router.get("/surveys/{survey_id}")
def get_survey(survey_id: int, db: Session = Depends(get_db)):
    survey = db.get(Survey, survey_id)
    if survey is None:
        raise HTTPException(status_code=404, detail="Dotazník nenalezen")
    return _survey_detail(survey)


@router.post(
    "/surveys",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_survey_api(data: SurveyIn, db: Session = Depends(get_db)):
    survey = create_survey(db, data)
    return _survey_detail(survey)


@router.post("/surveys/{survey_id}/responses", status_code=status.HTTP_201_CREATED)
def submit_response(
    survey_id: int, payload: ResponseIn, db: Session = Depends(get_db)
):
    survey = db.get(Survey, survey_id)
    if survey is None or not survey.is_active:
        raise HTTPException(status_code=404, detail="Dotazník nenalezen")

    valid_ids = {q.id for q in survey.questions}
    values: dict[int, list[str]] = {}
    for answer in payload.answers:
        if answer.question_id not in valid_ids:
            raise HTTPException(
                status_code=400,
                detail=f"Otázka {answer.question_id} nepatří do dotazníku.",
            )
        values.setdefault(answer.question_id, []).append(answer.value)

    missing = [
        q.text
        for q in survey.questions
        if q.required and not any(v for v in values.get(q.id, []))
    ]
    if missing:
        raise HTTPException(
            status_code=422,
            detail={"message": "Chybí povinné odpovědi", "questions": missing},
        )

    response = save_response(db, survey, payload.respondent, values)
    return {"id": response.id, "submitted_at": response.submitted_at}


@router.get("/surveys/{survey_id}/results", dependencies=[Depends(require_admin)])
def get_results(survey_id: int, db: Session = Depends(get_db)):
    survey = db.get(Survey, survey_id)
    if survey is None:
        raise HTTPException(status_code=404, detail="Dotazník nenalezen")
    data = build_results(survey)
    items = []
    for item in data["items"]:
        question = item["question"]
        items.append(
            {
                "question_id": question.id,
                "question": question.text,
                "type": item["type"],
                "counts": item["counts"],
                "texts": item["texts"],
                "response_count": item["responses"],
            }
        )
    return {"survey_id": survey.id, "total": data["total"], "items": items}
