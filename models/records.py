from typing import Literal, TypedDict


Difficulty = Literal["Easy", "Medium", "Hard"]
OptionKey = Literal["A", "B", "C", "D"]


class QuestionRecord(TypedDict):
    id: int
    topic_id: int
    question_text: str
    options: list[str]
    correct_option: OptionKey
    explanation: str
    difficulty: Difficulty
    active: int
    created_at: str
    source_document_id: int | None
    topic_name: str
    subject_name: str


class ExamAnswerOptionRecord(TypedDict):
    key: OptionKey
    text: str
    is_correct: bool
    is_selected: bool


class ExamAnswerRecord(TypedDict):
    question_id: int
    question_text: str
    topic_name: str
    subject_name: str
    selected_option: OptionKey | None
    selected_answer: str | None
    correct_option: OptionKey
    correct_answer: str
    is_correct: bool
    explanation: str | None
    options: list[ExamAnswerOptionRecord]


class ExamReviewRecord(TypedDict):
    id: int
    title: str
    completed_at: str
    total_questions: int
    score: float
    max_score: float
    percentage: float
    correct_count: int
    incorrect_count: int
    unanswered_count: int
    answers: list[ExamAnswerRecord]
