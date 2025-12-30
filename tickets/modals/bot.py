from textwrap import dedent
import datetime

from discord import (
    ui,
    errors,
    Interaction,
    TextStyle
    )

from utils.embeds import base_embed

from utils.config import (
    TicketOption,
    tkt_config,
    channels_config,
    owners_config,
    emojis_config
    )


class OrderDetails(ui.Modal, title="bot order details"):
    message_id = ui.TextInput(
        label="message ID",
        style=TextStyle.short,
        placeholder="the message ID of the layout you filled",
        min_length=5
        )

    async def on_submit(self, interaction: Interaction) -> None:
        try:
            layout_message = await interaction.channel.fetch_message(int(self.message_id.value))

            embed = base_embed(
                title="order details",
                description=f"-# {dedent(layout_message.clean_content)}",
                timestamp=datetime.datetime.now()
                )

            embed.set_footer(text=f"client: {str(interaction.user)}")
            embed.set_thumbnail(url=interaction.user.display_avatar)

            await interaction.response.edit_message(embed=embed, view=None)
            await layout_message.delete()

        except (errors.NotFound, ValueError):
            wrn_embed = base_embed(description=f"-# {emojis_config.WARNING} invalid **message ID**")
            return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)


class ChangesDetails(ui.Modal, title="bot changes details"):
    changes_details = ui.TextInput(
        label="details regarding the changes",
        placeholder="ex: I would like to add a ticket module to my bot",
        style=TextStyle.paragraph,
        min_length=20
        )

    async def on_submit(self, interaction: Interaction) -> None:
        bot_changes: TicketOption = tkt_config.TKT_OPTIONS.get("bot_changes")
        ticket_name: str = f"{bot_changes.ticket_name} - {interaction.user.name}"
        ticket_channel = interaction.guild.get_channel(channels_config.TICKETS)

        elias = interaction.guild.get_member(owners_config.ELIAS)
        creation = await ticket_channel.create_thread(name=ticket_name, invitable=False)

        embed = base_embed(
            description=f"-# {emojis_config.SUCCESS} ticked created: {creation.jump_url}"
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)

        type_id: int = await interaction.client.db.fetchval(
            """ 
            SELECT type_id
            FROM ticket_types
            WHERE type_name = $1
            """, "bot changes")

        await interaction.client.db.execute(
            """ 
            INSERT INTO tickets (member_id, thread_id, ticket_type_id)
            VALUES ($1, $2, $3)
            """, interaction.user.id, creation.id, type_id)

        await creation.send(f"{interaction.user.mention} {elias.mention}", delete_after=1)

        embed = base_embed(
            title="changes info",
            description=f"-# {dedent(self.changes_details.value)}"
            )

        embed.set_footer(text="some changes may not require payment")
        embed.set_thumbnail(url=interaction.user.display_avatar)

        await creation.send(embed=embed)


class IssuesDetails(ui.Modal, title="bot issue(s) details"):
    bot_name = ui.TextInput(
        label="name of the bot",
        placeholder="ex: ruby",
        style=TextStyle.short,
        min_length=2,
        max_length=50
        )

    issue_details = ui.TextInput(
        label="provide details regarding the issue(s)",
        placeholder="ex: buttons are throwing the 'interaction failed' error",
        style=TextStyle.paragraph,
        min_length=20
        )

    async def on_submit(self, interaction: Interaction):
        bot_name = self.bot_name.value.lower()

        bot_issues: TicketOption = tkt_config.TKT_OPTIONS.get("bot_issues")
        ticket_name: str = f"{bot_issues.ticket_name} - {interaction.user.name}"
        ticket_channel = interaction.guild.get_channel(channels_config.TICKETS)

        elias = interaction.guild.get_member(owners_config.ELIAS)
        creation = await ticket_channel.create_thread(name=ticket_name, invitable=False)

        embed = base_embed(
            description=f"-# {emojis_config.SUCCESS} ticked created: {creation.jump_url}"
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)

        type_id: int = await interaction.client.db.fetchval(
            """ 
            SELECT type_id
            FROM ticket_types
            WHERE type_name = $1
            """, "bot issues")

        await interaction.client.db.execute(
            """ 
            INSERT INTO tickets (member_id, thread_id, ticket_type_id)
            VALUES ($1, $2, $3)
            """, interaction.user.id, creation.id, type_id)

        await creation.send(f"{interaction.user.mention} {elias.mention}", delete_after=1)

        issues_embed = base_embed(
            title="issue info",
            description=dedent(
                f"""
                -# **bot name:**
                -# {bot_name}

                -# **issue(s) details:**
                -# {self.issue_details.value}
                """),
                )

        issues_embed.set_footer(text="it's recommended to post screenshots of the issue(s)")
        issues_embed.set_thumbnail(url=interaction.user.display_avatar)

        await creation.send(embed=issues_embed)


class InquiryDetails(ui.Modal, title="inquiry details"):
    inquiry = ui.TextInput(
        label="provide details about your inquiry",
        style=TextStyle.paragraph,
        min_length=20
        )

    async def on_submit(self, interaction: Interaction):
        inquiry: TicketOption = tkt_config.TKT_OPTIONS.get("inquiry")
        ticket_name: str = f"{inquiry.ticket_name} - {interaction.user.name}"
        ticket_channel = interaction.guild.get_channel(channels_config.TICKETS)

        elias = interaction.guild.get_member(owners_config.ELIAS)
        creation = await ticket_channel.create_thread(name=ticket_name, invitable=False)

        embed = base_embed(
            description=f"-# {emojis_config.SUCCESS} ticked created: {creation.jump_url}"
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)

        type_id: int = await interaction.client.db.fetchval(
            """ 
            SELECT type_id
            FROM ticket_types
            WHERE type_name = $1
            """, "inquiry")

        await interaction.client.db.execute(
            """ 
            INSERT INTO tickets (member_id, thread_id, ticket_type_id)
            VALUES ($1, $2, $3)
            """, interaction.user.id, creation.id, type_id)

        await creation.send(f"{interaction.user.mention} {elias.mention}", delete_after=1)

        embed = base_embed(title="inquiry info", description=dedent(self.inquiry.value))
        embed.set_footer(text=f"inquiry by: {interaction.user.name}")
        embed.set_thumbnail(url=interaction.user.display_avatar)

        await creation.send(embed=embed)
