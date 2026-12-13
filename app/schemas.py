from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

QuestionType = Literal["text", "single", "multiple"]


class QuestionIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    qtype: QuestionType = "text"
    options: list[str] = Field(default_factory=list)
    required: bool = True


class SurveyIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    is_active: bool = True
    questions: list[QuestionIn] = Field(default_factory=list)


class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    qtype: QuestionType
    required: bool
    options: list[str]


class SurveyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    is_active: bool
    created_at: datetime


class SurveyDetailOut(SurveyOut):
    questions: list[QuestionOut]


class AnswerIn(BaseModel):
    question_id: int
    value: str


class ResponseIn(BaseModel):
    respondent: str = Field(default="", max_length=100)
    answers: list[AnswerIn] = Field(default_factory=list)
