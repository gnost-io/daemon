from typing import Union

from discord import Message
from discord.ext import commands

from utils.config import (
    bot_config,
    cooldown_config,
    roles_config
    )


class SomethingFailed(commands.CheckFailure):
    pass


class CustomCooldown:
    """ custom cooldown to make the bot owner immune """
    def __init__(self, rate: float, per: float) -> None:
        self.rate = rate
        self.per = per

    def __call__(self, message: Message) -> Union[commands.Cooldown, None]:
        if message.author.id in cooldown_config.IMMUNE_USERS:
            return None
        return commands.Cooldown(self.rate, self.per)


def is_client_or_dev():
    """ checks if the author is a client or the dev """
    async def predicate(ctx: commands.Context) -> bool:
        roles: list = [
            roles_config.DEV,
            roles_config.CLIENT,
            roles_config.PREV_CLIENT
            ]

        guild = ctx.bot.get_guild(bot_config.MAIN_GUILD)
        member = guild.get_member(ctx.author.id)

        if member and any(member.get_role(r) for r in roles):
            return True
        raise SomethingFailed("you are not a **client** or the **dev**")

    return commands.check(predicate)
