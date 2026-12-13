from sqlalchemy.orm import Session

from .models import Survey
from .schemas import QuestionIn, SurveyIn
from .services import create_survey


def seed_demo(db: Session) -> None:
    """Vytvoří ukázkový dotazník, pokud databáze neobsahuje žádný."""
    if db.query(Survey).count() > 0:
        return

    demo = SurveyIn(
        title="Spokojenost s týmem",
        description="Krátký ukázkový dotazník. Můžeš ho smazat v administraci.",
        questions=[
            QuestionIn(text="Jak se jmenuješ?", qtype="text", required=True),
            QuestionIn(
                text="Jak jsi celkově spokojený/á?",
                qtype="single",
                required=True,
                options=["Velmi spokojen", "Spokojen", "Neutrální", "Nespokojen"],
            ),
            QuestionIn(
                text="Co bys zlepšil/a?",
                qtype="multiple",
                required=False,
                options=["Komunikace", "Nástroje", "Procesy", "Nic"],
            ),
            QuestionIn(
                text="Máš nějaký komentář?",
                qtype="text",
                required=False,
            ),
        ],
    )
    create_survey(db, demo)
