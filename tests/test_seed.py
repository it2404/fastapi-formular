from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registrace modelů do Base.metadata)
from app.database import Base
from app.models import Question, Response, Survey
from app.seed import DEMO_TITLE, LEGACY_DEMO_TITLE, seed_demo


def _session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_seed_creates_demo_once():
    db = _session()
    seed_demo(db)
    seed_demo(db)

    surveys = db.query(Survey).all()
    assert len(surveys) == 1
    assert surveys[0].title == DEMO_TITLE
    assert any(q.qtype == "multiple" for q in surveys[0].questions)


def test_seed_replaces_legacy_demo_without_answers():
    db = _session()
    db.add(Survey(title=LEGACY_DEMO_TITLE, description="stary"))
    db.commit()

    seed_demo(db)

    titles = {survey.title for survey in db.query(Survey).all()}
    assert titles == {DEMO_TITLE}


def test_seed_keeps_legacy_demo_with_answers():
    db = _session()
    legacy = Survey(title=LEGACY_DEMO_TITLE, description="stary")
    db.add(legacy)
    db.commit()

    db.add(Question(survey_id=legacy.id, text="x", qtype="text"))
    db.add(Response(survey_id=legacy.id))
    db.commit()

    seed_demo(db)

    titles = {survey.title for survey in db.query(Survey).all()}
    assert titles == {LEGACY_DEMO_TITLE}
