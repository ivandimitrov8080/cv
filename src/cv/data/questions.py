from cv.data import BaseModel
from datetime import datetime
import re
import unicodedata

from peewee import (
    TextField,
    CharField,
    ForeignKeyField,
    BooleanField,
    IntegerField,
    DateTimeField,
)
from playhouse.sqlite_ext import JSONField

def normalize_text(value: str) -> str:
    """Conservative normalization for exact/alias lookup."""
    value = unicodedata.normalize("NFKC", value or "")
    value = value.casefold()
    value = re.sub(r"[^\w\s]", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value


class AnswerType:
    TEXT = "text"
    TEXTAREA = "textarea"
    SELECT = "select"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    DATE = "date"
    NUMBER = "number"
    BOOLEAN = "boolean"
    FILE = "file"

    CHOICES = (
        (TEXT, "Text"),
        (TEXTAREA, "Textarea"),
        (SELECT, "Select"),
        (RADIO, "Radio"),
        (CHECKBOX, "Checkbox"),
        (DATE, "Date"),
        (NUMBER, "Number"),
        (BOOLEAN, "Boolean"),
        (FILE, "File"),
    )


class Question(BaseModel):
    canonical_text = TextField()
    normalized_text = TextField(unique=True)
    answer_type = CharField(max_length=32, index=True)
    category = CharField(max_length=64, null=True, index=True)

    created_at = DateTimeField(default=datetime.now)
    updated_at = DateTimeField(default=datetime.now)

    def save(self, *args, **kwargs):
        if not self.normalized_text:
            self.normalized_text = normalize_text(self.canonical_text)
        self.updated_at = datetime.now()
        return super().save(*args, **kwargs)


class QuestionVariant(BaseModel):
    question = ForeignKeyField(
        Question,
        backref="variants",
        on_delete="CASCADE",
    )
    variant_text = TextField()
    normalized_text = TextField(index=True)
    source = CharField(max_length=64, null=True, index=True)

    created_at = DateTimeField(default=datetime.now)

    def save(self, *args, **kwargs):
        if not self.normalized_text:
            self.normalized_text = normalize_text(self.variant_text)
        return super().save(*args, **kwargs)


class Answer(BaseModel):
    question = ForeignKeyField(
        Question,
        backref="answers",
        on_delete="CASCADE",
    )

    # Scalar for text/radio/select/date/number.
    # List for checkbox/multi-select.
    value_json = JSONField()

    is_default = BooleanField(default=False, index=True)
    priority = IntegerField(default=0)

    # None = unconditional answer.
    # Example: {"country": "US"} or {"job_family": "engineering"}
    conditions_json = JSONField(null=True)

    created_at = DateTimeField(default=datetime.now)
    updated_at = DateTimeField(default=datetime.now)

    def save(self, *args, **kwargs):
        self.updated_at = datetime.now()
        return super().save(*args, **kwargs)
