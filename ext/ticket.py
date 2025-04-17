from textwrap import dedent
from typing import Optional

import datetime

from discord.ext import commands
from discord import Thread, errors
from discord.utils import format_dt

import tickets

from utils.embeds import base_embed
from utils.checks import SomethingFailed

from utils.config import (
    bot_config,
    channels_config,
    links_config,
    emojis_config
    )


class Ticket(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot


    @commands.group(
        invoke_without_command=True,
        hidden=True,
        aliases=["tkt"]
        )
    @commands.is_owner()
    async def ticket(self, ctx: commands.Context) -> None:
        """ ticket module """

        if ctx.invoked_subcommand:
            await ctx.send_help(ctx.command)


    @ticket.command(hidden=True)
    @commands.is_owner()
    async def close(
        self, ctx: commands.Context,
        thread: Thread,
        *, reason: Optional[str] = "N/A"
        ) -> None:
        """
        archives and locks a ticket

        Parameters
        ----------
        thread: `discord.Thread`
            the thread to archive & lock

        reason: `Optional[str]`
            the reason for closing the thread (defaults to `N/A`)
        """

        creation_date = format_dt(thread.created_at)

        if thread.category.id != channels_config.TICKET_CATEGORY:
            raise SomethingFailed(f"{thread.jump_url} is not a **ticket channel**")

        if thread.locked and thread.archived:
            raise SomethingFailed(f"{thread.jump_url} is already a **closed**")

        thread_owner_id: int = await self.bot.db.fetchval(
            """ 
            SELECT member_id
            FROM tickets
            WHERE thread_id = $1
            """, thread.id)

        thread_owner = ctx.guild.get_member(thread_owner_id)

        embed = base_embed(description=f"{emojis_config.SUCCESS} {thread.jump_url} has been **closed**")

        close_embed = base_embed(
            description=dedent(
                f"""
                -# {bot_config.SEPARATOR} date opened: {creation_date}
                -# {bot_config.SEPARATOR} ticket name: **{thread.name}**
                -# {bot_config.SEPARATOR} reason: **{reason}**
                """)
                )

        close_embed.set_author(name="ticket closed", icon_url=self.bot.user.display_avatar)
        close_embed.set_footer(text="feel free to re-open one if you weren't satisfied")

        await ctx.send(embed=embed)
        await thread.edit(archived=True, locked=True, reason=reason)

        await self.bot.db.execute(
            """ 
            DELETE FROM tickets
            WHERE thread_id = $1
            """, thread.id)

        try:
            await thread_owner.send(embed=close_embed)
            await thread.remove_user(thread_owner)

        except errors.Forbidden:
            pass

        except errors.HTTPException:
            pass


    @ticket.command(hidden=True)
    @commands.is_owner()
    async def setup(self, ctx: commands.Context) -> None:
        """ sets up the ticket system """

        channel = ctx.guild.get_channel(channels_config.TICKETS)

        ticket_embed = base_embed(
            timestamp=datetime.datetime.now(),
            description=dedent(
                f"""
                -# Be sure to read the **[docs]({links_config.DOCS_LINK})** below carefully before opening any tickets. 
                -# Those docs contain the faq, payment plans, and other important info
                """)
                )

        ticket_embed.set_author(name="ticket system", icon_url=self.bot.user.display_avatar)
        ticket_embed.set_footer(text=f"developer: {self.bot.application.owner.name}")

        await channel.send(embed=ticket_embed, view=tickets.select_menus.TicketsOptionsView())
        await channel.send(
            dedent(
                f"""
                -# {bot_config.SEPARATOR} docs: <{links_config.DOCS_LINK}>
                -# {bot_config.SEPARATOR} perm invite: <{links_config.BOTS_INVITE}>
                """),
            view=tickets.buttons.MainInfo(),
            suppress_embeds=True
            )

        await ctx.message.add_reaction(emojis_config.SUCCESS)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Ticket(bot))
