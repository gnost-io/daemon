import re
from typing import Any, Optional
from datetime import date, datetime

from discord import Member
from discord.ext import commands

from utils.embeds import base_embed
from utils.paginator import StaticPaginator

from views.select_menus.client_actions import (
    ClientActionsView
    )

from utils.checks import (
    is_client_or_dev,
    CustomCooldown,
    SomethingFailed
    )

from utils.config import (
    bot_config,
    cooldown_config,
    tkt_config,
    owners_config,
    roles_config,
    emojis_config
    )


class AutoPayment(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.paginator = StaticPaginator

        self.transactions_types: dict = {
            "cashapp": emojis_config.CASHAPP,
            "paypal": emojis_config.PAYPAL,
            "nitro": emojis_config.NITRO,
            "robux": emojis_config.ROBUX,
            "btc": emojis_config.BTC,
            "eth": emojis_config.BTC,
            "ltc": emojis_config.LTC,
            "usdt": emojis_config.USDT
            }

        self.archive_options: dict = {
            "yes": True, "ye": True, "y": True, "true": True,
            "no": False, "n": False, "false": False
            }


    @commands.hybrid_group(
        invoke_without_command=True
        )
    @commands.is_owner()
    async def bots(self, ctx: commands.Context) -> Any:
        """ a group command to ease the management of clients' bots """

        if not ctx.invoked_subcommand:
            await ctx.send_help(ctx.command)


    @commands.command()
    @is_client_or_dev()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def myinfo(self, ctx: commands.Context) -> None:
        """ shows info about your owned bots and websites """

        owned_bots: str = ""
        # owned_webs: str = ""

        client = ctx.author
        view = ClientActionsView(ctx.author.id)

        clients_bots_data = await self.bot.db.fetch(
            """
            SELECT *
            FROM clients_bots
            WHERE client_user_id = $1
            """, client.id)

        if not clients_bots_data:
            raise SomethingFailed(f"{client.mention} is not a **client**")

        embed = base_embed()
        embed.set_thumbnail(url=client.display_avatar)
        embed.set_author(name=client.name, icon_url=client.display_avatar)

        if clients_bots_data:
            for owned_bot in clients_bots_data:
                bot_name = owned_bot.get("bot_name")
                payment_date = owned_bot.get("payment_date")
                payment_plan_id = owned_bot.get("payment_plan_id")

                plan_data = await self.bot.db.fetchrow(
                    """ 
                    SELECT plan_fees, plan_months
                    FROM payment_plans
                    WHERE plan_id = $1
                    """, payment_plan_id)

                fees = plan_data.get("plan_fees")
                months = f"`({plan_data.get('plan_months')} mo)`"
                status = "`(archived)`" if owned_bot.get("is_archived") else ""

                owned_bots += f"\n-# > `{bot_name}` -> **{bot_config.CURRENCY}{fees}** - __{payment_date.strftime('%b %d, %Y')}__ {months} {status}"
            embed.add_field(name="owned bots", value=owned_bots, inline=False)

        if client == ctx.author:
            view.message = await ctx.send(embed=embed, view=view)
            return

        await ctx.send(embed=embed)


    @commands.command(usage="mytrs <botname>")
    @is_client_or_dev()
    @commands.dm_only()
    @commands.dynamic_cooldown(
        CustomCooldown(2, 60),
        type=commands.BucketType.user
        )
    async def mytrs(self, ctx: commands.Context, *, attrs: str) -> None:
        """
        displays all the transactions done for a bot of yours

        Parameters
        ----------
        bot_name: `str`
            the bot to display the transactions of
        """

        dev_mode: bool = False
        user_flag: str = "--u"

        count: int = 0
        trs_total: float = 0
        transactions: list = []
        transaction_info: str = ""

        atrrs_list: list[str] = re.split(user_flag, attrs)

        client_id: int = ctx.author.id
        bot_name: str = atrrs_list[0].strip().lower()
        elias = self.bot.get_user(owners_config.ELIAS)

        if ctx.author.id == elias.id and user_flag in attrs:
            dev_mode = True
            client_id = int(atrrs_list[-1].strip())

        bot_data = await self.bot.db.fetchrow(
            """
            SELECT bot_id
            FROM clients_bots
            WHERE client_user_id = $1 AND bot_name = $2
            """, client_id, bot_name)

        if not bot_data:
            raise SomethingFailed(f"you don't own the bot **{bot_name}**")

        bot_id: int = bot_data.get("bot_id")

        bot_transactions_data = await self.bot.db.fetch(
            """
            SELECT *
            FROM bot_transactions
            WHERE bot_id = $1
            ORDER BY transaction_date DESC
            """, bot_id)

        if not bot_transactions_data:
            raise SomethingFailed("no logged transactions **found** for that bot")

        for count, table in enumerate(bot_transactions_data, start=1):
            tr_type: str = await self.bot.db.fetchval(
                """ 
                SELECT type_name
                FROM transaction_types
                WHERE type_id = $1
                """, table.get("transaction_type_id"))

            tr_type_emoji: str = self.transactions_types.get(tr_type)

            tr_url: str = table.get("transaction_url")
            tr_note: str = table.get("transaction_note")
            tr_amount: float = table.get("transaction_amount")
            tr_date = table.get("transaction_date")

            dt_tr_date = datetime(
                tr_date.year,
                tr_date.month,
                tr_date.day
                )

            transaction_info = f"-# > {tr_type_emoji} [`{tr_note}`]({tr_url}) -> **${tr_amount}** - (__{dt_tr_date.strftime('%B %d, %Y')}__)"
            transactions.append(transaction_info)

            num_of_trs: int = f"{len(transactions)} transaction" if len(transactions) == 1 else f"{len(transactions)} transactions"
            trs_total += float(tr_amount)

        embed = base_embed(title=f"{bot_name}'s transaction list")
        embed.set_footer(text=f"{num_of_trs} ({trs_total} usd)")

        buttons = self.paginator(
            transactions,
            user=ctx.author,
            base_embed=embed
            )

        embeds = buttons.get_page()

        if count <= 10:
            if dev_mode:
                buttons.message = await elias.send(embed=embeds)
            else:
                buttons.message = await ctx.author.send(embed=embeds)
        else:
            if dev_mode:
                buttons.message = await elias.send(embed=embeds, view=buttons)
            else:
                buttons.message = await ctx.author.send(embed=embeds, view=buttons)


    @bots.command(
        name="show",    
        aliases=["list"]
        )
    @commands.is_owner()
    async def show_bots(self, ctx: commands.Context) -> None:
        """ lists all the custom bots found in the database """

        count: int = 0
        clients: list = []
        client_info: str = ""

        bots_data = await self.bot.db.fetch(
            """
            SELECT *
            FROM clients_bots
            ORDER BY is_archived
            """)

        if not bots_data:
            raise SomethingFailed("no bots **found** for any clients")

        for count, bot_data in enumerate(bots_data, start=1):
            bot_name = bot_data.get("bot_name")
            client_id: int = bot_data.get("client_user_id")
            payment_plan_id: int = bot_data.get("payment_plan_id")

            payment_date = bot_data.get("payment_date")
            is_archived: bool = bot_data.get("is_archived")
            archived: str = "`(ar)`" if is_archived else ""

            fees: float = await self.bot.db.fetchval(
                """ 
                SELECT plan_fees
                FROM payment_plans
                WHERE plan_id = $1
                """, payment_plan_id)

            dt_payment_date = datetime(
                payment_date.year,
                payment_date.month,
                payment_date.day
                )

            client_info = f"-# > `{count}.` **{bot_name}** (<@{client_id}>) - `${fees}` on __{dt_payment_date.strftime('%b %d, %Y')}__ {archived}"
            clients.append(client_info)

        embed = base_embed(title="custom bots")

        buttons = self.paginator(
            clients,
            user=ctx.author,
            base_embed=embed
            )

        embeds = buttons.get_page()
        buttons.message = await ctx.send(embed=embeds) if count <= 10 else await ctx.send(embed=embeds, view=buttons)


    @bots.command(name="add")
    @commands.is_owner()
    async def add_bot(
        self, ctx: commands.Context,
        client: Member,
        bot_name: str,
        bot_user_id: str,
        payment_date: str,
        plan_months: int, 
        archived: Optional[str]
        ) -> None:
        """
        adds a bot payment for a client

        Parameters
        ----------
        client: `discord.Member`
            the client to add the payment for

        bot_name: `str`
            the name of the bot to pay the fees of

        bot_user_id: `str`
            the user ID of the bot to add

        payment_date: `str`
            the next payment date of the bot

        plan_months: `int`
            the number of months to add to the payment date after every successful payment

        archived: `Optional[str]`
            whether to archive the bot or not (defaults to false)
        """

        bot_name = bot_name.lower()
        archived = archived.lower() if archived else "no"
        payment_date = payment_date.split("/")

        client_bot_data = await self.bot.db.fetch(
            """
            SELECT client_user_id, bot_name
            FROM clients_bots
            WHERE client_user_id = $1 AND bot_name = $2
            """, client.id, bot_name)

        if client_bot_data:
            raise SomethingFailed(f"already owns a bot named **{bot_name}**")

        payment_plan_id = await self.bot.db.fetchval(
            """ 
            SELECT plan_id
            FROM payment_plans
            WHERE plan_months = $1 AND plan_type = $2
            """, plan_months, "bot")

        payment_date_obj = date(
            int(payment_date[2]),
            int(payment_date[0]),
            int(payment_date[1])
            )

        await self.bot.db.execute(
            """
            INSERT INTO clients_bots (
                bot_name,
                bot_user_id,
                client_user_id,
                payment_date,
                payment_plan_id,
                is_archived
                )
            VALUES ($1, $2, $3, $4, $5, $6)
            """,
            bot_name, int(bot_user_id), client.id, payment_date_obj,
            payment_plan_id, self.archive_options.get(archived))

        embed = base_embed(
            description=f"-# {emojis_config.SUCCESS} added the bot **{bot_name}** to {client.mention}'s payment list"
            )
        await ctx.send(embed=embed)


    @bots.command(
        name="archive",
        aliases=["ar"]
        )
    @commands.is_owner()
    async def archive_bot(
        self, ctx: commands.Context,
        client: Member,
        bot_name: str
        ) -> None:
        """
        archives a client's bot

        Parameters
        ----------
        client: `discord.Member`
            the client to archive the bot of

        bot_name: `str`
            the name of the bot to archive
        """

        bot_name = bot_name.lower()
        prev_client_role = ctx.guild.get_role(roles_config.PREV_CLIENT)
        archived_role = ctx.guild.get_role(roles_config.ARCHIVED)

        clients_data = await self.bot.db.fetch(
            """
            SELECT client_user_id
            FROM clients_bots
            """)

        clients_ids = [c.get("client_user_id") for c in clients_data]

        client_bot_data = await self.bot.db.fetchrow(
            """
            SELECT bot_id, bot_user_id, is_archived
            FROM clients_bots
            WHERE client_user_id = $1 AND bot_name = $2
            """, client.id, bot_name)

        if client.id not in clients_ids:
            raise SomethingFailed(f"{client.mention} is not a **client**")

        if not client_bot_data:
            raise SomethingFailed(f"{client.mention} doesn't own a bot named **{bot_name}**")

        bot_id: int = client_bot_data.get("bot_id")
        bot_user_id: int = client_bot_data.get("bot_user_id")
        is_archived: bool = client_bot_data.get("is_archived")

        bot = ctx.guild.get_member(bot_user_id)

        if is_archived:
            await self.bot.db.execute(
                """
                UPDATE clients_bots
                SET is_archived = $2
                WHERE bot_id = $1
                """, bot_id, False)

            await bot.remove_roles(archived_role)

            embed = base_embed(
                description=f"-# {emojis_config.SUCCESS} unarchived the bot **{bot_name}** from {client.mention}'s payment list"
                )
            return await ctx.send(embed=embed)

        await self.bot.db.execute(
            """
            UPDATE clients_bots
            SET is_archived = $2
            WHERE bot_id = $1
            """, bot_id, True)

        await bot.add_roles(archived_role)
        await client.add_roles(prev_client_role)

        embed = base_embed(
            description=f"-# {emojis_config.SUCCESS} archived the bot **{bot_name}** from {client.mention}'s payment list"
            )
        await ctx.send(embed=embed)


    @bots.command(
        name="update",
        aliases=["upd", "change", "modify"]
        )
    @commands.is_owner()
    async def update_bot(
        self, ctx: commands.Context,
        client: Member,
        bot_name: str,
        new_bot_name: Optional[str] = None,
        bot_user_id: Optional[str] = None,
        client_user_id: Optional[str] = None,
        payment_date: Optional[str] = None,
        plan_months: Optional[int] = None
        ) -> None:
        """
        updates a client's bot info

        Parameters
        ----------
        client: `discord.Member`
            the client who owns the bot

        bot_name: `str`
            the name of the bot to update the info of

        new_bot_name: `Optional[str] = None`
            the new name for the client's bot, if provided

        bot_user_id: `Optional[str] = None`
            the new user ID of the bot, if provided
            
        client_user_id: `Optional[str] = None`
            the new user ID of the client, if provided
            
        payment_date: `Optional[str] = None`
            the new next payment date for the client's bot, if provided

        plan_months: `Optional[int] = None`
            the new number of months for the client's bot, if provided
        """

        monthly_plans = tkt_config.MONTHLY_PLANS
        valid_plans: str = ", ".join(f"`{m}`" for m in monthly_plans)

        bot_name = bot_name.lower()
        new_bot_name = new_bot_name.lower() if new_bot_name else None
        payment_date = payment_date.split("/") if payment_date else None

        if plan_months and plan_months not in monthly_plans:
            raise SomethingFailed(f"**invalid plan..** choose from {valid_plans} months")

        client_bot_data = await self.bot.db.fetchrow(
            """
            SELECT client_user_id
            FROM clients_bots
            WHERE client_user_id = $1 AND bot_name = $2
            """, client.id, bot_name)

        if not client_bot_data:
            raise SomethingFailed(f"{client.mention} does not own the bot **{bot_name}**")

        payment_plan_id: int = await self.bot.db.fetchval(
            """ 
            SELECT plan_id
            FROm payment_plans
            WHERE plan_months = $1 AND plan_type = $2
            """, plan_months, "bot")

        payment_date_obj = date(
            int(payment_date[2]),
            int(payment_date[0]),
            int(payment_date[1])
            ) if payment_date else None

        params: dict = {
            "bot_name": new_bot_name,
            "bot_user_id": bot_user_id,
            "client_user_id": client_user_id,
            "payment_date": payment_date_obj,
            "payment_plan_id": payment_plan_id
            }

        for param in params.items():
            if param[1]:
                await self.bot.db.execute(
                    f"""
                    UPDATE clients_bots
                    SET {param[0]} = $3
                    WHERE client_user_id = $1 AND bot_name = $2
                    """, client.id, bot_name, param[1])

        embed = base_embed(
            description=f"-# {emojis_config.SUCCESS} updated **{bot_name}'s info** for {client.mention}"
            )
        await ctx.send(embed=embed)


    @bots.command(name="tradd")
    @commands.is_owner()
    async def add_bot_transaction(
        self, ctx: commands.Context,
        client: Member,
        bot_name: str,
        transaction_type: str,
        transaction_date: str,
        transaction_amount: float,
        transaction_url: str,
        transaction_note: str,
        ) -> None:
        """
        adds a transaction for a client's bot

        Parameters
        ----------
        client: `discord.Member`
            the client to add the transaction for

        bot_name: `str`
            the bot name to add the transaction for

        transaction_type: `str`
            the transaction type (cashapp, crypto, etc)

        transaction_date: `str`
            the transaction date

        transaction_amount: `float`
            the transaction amount 

        transaction_url: `str`
            the transaction URL

        transaction_note: `str`
            the transaction note
        """

        bot_name = bot_name.lower()
        transaction_type = transaction_type.lower()
        transaction_url = transaction_url.lower()
        transaction_note = transaction_note.lower()
        tr_date = transaction_date.split("/")

        tr_types_data = await self.bot.db.fetch(
            """ 
            SELECT type_name
            FROM transaction_types
            """)

        tr_types: list = [t.get("type_name") for t in tr_types_data]

        bot_id: int = await self.bot.db.fetchval(
            """
            SELECT bot_id
            FROM clients_bots
            WHERE client_user_id = $1 AND bot_name = $2
            """, client.id, bot_name)

        if not bot_id:
            raise SomethingFailed(f"{client.mention} does not own the bot **{bot_name}**")

        if transaction_type not in tr_types:
            raise SomethingFailed(f"**invalid type**.. choose from {', '.join(f'`{t}`' for t in tr_types)}")

        transaction_type_id = await self.bot.db.fetchval(
            """ 
            SELECT type_id
            FROM transaction_types
            WHERE type_name = $1
            """, transaction_type)

        transaction_data = await self.bot.db.fetch(
            """
            SELECT *
            FROM bot_transactions
            WHERE bot_id = $1 AND transaction_url = $2
            """, bot_id, transaction_url)

        if transaction_data:
            raise SomethingFailed("a transaction with the same **URL** already exists")

        tr_date_obj = date(
            int(tr_date[2]),
            int(tr_date[0]),
            int(tr_date[1])
            )

        await self.bot.db.execute(
            """
            INSERT INTO bot_transactions (
                bot_id,
                transaction_author_id,
                transaction_type_id,
                transaction_date,
                transaction_amount,
                transaction_url,
                transaction_note
                )
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            """, bot_id, client.id, transaction_type_id, tr_date_obj,
            transaction_amount, transaction_url, transaction_note)

        embed = base_embed(
            description=f"-# {emojis_config.SUCCESS} added the transaction to **{bot_name}'s** transaction list"
            )
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AutoPayment(bot))
