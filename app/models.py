import json
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class Survey(Base):
    __tablename__ = "surveys"

    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    questions = relationship(
        "Question",
        back_populates="survey",
        cascade="all, delete-orphan",
        order_by="Question.position",
    )
    responses = relationship(
        "Response", back_populates="survey", cascade="all, delete-orphan"
    )


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True)
    survey_id = Column(
        Integer, ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False
    )
    text = Column(Text, nullable=False)
    qtype = Column(String(20), default="text", nullable=False)  # text | single | multiple
    options = Column(Text, default="", nullable=False)  # JSON list řetězců
    required = Column(Boolean, default=True, nullable=False)
    position = Column(Integer, default=0, nullable=False)

    survey = relationship("Survey", back_populates="questions")
    answers = relationship(
        "Answer", back_populates="question", cascade="all, delete-orphan"
    )

    @property
    def option_list(self) -> list[str]:
        try:
            data = json.loads(self.options or "[]")
            return [str(item) for item in data]
        except (ValueError, TypeError):
            return []

    @option_list.setter
    def option_list(self, value: list[str]) -> None:
        self.options = json.dumps(list(value), ensure_ascii=False)


class Response(Base):
    __tablename__ = "responses"

    id = Column(Integer, primary_key=True)
    survey_id = Column(
        Integer, ForeignKey("surveys.id", ondelete="CASCADE"), nullable=False
    )
    respondent = Column(String(100), default="", nullable=False)
    submitted_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    survey = relationship("Survey", back_populates="responses")
    answers = relationship(
        "Answer", back_populates="response", cascade="all, delete-orphan"
    )


class Answer(Base):
    __tablename__ = "answers"

    id = Column(Integer, primary_key=True)
    response_id = Column(
        Integer, ForeignKey("responses.id", ondelete="CASCADE"), nullable=False
    )
    question_id = Column(
        Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    value = Column(Text, default="", nullable=False)

    response = relationship("Response", back_populates="answers")
    question = relationship("Question", back_populates="answers")

    @property
    def values(self) -> list[str]:
        """Pro multiple-choice je hodnota uložená jako JSON pole."""
        try:
            data = json.loads(self.value or "[]")
            if isinstance(data, list):
                return [str(v) for v in data]
        except (ValueError, TypeError):
            pass
        return [self.value] if self.value else []
