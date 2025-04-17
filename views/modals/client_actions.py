from textwrap import dedent
from datetime import datetime
import os

from discord import ui, Interaction, TextStyle
from discord.utils import format_dt

import views
from utils.embeds import base_embed

from utils.config import (
    bot_config,
    tkt_config,
    channels_config,
    emojis_config
    )


class ChangeMonthlyPlan(ui.Modal, title="change monthly plan"):
    bot_or_website = ui.TextInput(
        label="name of the bot to change the plan of",
        placeholder="ex: kirby",
        style=TextStyle.short,
        min_length=2,
        max_length=85
        )

    new_plan = ui.TextInput(
        label="new number of months for the monthly plan",
        placeholder="ex: 3",
        style=TextStyle.short,
        min_length=1,
        max_length=1
        )

    async def on_submit(self, interaction: Interaction) -> None:
        monthly_plans = tuple(tkt_config.MONTHLY_PLANS)
        valid_plans: str = ", ".join(f"`{m}`" for m in monthly_plans)

        new_plan_months: int = int(self.new_plan.value.strip())
        bot_or_website: str = self.bot_or_website.value.lower()

        if new_plan_months not in monthly_plans:
            wrn_embed = base_embed(
                description=f"-# {emojis_config.WARNING} **invalid plan..** choose from {valid_plans} months"
                )
            return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)

        bot_data = await interaction.client.db.fetchrow(
            """
            SELECT bot_id, payment_plan_id
            FROM clients_bots
            WHERE client_user_id = $1 AND bot_name = $2
            """, interaction.user.id, bot_or_website)

        if not bot_data:
            wrn_embed = base_embed(
                description=f"-# {emojis_config.WARNING} you don't own the bot **{bot_or_website}**"
                )
            return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)

        bot_id: int = bot_data.get("bot_id")
        payment_plan_id: int = bot_data.get("payment_plan_id")
        months: int = await interaction.client.db.fetchval(
            """ 
            SELECT plan_months
            FROM payment_plans
            WHERE plan_id = $1
            """, payment_plan_id)

        if months == new_plan_months:
            wrn_embed = base_embed(
                description=f"-# {emojis_config.WARNING} **{bot_or_website}** already uses that plan. please select a **different one**"
                )
            return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)

        new_plan_id = await interaction.client.db.fetchval(
            """ 
            SELECT plan_id
            FROM payment_plans
            WHERE plan_months = $1
            """, new_plan_months)

        await interaction.client.db.execute(
            """ 
            UPDATE clients_bots
            SET payment_plan_id = $2
            WHERE bot_id = $1
            """, bot_id, new_plan_id)

        embed = base_embed(
            description=f"-# **{bot_or_website}'s** monthly plan has been changed to `{new_plan_months}` month(s)"
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)


class ArchiveOrRestore(ui.Modal, title="archive or restore"):
    bot_or_website = ui.TextInput(
        label="name of the bot to archive or restore",
        placeholder="ex: kirby",
        style=TextStyle.short,
        min_length=2,
        max_length=85
        )

    reason = ui.TextInput(
        label="reason for the archival or restoration",
        placeholder="ex: no longer using the bot",
        style=TextStyle.short,
        min_length=10,
        max_length=300
        )

    async def on_submit(self, interaction: Interaction) -> None:
        date_today = datetime.today()
        reason = self.reason.value
        bot_or_website = self.bot_or_website.value.lower()
        logs_channel = interaction.guild.get_thread(channels_config.ACTION_LOGS)

        bot_data = await interaction.client.db.fetchrow(
            """
            SELECT bot_id, payment_date, is_archived
            FROM clients_bots
            WHERE client_user_id = $1 AND bot_name = $2
            """, interaction.user.id, bot_or_website)

        if not bot_data:
            wrn_embed = base_embed(
                description=f"-# {emojis_config.WARNING} you don't own the bot **{bot_or_website}**"
                )
            return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)

        bot_id: int = bot_data.get("bot_id")
        payment_date = bot_data.get("payment_date")
        is_archived: bool = bot_data.get("is_archived")

        if payment_date < date_today.date():
            wrn_embed = base_embed(
                description=f"-# {emojis_config.WARNING} that bot cannot be **restored**, as its current monthly plan **expired**. please open a __pay monthly fees__ ticket to restore it"
                )
            return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)

        if not is_archived:
            await interaction.client.db.execute(
                """ 
                UPDATE clients_bots
                SET is_archived = $2
                WHERE bot_id = $1
                """, bot_id, True)

            archive_embed = base_embed(
                description=f"-# {emojis_config.WARNING} your bot **{bot_or_website}** has been `archived`. you may restore it at anytime as long as it's current monthly subscription is **active**"
                )

            log_embed = base_embed(
                title="bot archival",
                description=dedent(
                    f"""
                    -# {bot_config.SEPARATOR} bot: **{bot_or_website}**
                    -# {bot_config.SEPARATOR} client: **{interaction.user.name}**
                    -# {bot_config.SEPARATOR} date: {format_dt(date_today, 'D')}
                    -# {bot_config.SEPARATOR} reason: **{reason}**
                    """)
                    )

            await interaction.response.send_message(embed=archive_embed, ephemeral=True)
            await logs_channel.send(embed=log_embed)

        restore_embed = base_embed(
            description=f"-# you've requested to **restore** the bot **{bot_or_website}**. elias will **review** your request and provide a response"
            )

        log_embed = base_embed(
            title="bot restoration",
            description=dedent(
                f"""
                -# {bot_config.SEPARATOR} bot: **{bot_or_website}**
                -# {bot_config.SEPARATOR} client: **{interaction.user.name}**
                -# {bot_config.SEPARATOR} date: {format_dt(date_today, 'D')}
                -# {bot_config.SEPARATOR} reason: **{reason}**
                """)
                )

        view = views.ApproveRestorationRequest(interaction.user.id, bot_or_website, "bot")

        await interaction.response.send_message(embed=restore_embed, ephemeral=True)    
        await logs_channel.send(embed=log_embed, view=view)
