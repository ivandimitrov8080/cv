from os.path import expanduser

from peewee import DatabaseProxy, Model, SqliteDatabase
from playhouse.pool import PooledSqliteDatabase

DEFAULT_DB = ":memory:"

db = DatabaseProxy()

class BaseModel(Model):
    class Meta:
        database = db

from cv.config import Config
from cv.data.lead import Comment, Lead, Tag

def init_db(cfg: Config):
    db_path = expanduser(cfg.data.db) or DEFAULT_DB
    database = PooledSqliteDatabase(db_path,
                                    max_connections=10,
                                    stale_timeout=300)
    db.initialize(database)
    database.connect(reuse_if_open=True)
    database.create_tables([Lead, Comment, Tag])
