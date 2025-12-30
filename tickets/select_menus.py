import datetime
from textwrap import dedent

from discord import (
    ui,
    SelectOption,
    Interaction,
    Thread
    )

import tickets
from utils.embeds import base_embed

from helpers.ticket_funcs import (
    comms_closed,
    has_open_ticket
    )

from utils.config import (
    TicketOption,
    bot_config,
    tkt_config,
    roles_config,
    channels_config,
    owners_config,
    emojis_config
    )


class TicketsOptions(ui.Select):
    def __init__(self) -> None:
        options: list = []

        for option in tkt_config.TKT_OPTIONS.values():
            options.append(
                SelectOption(
                    label=option.option_name,
                    emoji=option.option_emoji
                    )
                )

        super().__init__(
            placeholder="open a ticket",
            options=options
            )

    async def callback(self, interaction: Interaction) -> None:
        date_now = datetime.datetime.now()
        tkt_options = tkt_config.TKT_OPTIONS

        bot_order: TicketOption = tkt_options.get("bot_order")
        bot_changes: TicketOption = tkt_options.get("bot_changes")
        bot_issues: TicketOption = tkt_options.get("bot_issues")

        fees: TicketOption = tkt_options.get("fees")
        donation: TicketOption = tkt_options.get("donation")
        inquiry: TicketOption = tkt_options.get("inquiry")

        if self.values[0] == bot_order.option_name:
            ticket = await has_open_ticket(interaction, "bot order")

            if ticket:
                ticket_thread = interaction.guild.get_thread(ticket)
                return await interaction.response.send_message(ticket_thread.jump_url, ephemeral=True)

            # return await interaction.response.send_message("commissions are **closed** for now.", ephemeral=True)

                """             if comms_closed(date_now):
                return await interaction.response.send_message(
                    "commissions are **closed** on weekends.",
                    ephemeral=True
                    ) """

            terms_embed = base_embed(
                title="terms & conditions",
                description=dedent(
                    f"""
                    -# {bot_config.SEPARATOR} Be certain to carefully examine the docs.
                    -# {bot_config.SEPARATOR} Make sure you're money ready before and after the creation of a ticket.
                    -# {bot_config.SEPARATOR} Maintain professionalism and avoid side talks in tickets.
                    -# {bot_config.SEPARATOR} Payments may be done beforehand or halfway through.
                    """)
                    )

            terms_embed.set_footer(
                text="by proceeding, you confirm that you have read and agreed to the TOS."
                )

            return await interaction.response.send_message(
                "**note:** if you want to inquire about the cost of your order, please open an inquiry ticket instead.",
                embed=terms_embed,
                view=tickets.buttons.OrderConfirmation(),
                ephemeral=True
                )

        if self.values[0] == bot_changes.option_name:
            ticket = await has_open_ticket(interaction, "bot changes")

            if ticket:
                ticket_thread = interaction.guild.get_thread(ticket)
                return await interaction.response.send_message(ticket_thread.jump_url, ephemeral=True)

            if not interaction.user.get_role(roles_config.CLIENT):
                wrn_embed = base_embed(description=f"-# {emojis_config.WARNING} you are not a **client**")
                return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)

                """             if comms_closed(date_now):
                return await interaction.response.send_message(
                    "commissions are **closed** on weekends.",
                    ephemeral=True
                    ) """

            return await interaction.response.send_modal(tickets.bot.ChangesDetails())

        if self.values[0] == bot_issues.option_name:
            ticket = await has_open_ticket(interaction, "bot issues")

            if ticket:
                ticket_thread = interaction.guild.get_thread(ticket)
                return await interaction.response.send_message(ticket_thread.jump_url, ephemeral=True)

            if not interaction.user.get_role(roles_config.CLIENT):
                wrn_embed = base_embed(description=f"-# {emojis_config.WARNING} you are not a **client**")
                return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)

                """             if comms_closed(date_now):
                return await interaction.response.send_message(
                    "commissions are **closed** on weekends.",
                    ephemeral=True
                    ) """

            return await interaction.response.send_modal(tickets.bot.IssuesDetails())

        if self.values[0] == fees.option_name:
            fees: TicketOption = tkt_config.TKT_OPTIONS.get("fees")
            ticket_name: str = f"{fees.ticket_name} - {interaction.user.name}"

            client_roles: tuple[int] = (roles_config.CLIENT, roles_config.PREV_CLIENT)
            prev_client_role = interaction.guild.get_role(client_roles[1])

            elias = interaction.guild.get_member(owners_config.ELIAS)
            ticket = await has_open_ticket(interaction, "fees")

            if ticket:
                ticket_thread = interaction.guild.get_thread(ticket)
                return await interaction.response.send_message(ticket_thread.jump_url, ephemeral=True)

            if not any(interaction.user.get_role(role) for role in client_roles):
                wrn_embed = base_embed(description=f"-# {emojis_config.WARNING} you are not a **client**")
                return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)

            tkt_embed = base_embed(
                description=f"-# It seems you have the {prev_client_role.mention} role. If you're trying to **restore a bot**, kindly refer to `page 3: question #5` in the docs for instructions."
                )
            tkt_embed = tkt_embed if interaction.user.get_role(prev_client_role.id) else None

            ticket_channel = interaction.guild.get_channel(channels_config.TICKETS)
            creation = await ticket_channel.create_thread(name=ticket_name, invitable=False)

            embed = base_embed(description=f"-# {emojis_config.SUCCESS} ticked created: {creation.jump_url}")
            await interaction.response.send_message(embed=embed, ephemeral=True)

            type_id: int = await interaction.client.db.fetchval(
                """ 
                SELECT type_id
                FROM ticket_types
                WHERE type_name = $1
                """, "fees")

            view_id: int = await interaction.client.db.fetchval(
                """ 
                INSERT INTO tickets (member_id, thread_id, ticket_type_id)
                VALUES ($1, $2, $3)
                RETURNING view_id
                """, interaction.user.id, creation.id, type_id)

            view = tickets.select_menus.PaymentMethodsView(view_id)
            await creation.send(f"{interaction.user.mention} {elias.mention}", delete_after=1)

            payment_embed = base_embed(
                description=dedent(
                    f"""
                    -# {bot_config.SEPARATOR} send the **required amount** to one of the payment methods in {ticket_channel.jump_url}
                    -# {bot_config.SEPARATOR} fill out the form below after you send the required amount
                    """)
                    )

            payment_embed.set_author(name="instructions")
            payment_embed.set_footer(text="use 'k myinfo' to check the required amount for your bot")

            if tkt_embed:
                await creation.send(embed=tkt_embed)

            await creation.send(embed=payment_embed, view=view)
            

        if self.values[0] == donation.option_name:
            ticket = await has_open_ticket(interaction, "donation")

            if ticket:
                ticket_thread = interaction.guild.get_thread(ticket)
                return await interaction.response.send_message(ticket_thread.jump_url, ephemeral=True)

            donate_perks_embed = base_embed(
                title="donator perks",
                description=dedent(f"""
                -# **＄5**
                -# {bot_config.SEPARATOR} <@&1070202745765777469> role, custom role
                -# {bot_config.SEPARATOR} access to staff chat, own emote & sticker

                -# **＄10**
                -# {bot_config.SEPARATOR} <@&1072791283871002654> role, all of the above
                -# {bot_config.SEPARATOR} donator only gws, own command & ban immunity

                -# **＄25**
                -# {bot_config.SEPARATOR} <@&1072792726417981492> role, all of the above
                -# {bot_config.SEPARATOR} server shoutout, & a custom bot of choice
                """))

            donate_perks_embed.set_footer(text="dismiss this message if you don't wish to proceed")
            await interaction.response.send_message(
                embed=donate_perks_embed,
                view=tickets.buttons.DonationConfirmation(),
                ephemeral=True
                )

        if self.values[0] == inquiry.option_name:
            ticket = await has_open_ticket(interaction, "inquiry")

            if ticket:
                ticket_thread = interaction.guild.get_thread(ticket)
                return await interaction.response.send_message(ticket_thread.jump_url, ephemeral=True)

            return await interaction.response.send_modal(tickets.bot.InquiryDetails())


class TicketsOptionsView(ui.View):
    def __init__(self, timeout=None) -> None:
        super().__init__(timeout=timeout)
        self.add_item(TicketsOptions())


class PaymentMethods(ui.Select):
    def __init__(self, view_id: str) -> None:
        self.view_id = view_id

        options: list[SelectOption] = [
            SelectOption(
                label=tkt_config.PAYMENT_OPTIONS.cashapp,
                emoji=emojis_config.CASHAPP
                ),

            SelectOption(
                label=tkt_config.PAYMENT_OPTIONS.crypto,
                emoji=emojis_config.CRYPTO
                )
            ]

        super().__init__(
            placeholder="select a payment method",
            options=options,
            custom_id=self.view_id
            )

    async def callback(self, interaction: Interaction) -> None:
        channel = interaction.channel

        tkt_names: frozenset[str] = frozenset({
            option.ticket_name for option in tkt_config.TKT_OPTIONS.values()
            if option.option_id <= 4
            })

        if channel.category.id != channels_config.TICKET_CATEGORY or not isinstance(channel, Thread):
            wrn_embed = base_embed(
                description=f"-# {emojis_config.WARNING} this view is restricted to **tickets only**"
                )
            return await interaction.response.send_message(embed=wrn_embed, ephemeral=True)

        if self.values[0] == tkt_config.PAYMENT_OPTIONS.crypto:
            if any(tkt_name in channel.name for tkt_name in tkt_names):
                return await interaction.response.send_modal(tickets.crypto.Payment())

            return await interaction.response.send_modal(tickets.donation.Crypto())

        if self.values[0] == tkt_config.PAYMENT_OPTIONS.cashapp:
            if any(tkt_name in channel.name for tkt_name in tkt_names):
                return await interaction.response.send_modal(tickets.cashapp.Payment())

            return await interaction.response.send_modal(tickets.donation.Cashapp())


class PaymentMethodsView(ui.View):
    def __init__(self, view_id: int, timeout=None) -> None:
        super().__init__(timeout=timeout)
        self.view_id: str = f"payment_meths:{view_id}"
        self.add_item(PaymentMethods(self.view_id))
