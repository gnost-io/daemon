from textwrap import dedent

from discord import ui, Interaction, ButtonStyle

import tickets
from utils.embeds import base_embed
from helpers.ticket_funcs import has_open_ticket

from utils.config import (
    TicketOption,
    bot_config,
    tkt_config,
    payment_methods_config,
    roles_config,
    channels_config,
    owners_config,
    emojis_config
    )


class FormLayout(ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    @ui.button(
        label="raw layout",
        style=ButtonStyle.grey
        )

    async def show_raw_layout(self, interaction: Interaction, button: ui.Button) -> None:
        layout_msg: str = dedent(
            """ 
            -# - **name:**                             | example: ruby
            -# - **pfp**                                   | URL or send in the ticket
            -# - **theme/colour**              | hexcode for embeds. example: #ffffff
            -# - **prefix**                              | example: "!" ("/" for slash cmds)
            -# - **status**                              | online, idle, or dnd
            -# - **activity**                           | streaming, watching, etc, or blank if not preferred
            -# - **server invite**                 | invite to the server the bot will be in
            -# - **payment method**        | cashapp or crypto
            -# - [**monthly fees plan**](<https://eli6s.gitbook.io/docs>)      | every 1, 3, or 6 months

            ### **description:**
            -# please give a detailed description about the features/modules of the bot. Go in depth about what commands are to be included, their permissions/who may execute them, their message layouts, and so on.
            """)

        await interaction.response.send_message(layout_msg, ephemeral=True)


    @ui.button(
        label="codeblock layout",
        style=ButtonStyle.blurple
        )

    async def show_cb_layout(self, interaction: Interaction, button: ui.Button) -> None:
        layout_msg: str = dedent(
            """
            ```
            -# - **name:**                             | example: ruby
            -# - **pfp**                                   | URL or send in the ticket
            -# - **theme/colour**              | hexcode for embeds. example: #ffffff
            -# - **prefix**                              | example: "!" ("/" for slash cmds)
            -# - **status**                              | online, idle, or dnd
            -# - **activity**                           | streaming, watching, etc, or blank if not preferred
            -# - **server invite**                 | invite to the server the bot will be in
            -# - **payment method**        | cashapp or crypto
            -# - [**monthly fees plan**](<https://eli6s.gitbook.io/docs>)      | every 1, 3, or 6 months

            ### **description:**
            -# please give a detailed description about the features/modules of the bot. Go in depth about what commands are to be included, their permissions/who may execute them, their message layouts, and so on.
            ```
            """)

        await interaction.response.send_message(layout_msg, ephemeral=True)


class PaymentMethod(ui.Button):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)

    async def callback(self, interaction: Interaction) -> None:
        payment_methods = payment_methods_config.METHODS_MAPPING
        emoji_id: int = self.to_component_dict()["emoji"]["id"]
        emoji_name: str = self.to_component_dict()["emoji"]["name"]

        payment_method_emoji: str = f"<:{emoji_name}:{emoji_id}>"
        payment_method: str = payment_methods.get(payment_method_emoji)

        if payment_method_emoji == emojis_config.USDT:
            payment_method = "\n".join(usdt_addr for usdt_addr in payment_method)

        return await interaction.response.send_message(payment_method, ephemeral=True)


class PaymentMethodsView(ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)
        self.methods_mapping = payment_methods_config.METHODS_MAPPING

        for payment_method in self.methods_mapping.keys():
            self.add_item(
                PaymentMethod(
                    emoji=payment_method,
                    style=ButtonStyle.grey
                    )
                )


class MainInfo(ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    @ui.button(
        label="payment methods",
        emoji=emojis_config.PAYMENT_METHODS,
        style=ButtonStyle.grey
        )

    async def payment_methods(self, interaction: Interaction, button: ui.Button) -> None:
        await interaction.response.send_message(
            "cashapp payments sent thru __bank__ will **not** be accepted",
            view=PaymentMethodsView(),
            ephemeral=True
            )

    @ui.button(
        label="updates",
        emoji=emojis_config.UPDATES,
        style=ButtonStyle.grey
        )

    async def updates_role(self, interaction: Interaction, button: ui.Button) -> None:
        updates_role = interaction.guild.get_role(roles_config.UPDATES)

        if interaction.user.get_role(updates_role.id):
            await interaction.user.remove_roles(updates_role)
            removed_embed = base_embed(
                description=f"-# {emojis_config.SUCCESS} **removed** {updates_role.mention}"
                )
            return await interaction.response.send_message(embed=removed_embed, ephemeral=True)

        await interaction.user.add_roles(updates_role)
        added_embed = base_embed(
            description=f"-# {emojis_config.SUCCESS} **added** {updates_role.mention}"
            )
        await interaction.response.send_message(embed=added_embed, ephemeral=True)


class OrderConfirmation(ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    @ui.button(
        label="I agree & wish to proceed",
        style=ButtonStyle.blurple
        )

    async def proceed_to_order(self, interaction: Interaction, button: ui.Button) -> None:
        view = FormLayout()

        bot_order: TicketOption = tkt_config.TKT_OPTIONS.get("bot_order")
        ticket_name: str = f"{bot_order.ticket_name} - {interaction.user.name}"

        elias = interaction.guild.get_member(owners_config.ELIAS)
        ticket_channel = interaction.guild.get_channel(channels_config.TICKETS)

        ticket = await has_open_ticket(interaction, "bot order")

        if ticket:
            ticket_thread = interaction.guild.get_thread(ticket)
            return await interaction.response.send_message(ticket_thread.jump_url, ephemeral=True)

        ticket_channel = interaction.guild.get_channel(channels_config.TICKETS)
        creation = await ticket_channel.create_thread(name=ticket_name, invitable=False)

        embed = base_embed(description=f"-# {emojis_config.SUCCESS} ticked created: {creation.jump_url}")
        await interaction.response.send_message(embed=embed, ephemeral=True)

        instructions_msg = dedent(f"""
            -# {bot_config.SEPARATOR} First, click any of the **layout buttons**.
            -# {bot_config.SEPARATOR} Next, fill in the required details using the **same provided layout.**
            -# {bot_config.SEPARATOR} Finally, send the message in the ticket.
            """)

        type_id: int = await interaction.client.db.fetchval(
            """ 
            SELECT type_id
            FROM ticket_types
            WHERE type_name = $1
            """, "bot order")

        await interaction.client.db.execute(
            """ 
            INSERT INTO tickets (member_id, thread_id, ticket_type_id)
            VALUES ($1, $2, $3)
            """, interaction.user.id, creation.id, type_id)

        await creation.send(f"{interaction.user.mention} {elias.mention}", delete_after=1)

        instructions_embed = base_embed(title="instructions", description=instructions_msg)
        instructions_embed.set_thumbnail(url=interaction.user.display_avatar)

        await creation.send(embed=instructions_embed, view=view)


class DonationConfirmation(ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    @ui.button(
        label="proceed",
        style=ButtonStyle.blurple
        )

    async def proceed_to_donate(self, interaction: Interaction, button: ui.Button) -> None:
        donation: TicketOption = tkt_config.TKT_OPTIONS.get("donation")
        ticket_name: str = f"{donation.ticket_name} - {interaction.user.name}"

        elias = interaction.guild.get_member(owners_config.ELIAS)
        ticket = await has_open_ticket(interaction, "donation")

        if ticket:
            ticket_thread = interaction.guild.get_thread(ticket)
            return await interaction.response.send_message(ticket_thread.jump_url, ephemeral=True)

        ticket_channel = interaction.guild.get_channel(channels_config.TICKETS)
        creation = await ticket_channel.create_thread(name=ticket_name, invitable=False)

        embed = base_embed(description=f"-# {emojis_config.SUCCESS} ticked created: {creation.jump_url}")
        await interaction.response.send_message(embed=embed, ephemeral=True)

        type_id: int = await interaction.client.db.fetchval(
            """ 
            SELECT type_id
            FROM ticket_types
            WHERE type_name = $1
            """, "donation")

        view_id: int = await interaction.client.db.fetchval(
            """ 
            INSERT INTO tickets (member_id, thread_id, ticket_type_id)
            VALUES ($1, $2, $3)
            RETURNING view_id
            """, interaction.user.id, creation.id, type_id)

        view = tickets.select_menus.PaymentMethodsView(view_id)
        await creation.send(f"{interaction.user.mention} {elias.mention}", delete_after=1)

        donation_embed = base_embed(
            description=dedent(
                f"""
                -# {bot_config.SEPARATOR} send between **5 to 25 USD** to one of the payment methods in {ticket_channel.jump_url}
                -# {bot_config.SEPARATOR} fill out the form below after you send the desired amount
                """)
                )

        await creation.send(embed=donation_embed, view=view)
