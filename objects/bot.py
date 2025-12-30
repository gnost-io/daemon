import os
import logging

import discord
import asyncpg

from colorama import Fore, Style
from discord.ext import commands
from asyncpg.exceptions import DuplicateObjectError

from ext import EXTENSIONS
from ext.help import RubyHelp
from helpers.logs import setup_logging
from utils.config import bot_config, asyncpg_config, owners_config


from helpers.funcs import (
    populate_tables,
    populate_db_backup_date,
    refresh_payment_handlers
    )

# developed & maintained by elias

class Ruby(commands.Bot):
    def __init__(self) -> None:
        """ ruby's bot object """

        self.schema_file = "schema.sql"

        intents: discord.Intents = discord.Intents.default()
        intents.members = True
        intents.presences = True
        intents.message_content = True

        super().__init__(
            activity = discord.CustomActivity(
                name = bot_config.ACTIVITY_MSG
                ),
            command_prefix = commands.when_mentioned_or(
                bot_config.PREFIX
                ),
            owner_ids = {
                owners_config.ELIAS,
                owners_config.ALT,
                owners_config.ALT2
                },
            max_messages = bot_config.MAX_CACHED_MSGS,
            help_command = RubyHelp(),
            case_insensitive = True,
            intents = intents,
                )

    async def setup_hook(self) -> None:
        pool = await asyncpg.create_pool(
            user = asyncpg_config.USER,
            password = asyncpg_config.PASSWRD,
            database = asyncpg_config.DB_NAME,
            host = asyncpg_config.HOST
            )

        self.db = pool

        print("")
        logging.info("√ connected to the database")

        with open(self.schema_file, encoding="UTF-8") as file:
            try:
                await self.db.execute(file.read())
            except DuplicateObjectError:
                pass

        await populate_tables(self)
        await populate_db_backup_date(self)
        pending_views = await refresh_payment_handlers(self)

        for ext in EXTENSIONS:
            await self.load_extension(ext)
            logging.info(f"loaded {Fore.BLUE}{ext}{Style.RESET_ALL}")

        await self.load_extension("jishaku")
        logging.info(f"connected: {Fore.BLUE}{self.user}{Style.RESET_ALL}")
        print("")

        if pending_views:
            for view in pending_views:
                self.add_view(view)


ruby = Ruby()
setup_logging()

os.environ["JISHAKU_NO_UNDERSCORE"] = "True"
os.environ["JISHAKU_FORCE_PAGINATOR"] = "True"
os.environ["JISHAKU_HIDE"] = "True"
os.environ["JISHAKU_NO_DM_TRACEBACK"] = "True"
