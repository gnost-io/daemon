import sys
import logging
import pathlib


MODE: str = "w"
PATH = pathlib.Path(__file__).parent
LOGPATH = PATH.parent.joinpath("kirby.log")


def setup_logging() -> None:
    """ a helper function to setup logging """

    log = logging.getLogger()

    logging.getLogger("discord").setLevel(logging.INFO)
    logging.getLogger("aiohttp").setLevel(logging.INFO)
    logging.getLogger('discord.http').setLevel(logging.INFO)

    log.setLevel(logging.DEBUG)

    console_handler = logging.StreamHandler(sys.stdout)

    file_handler = logging.FileHandler(
        filename=LOGPATH,
        mode=MODE,
        encoding='utf-8'
        )

    console_handler.setLevel(logging.INFO)
    file_handler.setLevel(logging.INFO)

    console_handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s:%(filename)s] %(message)s")
        )
    file_handler.setFormatter(logging.Formatter(
        "[%(levelname)s] %(asctime)s %(name)s[%(process)d] %(message)s")
        )

    log.addHandler(console_handler)
    log.addHandler(file_handler)
