import operator
from functools import reduce

import pydantic
from peewee import BooleanField, Case, ForeignKeyField, TextField, Value, fn, prefetch

from cv.data import BaseModel

STOPWORDS = frozenset(["a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are", "aren't", "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but", "by", "can", "can't", "cannot", "could", "couldn't", "did", "didn't", "do", "does", "doesn't", "doing", "don't", "down", "during", "each", "few", "for", "from", "further", "had", "hadn't", "has", "hasn't", "have", "haven't", "having", "he", "he'd", "he'll", "he's", "her", "here", "here's", "hers", "herself", "him", "himself", "his", "how", "how's", "i", "i'd", "i'll", "i'm", "i've", "if", "in", "into", "is", "isn't", "it", "it's", "its", "itself", "let's", "me", "more", "most", "mustn't", "my", "myself", "no", "nor", "not", "of", "off", "on", "once", "only", "or", "other", "ought", "our", "ours", "ourselves", "out", "over", "own", "same", "shan't", "she", "she'd", "she'll", "she's", "should", "shouldn't", "so", "some", "such", "than", "that", "that's", "the", "their", "theirs", "them", "themselves", "then", "there", "there's", "these", "they", "they'd", "they'll", "they're", "they've", "this", "those", "through", "to", "too", "under", "until", "up", "very", "was", "wasn't", "we", "we'd", "we'll", "we're", "we've", "were", "weren't", "what", "what's", "when", "when's", "where", "where's", "which", "while", "who", "who's", "whom", "why", "why's", "with", "won't", "would", "wouldn't", "you", "you'd", "you'll", "you're", "you've", "your", "yours", "yourself", "yourselves"])

def _keywords(text: str) -> list[str]:
    return [w for w in (t.lower() for t in text.split()) if w and w not in STOPWORDS]

class Question(BaseModel):
    text = TextField()
    rejected = BooleanField(default=False)
    answers: list[Answer]

class Answer(BaseModel):
    question = ForeignKeyField(
        Question,
        backref="answers",
        on_delete="CASCADE",
    )
    text = TextField()
    notes: list[AnswerNote]

class AnswerNote(BaseModel):
    answer = ForeignKeyField(
        Answer,
        backref="notes",
        on_delete="CASCADE"
    )
    text = TextField()


class QuestionToolSchema(pydantic.BaseModel):
    question: str
    answers: list[str]

def to_tool_schema(question: Question):
    return QuestionToolSchema(question=question.text, answers=[x.text for x in question.answers])

def _has_answer():
    return fn.EXISTS(Answer.select().where(Answer.question == Question.id))

def find_questions_with_answers(text: str) -> list[Question]:
    words = [w for w in _keywords(text) if w]
    if not words:
        return []

    conds = [Question.text.contains(w) for w in words]
    score = Value(0)
    for c in conds:
        score = score + Case(None, [(c, 1)], 0)

    query = (Question
             .select(Question, score.alias("score"))
             .where(reduce(operator.or_, conds) & _has_answer)
             .order_by(score.desc())
             .limit(10))

    return prefetch(query, Answer.select())

def find_all_questions(text: str) -> list[Question]:
    words = [w for w in text.split() if w]
    if not words:
        return []
    conds = [Question.text.contains(w) for w in words]
    query = (Question
             .select()
             .where(reduce(operator.or_, conds)))
    return query.execute()
