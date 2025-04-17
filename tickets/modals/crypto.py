from textwrap import dedent
from datetime import datetime

import asyncio

import discord
import tickets

from utils.embeds import base_embed

from utils.config import (
    bot_config,
    tkt_config,
    emojis_config
    )

from helpers.ticket_funcs import (
    update_payment_date,
    process_btc_token,
    process_ltc_token,
    process_erc20_tokens,
    process_trc20_usdt_token
    )

# to rewrite/update

date_today = datetime.today().strftime("%m/%d/%Y")


class CryptoPaymentModal(discord.ui.Modal, title="crypto payment"):
    bot_name = discord.ui.TextInput(
        label="the bot you're paying for",
        placeholder="ex: kirby",
        style=discord.TextStyle.short,
        min_length=2,
        max_length=30,
        required=True
        )

    amount = discord.ui.TextInput(
        label="the amount you're sending in USD",
        placeholder="ex: 3",
        style=discord.TextStyle.short,
        min_length=2,
        max_length=30
        )

    currency_name = discord.ui.TextInput(
        label="currency name",
        placeholder=dedent(
            """
            btc, eth, ltc, trc20-usdt, & erc20-usdt are supported
            """),
        style=discord.TextStyle.short,
        min_length=3,
        required=True
        )

    transaction_id = discord.ui.TextInput(
        label="transaction ID",
        placeholder="self explanatory",
        style=discord.TextStyle.short,
        min_length=20,
        required=True
        )


    async def on_submit(self, interaction: discord.Interaction) -> None:
        view = tickets.select_menus.PaymentMethodsView()

        for child in view.children:
            child.disabled = True

        blockchain_urls: dict = {
            "btc": "https://blockchair.com/bitcoin/transaction/",
            "ltc": "https://blockchair.com/litecoin/transaction/",
            "eth": "https://etherscan.io/tx/",
            "erc20-usdt": "https://etherscan.io/tx/",
            "trc20-usdt": "https://tronscan.org/#/transaction/"
            }

        currency_name = self.currency_name.value.lower().strip()
        tr_url: str = f"{blockchain_urls.get(currency_name)}{self.transaction_id.value.strip()}"

        currencies: dict = {
            "bitcoin": process_btc_token,
            "btc": process_btc_token,
            "ethereum": process_erc20_tokens,
            "eth": process_erc20_tokens,
            "ether": process_erc20_tokens,
            "litecoin": process_ltc_token,
            "ltc": process_ltc_token,
            "erc20-usdt": process_erc20_tokens,
            "erc20-tether": process_erc20_tokens,
            "trc20-usdt": process_trc20_usdt_token,
            "trc20-tether": process_trc20_usdt_token
            }

        client_bot_data = await interaction.client.db.fetch(
            """
            SELECT bot_id
            FROM clients_bots
            WHERE client_user_id = $1 AND bot_name = $2
            """, interaction.user.id, self.bot_name.value)


        if not client_bot_data:
            wrn_embed = base_embed(
                description=f"{emojis_config.WARNING} you don't own a bot named **{self.bot_name.value}**"
                )
            return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)


        bot_id: int = client_bot_data[0].get("bot_id")

        transaction_data = await interaction.client.db.fetch(
            """
            SELECT transaction_id
            FROM bot_transactions
            WHERE bot_id = $1 AND transaction_url = $2
            """, bot_id, tr_url)


        if transaction_data:
            wrn_embed = base_embed(
                description=f"{emojis_config.WARNING} this transaction **already exists**"
                )
            return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)


        if currency_name not in currencies.keys():
            await interaction.response.defer()
            wrn_embed = base_embed(
                description="**invalid currency..** please choose from `btc`, `ltc`, `eth`, `erc20-usdt`, `trc20-usdt`"
                )
            return await interaction.followup.send(embed=wrn_embed, ephemeral=True)


        if tkt_config.TKT_NAMES[0] in interaction.channel.name:
            await interaction.response.defer()
            returned_values = await currencies[currency_name](self.transaction_id.value)


            if isinstance(returned_values, str):
                wrn_embed = base_embed(description="invalid **transaction ID**")
                return await interaction.followup.send(embed=wrn_embed, ephemeral=True)


            token: str = returned_values[0]
            url: str = returned_values[1]
            emoji: str = returned_values[2]
            clr: int = returned_values[3]
            confirmed: str = returned_values[4]

            try:
                usd_amount: str = f"(`{bot_config.CURRENCY}{returned_values[6]}`)"
            except IndexError:
                usd_amount = ""

            try:
                amount_details: str = f"{bot_config.SEPARATOR} amount: **{returned_values[5]}**"
            except IndexError:
                amount_details = ""

            payment_info_embed = base_embed(
                description=f"{emojis_config.LOADING} **processing {currency_name} transaction..** this may take a moment"
                )
            processing_msg = await interaction.followup.send(embed=payment_info_embed)
            await interaction.followup.edit_message(interaction.message.id, view=view)

            await asyncio.sleep(5)

            await interaction.client.db.execute(
                """
                INSERT INTO bot_transactions (
                    bot_id,
                    transaction_author_id,
                    transaction_type,
                    transaction_date,
                    transaction_amount,
                    transaction_url,
                    transaction_note
                    )
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                """,
                bot_id, interaction.user.id, currency_name,
                date_today, round(float(self.amount.value), 2), tr_url, "original order"
                )

            if returned_values[4] == "yes":
                processed_embed = base_embed(
                    title=f"{emoji} {token} transaction",
                    url=url,
                    colour=clr,
                    description=dedent(
                        f"""
                        {amount_details} {usd_amount}
                        {bot_config.SEPARATOR} confirmed: **{confirmed}**
                        {bot_config.SEPARATOR} bot name: **{self.bot_name.value}**
                        """),
                        )

                await interaction.followup.edit_message(
                    processing_msg.id,
                    embed=processed_embed,
                    view=tr_url
                    )



        if tkt_config.TKT_NAMES[1] in interaction.channel.name:
            await interaction.response.defer()
            returned_values = await currencies[currency_name](self.transaction_id.value)


            if isinstance(returned_values, str):
                wrn_embed = base_embed(description="invalid **transaction ID**")
                return await interaction.followup.send(embed=wrn_embed, ephemeral=True)


            token: str = returned_values[0]
            url: str = returned_values[1]
            emoji: str = returned_values[2]
            clr: int = returned_values[3]
            confirmed: str = returned_values[4]

            try:
                usd_amount: str = f"(`{bot_config.CURRENCY}{returned_values[6]}`)"
            except IndexError:
                usd_amount = ""

            try:
                amount_details: str = f"{bot_config.SEPARATOR} amount: **{returned_values[5]}**"
            except IndexError:
                amount_details = ""

            payment_info_embed = base_embed(
                description=f"{emojis_config.LOADING} **processing {currency_name} transaction..** this may take a moment"
                )
            processing_msg = await interaction.followup.send(embed=payment_info_embed)
            await interaction.followup.edit_message(interaction.message.id, view=view)

            await asyncio.sleep(5)

            await interaction.client.db.execute(
                """
                INSERT INTO bot_transactions (
                    bot_id,
                    transaction_author_id,
                    transaction_type,
                    transaction_date,
                    transaction_amount,
                    transaction_url,
                    transaction_note
                    )
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                """,
                bot_id, interaction.user.id, currency_name,
                date_today, round(float(self.amount.value), 2), tr_url, "changes"
                )

            if returned_values[4] == "yes":
                processed_embed = base_embed(
                    title=f"{emoji} {token} transaction",
                    url=url,
                    colour=clr,
                    description=dedent(
                        f"""
                        {amount_details} {usd_amount}
                        {bot_config.SEPARATOR} confirmed: **{confirmed}**
                        {bot_config.SEPARATOR} bot name: **{self.bot_name.value}**
                        """),
                        )

                await interaction.followup.edit_message(
                    processing_msg.id,
                    embed=processed_embed,
                    view=tr_url
                    )
 


        if tkt_config.TKT_NAMES[3] in interaction.channel.name:
            await interaction.response.defer()
            returned_values = await currencies[currency_name](self.transaction_id.value)


            if isinstance(returned_values, str):
                wrn_embed = base_embed(description="invalid **transaction ID**")
                return await interaction.followup.send(embed=wrn_embed, ephemeral=True)


            token: str = returned_values[0]
            url: str = returned_values[1]
            emoji: str = returned_values[2]
            clr: int = returned_values[3]
            confirmed: str = returned_values[4]

            try:
                usd_amount: str = f"(`{bot_config.CURRENCY}{returned_values[6]}`)"
            except IndexError:
                usd_amount = ""

            try:
                amount_details: str = f"{bot_config.SEPARATOR} amount: **{returned_values[5]}**"
            except IndexError:
                amount_details = ""


            bot_payment_data = await interaction.client.db.fetch(
                """
                SELECT payment_date
                FROM clients_bots
                WHERE bot_id = $1
                """, bot_id)

            payment_date = bot_payment_data[0].get("payment_date")
            payment_date = datetime.strptime(payment_date, "%m/%d/%Y")
            payment_date = payment_date.strftime("%b %d")


            next_date = await update_payment_date(interaction, self.bot_name.value)
            not_owner_msg: str = f"you don't own a bot named **{self.bot_name.value}**"


            if next_date == not_owner_msg:
                wrn_embed = base_embed(description=not_owner_msg)
                return await interaction.followup.send(embed=wrn_embed, ephemeral=True)

            tr_note = f"{payment_date} - {next_date.strftime('%b %d')} fees"

            payment_info_embed = base_embed(
                description=f"{emojis_config.LOADING} **processing {currency_name} transaction..** this may take a moment"
                )
            processing_msg = await interaction.followup.send(embed=payment_info_embed)
            await interaction.followup.edit_message(interaction.message.id, view=view)

            await asyncio.sleep(5)

            await interaction.client.db.execute(
                """
                INSERT INTO bot_transactions (
                    bot_id,
                    transaction_author_id,
                    transaction_type,
                    transaction_date,
                    transaction_amount,
                    transaction_url,
                    transaction_note
                    )
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                """,
                bot_id, interaction.user.id, currency_name,
                date_today, round(float(self.amount.value), 2), tr_url, tr_note.lower()
                )

            if returned_values[4] == "yes":
                processed_embed = base_embed(
                    title=f"{emoji} {token} transaction",
                    url=url,
                    colour=clr,
                    description=dedent(
                        f"""
                        {amount_details} {usd_amount}
                        {bot_config.SEPARATOR} confirmed: **{confirmed}**
                        {bot_config.SEPARATOR} bot name: **{self.bot_name.value}**
                        {bot_config.SEPARATOR} next payment date: **{next_date.strftime('%B %d, %Y')}**
                        """),
                        )

                await interaction.followup.edit_message(
                    processing_msg.id,
                    embed=processed_embed,
                    view=tr_url
                    )
