from sqlalchemy.orm import Session

from .models import Survey
from .schemas import QuestionIn, SurveyIn
from .services import create_survey

DEMO_TITLE = "Oblíbená hra"
LEGACY_DEMO_TITLE = "Spokojenost s týmem"


def _demo_survey() -> SurveyIn:
    return SurveyIn(
        title=DEMO_TITLE,
        description="Krátký ukázkový dotazník o tvé oblíbené hře. Můžeš ho smazat v administraci.",
        questions=[
            QuestionIn(
                text="Jaká je tvoje oblíbená hra?",
                qtype="text",
                required=True,
            ),
            QuestionIn(
                text="Jaký žánr tě nejvíc baví?",
                qtype="single",
                required=True,
                options=[
                    "Akční",
                    "RPG",
                    "Strategie",
                    "Sportovní",
                    "Simulace",
                    "Horor",
                    "Jiné",
                ],
            ),
            QuestionIn(
                text="Na jaké platformě hraješ?",
                qtype="multiple",
                required=True,
                options=[
                    "PC",
                    "PlayStation",
                    "Xbox",
                    "Nintendo Switch",
                    "Mobil",
                    "VR",
                ],
            ),
            QuestionIn(
                text="Kolik hodin týdně průměrně hraješ?",
                qtype="single",
                required=True,
                options=["Méně než 5", "5–10", "10–20", "20 a více"],
            ),
            QuestionIn(
                text="Proč tě tvoje oblíbená hra baví?",
                qtype="text",
                required=False,
            ),
        ],
    )


def seed_demo(db: Session) -> None:
    """Vytvoří ukázkový dotazník, pokud databáze neobsahuje žádný.

    Pokud existuje jen původní ukázkový dotazník bez odpovědí, nahradí ho
    novou ukázkou „Oblíbená hra“.
    """
    surveys = db.query(Survey).all()

    if not surveys:
        create_survey(db, _demo_survey())
        return

    if len(surveys) == 1:
        legacy = surveys[0]
        if legacy.title == LEGACY_DEMO_TITLE and not legacy.responses:
            db.delete(legacy)
            db.commit()
            create_survey(db, _demo_survey())
