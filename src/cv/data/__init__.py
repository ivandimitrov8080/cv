from os.path import expanduser
from datetime import datetime
from peewee import DatabaseProxy, Model, DateTimeField
from playhouse.pool import PooledSqliteDatabase

from cv.data.questions import Answer, Question, QuestionVariant

DEFAULT_DB = ":memory:"

db = DatabaseProxy()

class BaseModel(Model):
    created_at = DateTimeField(default=datetime.now)
    updated_at = DateTimeField(default=datetime.now)

    class Meta:
        database = db
        abstract = True

from cv.config import Config
from cv.data.lead import Comment, Lead, Tag

def install_touch_triggers(database: PooledSqliteDatabase, models: list[BaseModel]):
    for model in models:
        name = model._meta.table_name
        database.execute_sql(f"DROP TRIGGER IF EXISTS {name}_touch_updated_at")
        database.execute_sql(f"""
            CREATE TRIGGER {name}_touch_updated_at
            AFTER UPDATE ON {name}
            FOR EACH ROW
            WHEN NEW.updated_at IS OLD.updated_at
            BEGIN
                UPDATE {name}
                   SET updated_at = strftime('%Y-%m-%d %H:%M:%S', 'now')
                 WHERE rowid = NEW.rowid;
            END;
        """)


def init_db(cfg: Config):
    db_path = expanduser(cfg.data.db) or DEFAULT_DB
    database = PooledSqliteDatabase(db_path,
                                    max_connections=10,
                                    stale_timeout=300)
    db.initialize(database)
    database.connect(reuse_if_open=True)
    models = [Lead, Comment, Tag, Question, QuestionVariant, Answer]
    database.create_tables(models)
    install_touch_triggers(database, models)
