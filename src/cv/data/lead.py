from datetime import datetime
from enum import Enum

import pydantic
from peewee import CharField, DateTimeField, ForeignKeyField, TextField

from cv.data import BaseModel, db


class LeadState(str, Enum):
    NEW = "new"
    PROCESSING = "processing"
    APPLIED = "applied"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"

class LeadTag(str, Enum):
    REMOTE = "remote"
    BACKEND = "backend"
    FRONTEND = "frontend"
    SYSADMIN = "sysadmin"
    ON_SITE = "onsite"
    JAVA = "java"
    JAVASCRIPT = "javascript"
    NIX = "nix"
    LINUX = "linux"


class Lead(BaseModel):
    url = TextField(unique=True, primary_key=True)
    title = TextField()
    description = TextField()
    state = CharField(
        default=LeadState.NEW,
        choices=[(c.value, c.name) for c in LeadState]
    )
    def save(self, *args, **kwargs):
        self.updated_at = datetime.now()
        return super().save(*args, **kwargs)

    created_at = DateTimeField(default=datetime.now)
    updated_at = DateTimeField(default=datetime.now)
    comments: list[Comment]
    tags: list[Tag]

class Comment(BaseModel):
    lead = ForeignKeyField(Lead, backref="comments", on_delete="CASCADE")
    value = TextField()
    created = DateTimeField(default=datetime.now)

class Tag(BaseModel):
    lead = ForeignKeyField(Lead, backref="tags", on_delete="CASCADE")
    value = CharField(choices=[(c.value, c.name) for c in LeadTag])
    created = DateTimeField(default=datetime.now)

class SearchResultSchema(pydantic.BaseModel):
    url: str
    title: str
    description: str
    tags: list[LeadTag] = pydantic.Field(default_factory=list)

class ApplyResultSchema(pydantic.BaseModel):
    state: LeadState = LeadState.APPLIED
    comments: list[str] = pydantic.Field(default_factory=list)

def save_leads(leads: list[SearchResultSchema]) -> list[Lead]:
    by_url = {lead.url: lead for lead in leads}
    if not by_url:
        return []

    existing = {
        row.url for row in
        Lead.select(Lead.url).where(Lead.url.in_(list(by_url)))
    }
    fresh = [s for url, s in by_url.items() if url not in existing]
    if not fresh:
        return []

    rows = [
        Lead(url=s.url,
             title=s.title,
             description=s.description,
             state=LeadState.NEW)
        for s in fresh
    ]

    with db.atomic():
        Lead.bulk_create(rows, batch_size=100)
        Tag.bulk_create(
            [Tag(lead=r.url, value=LeadTag(t).value) for r, s in zip(rows, fresh) for t in s.tags],
            batch_size=100,
        ) if any(s.tags for s in fresh) else None

    return rows


def update_after_apply(url: str, lead: ApplyResultSchema):
    with db.atomic():
        Lead.update(state=lead.state).where(Lead.url == url).execute()
        for c in lead.comments:
            Comment.create(lead=url, value=c)

def next_lead() -> Lead | None:
    with db.atomic():
        lead = Lead.get(Lead.state == LeadState.NEW)
        Lead.update(state=LeadState.PROCESSING).where(Lead.url == lead.url).execute()
    return lead
