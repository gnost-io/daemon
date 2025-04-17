from textwrap import dedent
from datetime import datetime

import tickets
from discord import ui, Interaction, TextStyle

from utils.embeds import base_embed

from helpers.ticket_funcs import (
    update_payment_date,
    process_web_receipt,
    log_transaction
    )

from utils.config import (
    TicketOption,
    bot_config,
    tkt_config,
    emojis_config,
    hexcodes_config
    )


class Payment(ui.Modal, title="cashapp payment"):
    bot_name = ui.TextInput(
        label="name of the bot you're paying for",
        placeholder="ex: kirby",
        style=TextStyle.short,
        min_length=2,
        max_length=80
        )

    web_receipt = ui.TextInput(
        label="web receipt link",
        placeholder="ex: https://cash.app/payments/...",
        style=TextStyle.short,
        min_length=20
        )

    async def on_submit(self, interaction: Interaction) -> None:
        view_id: int = await interaction.client.db.fetchval(
            """ 
            SELECT view_id
            FROM tickets
            WHERE thread_id = $1
            """, interaction.channel_id)

        view = tickets.select_menus.PaymentMethodsView(view_id)

        bot_name = self.bot_name.value.lower()
        web_receipt_url = self.web_receipt.value.replace("?utm_source=activity-item", "")

        bot_order: TicketOption = tkt_config.TKT_OPTIONS.get("bot_order")
        bot_changes: TicketOption = tkt_config.TKT_OPTIONS.get("bot_changes")
        fees: TicketOption = tkt_config.TKT_OPTIONS.get("fees")

        for child in view.children:
            child.disabled = True

        transaction_type_id = await interaction.client.db.fetchval(
            """ 
            SELECT type_id
            FROM transaction_types
            WHERE type_name = $1
            """, "cashapp")

        client_bot_data = await interaction.client.db.fetchrow(
            """
            SELECT bot_id
            FROM clients_bots
            WHERE client_user_id = $1 AND bot_name = $2
            """, interaction.user.id, bot_name)

        if not client_bot_data:
            wrn_embed = base_embed(
                description=f"-# {emojis_config.WARNING} you don't own the bot **{bot_name}**"
                )
            return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)

        if bot_order.ticket_name in interaction.channel.name:
            await interaction.response.defer()
            returned_values = await process_web_receipt(web_receipt_url)

            if isinstance(returned_values, str):
                wrn_embed = base_embed(
                    description=f"-# {emojis_config.WARNING} invalid web receipt **URL**"
                    )
                return await interaction.followup.send(embed=wrn_embed, ephemeral=True)

            tr_amount: str = returned_values[0]
            tr_source: str = returned_values[1]
            tr_date: str = returned_values[2]
            bot_id: int = client_bot_data.get("bot_id")

            payment_info_embed = base_embed(
                title=f"{emojis_config.CASHAPP} cashapp transaction",
                url=web_receipt_url,
                colour=hexcodes_config.CASHAPP,
                description=f"-# the transaction has been logged for your bot **{bot_name}**"
                )
            payment_info_embed.set_footer(
                text=f"amount: ${tr_amount} | source: {tr_source}",
                )

            await interaction.channel.send(embed=payment_info_embed)
            await interaction.followup.edit_message(interaction.message.id, view=view)

            await log_transaction(
                interaction, bot_id, transaction_type_id, tr_date,
                float(tr_amount), web_receipt_url, "original order"
                )


        if bot_changes.ticket_name in interaction.channel.name:
            await interaction.response.defer()
            returned_values = await process_web_receipt(web_receipt_url)

            if isinstance(returned_values, str):
                wrn_embed = base_embed(
                    description=f"-# {emojis_config.WARNING} invalid web receipt **URL**"
                    )
                return await interaction.followup.send(embed=wrn_embed, ephemeral=True)

            tr_amount: str = returned_values[0]
            tr_source: str = returned_values[1]
            tr_date: str = returned_values[2]
            bot_id: int = client_bot_data.get("bot_id")

            payment_info_embed = base_embed(
                title=f"{emojis_config.CASHAPP} cashapp transaction",
                url=web_receipt_url,
                colour=hexcodes_config.CASHAPP,
                description=f"-# the transaction has been logged for your bot **{bot_name}**"
                )
            payment_info_embed.set_footer(
                text=f"amount: ${tr_amount} | source: {tr_source}",
                )

            await interaction.channel.send(embed=payment_info_embed)
            await interaction.followup.edit_message(interaction.message.id, view=view)

            await log_transaction(
                interaction, bot_id, transaction_type_id, tr_date,
                float(tr_amount), web_receipt_url, "changes"
                )


        if fees.ticket_name in interaction.channel.name:
            await interaction.response.defer()
            returned_values = await process_web_receipt(web_receipt_url)

            if isinstance(returned_values, str):
                wrn_embed = base_embed(
                    description=f"-# {emojis_config.WARNING} invalid web receipt **URL**"
                    )
                return await interaction.followup.send(embed=wrn_embed, ephemeral=True)

            tr_amount: str = returned_values[0]
            tr_source: str = returned_values[1]
            tr_date: str = returned_values[2]
            bot_id: int = client_bot_data.get("bot_id")

            bot_payment_data = await interaction.client.db.fetchrow(
                """
                SELECT payment_date, is_archived
                FROM clients_bots
                WHERE bot_id = $1
                """, bot_id)

            restored_msg: str = ""
            date_time = datetime.now()

            payment_date = bot_payment_data.get("payment_date")
            is_archived: bool = bot_payment_data.get("is_archived")

            dt_payment_date = datetime(
                year=payment_date.year,
                month=payment_date.month,
                day=payment_date.day
                )

            if is_archived and payment_date < date_time.date():
                await interaction.client.db.execute(
                    """ 
                    UPDATE clients_bots
                    SET payment_date = $2, is_archived = $3
                    WHERE bot_id = $1
                    """, bot_id, date_time, False)

                restored_msg = f"-# {bot_config.SEPARATOR} your bot has been **restored**"

            if not is_archived and payment_date < date_time.date():
                await interaction.client.db.execute(
                    """ 
                    UPDATE clients_bots
                    SET payment_date = $2
                    WHERE bot_id = $1
                    """, bot_id, date_time)

            next_date = await update_payment_date(interaction, bot_name)
            not_owner_msg: str = f"-# you don't own a bot named **{bot_name}**"

            if next_date == not_owner_msg:
                wrn_embed = base_embed(description=not_owner_msg)
                return await interaction.followup.send(embed=wrn_embed, ephemeral=True)

            tr_note = f"{dt_payment_date.strftime('%b %d')} - {next_date.strftime('%b %d')} fees"

            payment_info_embed = base_embed(
                title=f"{emojis_config.CASHAPP} cashapp transaction",
                url=web_receipt_url,
                colour=hexcodes_config.CASHAPP,
                description=dedent(
                    f"""
                    {restored_msg if restored_msg else ""}
                    -# {bot_config.SEPARATOR} the transaction has been logged for your bot **{bot_name}**
                    -# {bot_config.SEPARATOR} your next payment is on **{next_date.strftime("%B %d, %Y")}**
                    """)
                    )

            payment_info_embed.set_footer(
                text=f"amount: ${tr_amount} | source: {tr_source}",
                )

            await interaction.channel.send(embed=payment_info_embed)
            await interaction.followup.edit_message(interaction.message.id, view=view)

            await log_transaction(
                interaction, bot_id, transaction_type_id, tr_date,
                float(tr_amount), web_receipt_url, tr_note.lower()
                )
