from asyncio import run
from sys import argv

from cv.actions import go_apply, go_search, init_actions
from cv.agents import init_agents
from cv.config import Config, parse_config
from cv.data import init_db
from cv.web import serve

cfg: Config

def setup():
    global cfg
    cfg = parse_config()
    init_agents(cfg)
    init_db(cfg)
    init_actions(cfg)

def main() -> None:
    setup()
    match argv[1]:
        case "apply":
            run(go_apply())
        case "app":
            serve()
        case _:
            run(go_search())
