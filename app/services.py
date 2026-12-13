import json
from collections import Counter

from sqlalchemy.orm import Session

from .models import Answer, Question, Response, Survey
from .schemas import SurveyIn


def create_survey(db: Session, data: SurveyIn) -> Survey:
    survey = Survey(
        title=data.title.strip(),
        description=(data.description or "").strip(),
        is_active=data.is_active,
    )
    for index, item in enumerate(data.questions):
        question = Question(
            text=item.text.strip(),
            qtype=item.qtype,
            required=item.required,
            position=index,
        )
        question.option_list = [
            opt.strip() for opt in item.options if opt.strip()
        ]
        survey.questions.append(question)
    db.add(survey)
    db.commit()
    db.refresh(survey)
    return survey


def build_results(survey: Survey) -> dict:
    """Sestaví agregované výsledky dotazníku pro zobrazení."""
    items = []
    for question in survey.questions:
        item: dict = {
            "question": question,
            "type": question.qtype,
            "counts": [],
            "texts": [],
            "responses": 0,
        }
        if question.qtype in ("single", "multiple"):
            counter: Counter[str] = Counter()
            for response in survey.responses:
                for answer in response.answers:
                    if answer.question_id != question.id:
                        continue
                    if question.qtype == "single":
                        if answer.value:
                            counter[answer.value] += 1
                    else:
                        for value in answer.values:
                            counter[value] += 1
            item["counts"] = [
                {"option": option, "count": counter.get(option, 0)}
                for option in question.option_list
            ]
            item["responses"] = sum(1 for r in survey.responses)
        else:
            for response in survey.responses:
                for answer in response.answers:
                    if answer.question_id == question.id and answer.value:
                        item["texts"].append(
                            {"respondent": response.respondent, "value": answer.value}
                        )
            item["responses"] = len(item["texts"])
        items.append(item)

    return {"total": len(survey.responses), "items": items}


def save_response(
    db: Session, survey: Survey, respondent: str, values: dict[int, list[str]]
) -> Response:
    """Uloží odpovědi. values: mapování question_id -> seznam hodnot."""
    response = Response(survey_id=survey.id, respondent=(respondent or "").strip())
    for question in survey.questions:
        raw = values.get(question.id, [])
        if question.qtype == "multiple":
            stored = json.dumps([v for v in raw if v], ensure_ascii=False)
        else:
            stored = raw[0] if raw else ""
        response.answers.append(Answer(question_id=question.id, value=stored))
    db.add(response)
    db.commit()
    db.refresh(response)
    return response
