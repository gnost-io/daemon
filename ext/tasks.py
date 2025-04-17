import os
import datetime

from textwrap import dedent

from discord import errors, File
from discord.utils import format_dt
from discord.ext import commands, tasks

from utils.embeds import base_embed
from utils.paginator import StaticPaginator
from helpers.funcs import generate_invoice

from utils.config import (
    bot_config,
    roles_config,
    channels_config,
    emojis_config,
    invoice_config
    )


class Tasks(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.paginator = StaticPaginator

        self.past_payment_date_check.start()
        self.due_payment_date_check.start()
        self.prior_payment_date_check.start()
        self.daily_database_backup.start()


    @tasks.loop(hours=5)
    async def daily_database_backup(self) -> None:
        """ dumps the database data into a file & sends it to db-logs """

        guild = self.bot.get_guild(bot_config.MAIN_GUILD)
        channel = guild.get_thread(channels_config.DB_LOGS)

        date_time = datetime.datetime.now()
        formatted_date = format_dt(date_time)
        reset_date: datetime.date = await self.bot.db.fetchval(
            """
            SELECT db_backup
            FROM reset_dates
            """)

        if reset_date != date_time.date():
            return

        os.system(bot_config.DUMP_QUERY)

        file = File(f"{os.getcwd()}/kirby.sql")
        await channel.send(f"-# daily database backup ({formatted_date})", file=file)

        new_reset_date = reset_date + datetime.timedelta(days=1)

        await self.bot.db.execute(
            """
            UPDATE reset_dates
            SET db_backup = $1
            """, new_reset_date)


    @tasks.loop(hours=5)
    async def past_payment_date_check(self) -> None:
        """ checks for and archives bots with an `archival_date` due today """

        date_time = datetime.datetime.now()

        guild = self.bot.get_guild(bot_config.MAIN_GUILD)
        archived_role = guild.get_role(roles_config.ARCHIVED)
        prev_client_role = guild.get_role(roles_config.PREV_CLIENT)
        logs_channel = await guild.fetch_channel(channels_config.ACTION_LOGS)

        bots_data = await self.bot.db.fetch(
            """
            SELECT *
            FROM clients_bots
            WHERE is_archived = $1 AND archival_date = $2
            """, False, date_time.date())

        if not bots_data:
            return

        for bot_data in bots_data:
            footer: str = ""

            bot_id: str = bot_data.get("bot_id")
            bot_name: str = bot_data.get("bot_name")
            bot_user_id: int = bot_data.get("bot_user_id")
            client_id: int = bot_data.get("client_user_id")

            bot = guild.get_member(bot_user_id)
            client = guild.get_member(client_id)

            await self.bot.db.execute(
                """
                UPDATE clients_bots
                SET is_archived = $2
                WHERE bot_id = $1
                """, bot_id, True)

            if client:
                await bot.add_roles(archived_role)
                await client.add_roles(prev_client_role)

            archival_embed = base_embed(
                description=f"Your bot **{bot_name}** has been automatically archived since you failed to pay the required fees on time."
                )

            log_embed = base_embed(
                title="auto bot archival",
                description=dedent(
                    f"""
                    -# {bot_config.SEPARATOR} bot: **{bot_name}**
                    -# {bot_config.SEPARATOR} client: **{client.name}**
                    -# {bot_config.SEPARATOR} reason: **failed to pay the fees within 24 hrs**
                    """)
                    )

            if client:
                try:
                    await client.send(embed=archival_embed)
                    footer = "they have been notified in DMs"
                except errors.Forbidden:
                    footer = "I was unable to notify them as their DMs are off"

            log_embed.set_footer(text=footer)
            await logs_channel.send("don't forget to shutdown their bot", embed=log_embed)


    @tasks.loop(hours=5)
    async def prior_payment_date_check(self) -> None:
        """ checks for bots with 5 days prior their payment date """

        guild = self.bot.get_guild(bot_config.MAIN_GUILD)
        channel = guild.get_thread(channels_config.PAYMENT_LOGS)

        client_info: str = ""
        clients: list[str] = []
        count: int = 0

        date_time = datetime.datetime.now()
        reset_date: datetime.date = await self.bot.db.fetchval(
            """
            SELECT db_backup
            FROM reset_dates
            """)

        if reset_date != date_time.date():
            return

        clients_bots_data = await self.bot.db.fetch(
            """
            SELECT *
            FROM clients_bots
            WHERE is_archived = $1
            """, False)

        if not clients_bots_data:
            wrn_embed = base_embed(description=f"-# {emojis_config.WARNING} no bots **found**")
            return await channel.send(embed=wrn_embed)

        prior_bot_payments: tuple = (
            table.get("payment_date") - datetime.timedelta(days=5) 
            != date_time.date() for table in clients_bots_data
            )

        if all(prior_bot_payments):
            wrn_embed = base_embed(
                description=f"-# {emojis_config.WARNING} no bots found with **5 days** till payment date"
                )
            return await channel.send(embed=wrn_embed)

        for owned_bot in clients_bots_data:
            payment_date: datetime.date = owned_bot.get("payment_date")
            early_payment_date = payment_date - datetime.timedelta(days=5)

            if early_payment_date == date_time.date():
                count += 1
                weeks: float = 0

                notice_msg: tuple[str] = (
                    "You are being notified 5 days prior your payment date.",
                    "Please make sure to pay the required fees on time to avoid service interruptions."
                    )

                bot_name: str = owned_bot.get("bot_name")
                payment_plan_id: int = owned_bot.get("payment_plan_id")
                client = await self.bot.fetch_user(owned_bot.get("client_user_id"))

                plan_data = await self.bot.db.fetchrow(
                    """
                    SELECT plan_months, plan_fees
                    FROM payment_plans
                    WHERE plan_id = $1
                    """, payment_plan_id)
                
                months: int = plan_data.get("plan_months")
                monthly_fees: float = plan_data.get("plan_fees")

                months_data: tuple[float, str] = invoice_config.MONTHS_MAPPING.get(months)
                header_msg: str = months_data[1]
                weeks = months_data[0]
                new_date = payment_date + datetime.timedelta(weeks=weeks)

                invoice_id: int = await self.bot.db.fetchval(
                    """
                    INSERT INTO payment_invoices (bot_id)
                    VALUES ($1)
                    RETURNING invoice_id
                    """, owned_bot.get("bot_id"))

                invoice_data: tuple = (
                    str(invoice_id),
                    str(client.id),
                    date_time.date(),
                    f"{header_msg} payment",
                    "$3.99",
                    payment_date,
                    new_date,
                    str(monthly_fees),
                    bot_name,
                    notice_msg
                    )

                invoice_path: str = generate_invoice(invoice_data)
                discord_file = File(invoice_path)

                client_info = f"-# `{count}.` {emojis_config.SUCCESS} {client.mention} -> **{bot_config.CURRENCY}{monthly_fees}** - (`{bot_name}`)"
                clients.append(client_info)

                try:
                    await client.send(
                         f"your payment invoice for **{bot_name}**",
                        file=discord_file
                        )

                except errors.Forbidden:
                    clients.remove(client_info)
                    clients.append(
                        client_info.replace(
                            emojis_config.SUCCESS,
                            emojis_config.ERROR
                            )
                        )

        embed = base_embed(title="bots with 5 days till payment date")

        buttons = self.paginator(
            clients,
            user=self.bot.application.owner,
            base_embed=embed,
            timeout=None
            )

        embeds = buttons.get_page()
        await channel.send(embed=embeds) if count <= 10 else await channel.send(embed=embeds, view=buttons)


    @tasks.loop(hours=5)
    async def due_payment_date_check(self) -> None:
        """ checks for clients with today as their payment date """

        guild = self.bot.get_guild(bot_config.MAIN_GUILD)
        channel = guild.get_thread(channels_config.PAYMENT_LOGS)

        client_info: str = ""
        clients: list[str] = []
        count: int = 0

        date_time = datetime.datetime.now()
        reset_date: datetime.date = await self.bot.db.fetchval(
            """
            SELECT db_backup
            FROM reset_dates
            """)

        if reset_date != date_time.date():
            return

        clients_bots_data = await self.bot.db.fetch(
            """
            SELECT *
            FROM clients_bots
            WHERE is_archived = $1
            """, False)

        if not clients_bots_data:
            wrn_embed = base_embed(description=f"-# {emojis_config.WARNING} no bots **found**")
            return await channel.send(embed=wrn_embed)

        bots_payment: tuple = (
            table.get("payment_date") != date_time.date()
            for table in clients_bots_data
            )

        if all(bots_payment):
            wrn_embed = base_embed(
                description=f"-# {emojis_config.WARNING} no bots found with payment **due today**"
                )
            return await channel.send(embed=wrn_embed)

        for owned_bot in clients_bots_data:
            payment_date: datetime.date = owned_bot.get("payment_date")

            if payment_date == date_time.date():
                count += 1
                weeks: float = 0

                notice_msg: tuple[str] = (
                    "You have 24 hours to pay the required fees before your bot gets automatically archived.",
                    "In the event of having your bot archived, you may still restore it by opening a ticket to pay",
                    "the fees like you normally would."
                    )

                bot_name: str = owned_bot.get("bot_name")
                payment_plan_id: int = owned_bot.get("payment_plan_id")
                client = await self.bot.fetch_user(owned_bot.get("client_user_id"))

                plan_data = await self.bot.db.fetchrow(
                    """
                    SELECT plan_months, plan_fees
                    FROM payment_plans
                    WHERE plan_id = $1
                    """, payment_plan_id)

                months: int = plan_data.get("plan_months")
                monthly_fees: float = plan_data.get("plan_fees")

                months_data: tuple[float, str] = invoice_config.MONTHS_MAPPING.get(months)
                header_msg: str = months_data[1]
                weeks = months_data[0]
                new_date = payment_date + datetime.timedelta(weeks=weeks)

                invoice_id: int = await self.bot.db.fetchval(
                    """
                    INSERT INTO payment_invoices (bot_id)
                    VALUES ($1)
                    RETURNING invoice_id
                    """, owned_bot.get("bot_id"))

                invoice_data: tuple = (
                    str(invoice_id),
                    str(client.id),
                    date_time.date(),
                    f"{header_msg} payment",
                    "$3.99",
                    payment_date,
                    new_date,
                    str(monthly_fees),
                    bot_name,
                    notice_msg
                    )

                invoice_path: str = generate_invoice(invoice_data)
                discord_file = File(invoice_path)

                client_info = f"-# `{count}.` {emojis_config.SUCCESS} {client.mention} -> **{bot_config.CURRENCY}{monthly_fees}** - (`{bot_name}`)"
                clients.append(client_info)

                try:
                    await client.send(
                        f"your payment invoice for **{bot_name}**",
                        file=discord_file
                        )

                except errors.Forbidden:
                    clients.remove(client_info)
                    clients.append(
                        client_info.replace(
                            emojis_config.SUCCESS,
                            emojis_config.ERROR
                            )
                        )

        embed = base_embed(title="bots with payments due today")

        buttons = self.paginator(
            clients,
            user=self.bot.application.owner,
            base_embed=embed,
            timeout=None
            )

        embeds = buttons.get_page()
        await channel.send(embed=embeds) if count <= 10 else await channel.send(embed=embeds, view=buttons)


    @past_payment_date_check.before_loop
    async def before_task(self) -> None:
        await self.bot.wait_until_ready()

    @prior_payment_date_check.before_loop
    async def before_task(self) -> None:
        await self.bot.wait_until_ready()

    @due_payment_date_check.before_loop
    async def before_task(self) -> None:
        await self.bot.wait_until_ready()

    @daily_database_backup.before_loop
    async def before_task(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Tasks(bot))
