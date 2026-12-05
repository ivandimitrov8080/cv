from cv.actions import init_actions
from cv.agents import init_agents
from cv.config import Config, parse_config
from cv.data import init_db
from cv.email import init_mail
from cv.web import serve

cfg: Config

def setup():
    global cfg
    cfg = parse_config()
    init_agents(cfg)
    init_db(cfg)
    init_actions(cfg)
    init_mail(cfg)

def main() -> None:
    setup()
    serve()
