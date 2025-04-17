from textwrap import dedent

import asyncio

from discord import (
    ui,
    Interaction,
    TextStyle
    )

import tickets
from utils.embeds import base_embed

from utils.config import (
    TicketOption,
    bot_config,
    tkt_config,
    roles_config,
    hexcodes_config,
    emojis_config,
    )

from helpers.ticket_funcs import (
    process_web_receipt,
    process_btc_token,
    process_ltc_token,
    process_erc20_tokens,
    process_trc20_usdt_token,
    )


class Cashapp(ui.Modal, title="cashapp donation"):
    web_receipt = ui.TextInput(
        label="web receipt link",
        placeholder="https://cash.app/payments/...",
        style=TextStyle.short,
        min_length=20
        )

    async def on_submit(self, interaction: Interaction) -> None:
        view = tickets.select_menus.PaymentMethodsView()

        donation: TicketOption = tkt_config.TKT_OPTIONS.get("donation")
        web_receipt_url = self.web_receipt.value.replace("?utm_source=activity-item", "")

        for child in view.children:
            child.disabled = True

        if donation.ticket_name in interaction.channel.name:
            await interaction.response.defer()
            returned_values = await process_web_receipt(self.web_receipt.value)

            if isinstance(returned_values, str):
                wrn_embed = base_embed(description="-# invalid web receipt **URL**")
                return await interaction.followup.send(embed=wrn_embed, ephemeral=True)

            tr_amount: str = round(float(returned_values[0]))
            tr_source: str = returned_values[1]

            given_role: str = ""
            donator = interaction.guild.get_role(roles_config.DONATOR)
            backer = interaction.guild.get_role(roles_config.BACKER)
            top_donator = interaction.guild.get_role(roles_config.TOP_DONATOR)

            if tr_amount < 4:
                wrn_embed = base_embed(
                    description=f"-# the amount is **too low..** the minimum is `{bot_config.CURRENCY}5`"
                    )
                return await interaction.followup.send(embed=wrn_embed, ephemeral=True)

            if tr_amount in range(4, 10):
                await interaction.user.add_roles(donator)
                given_role = donator.mention

            elif tr_amount in range(10, 25):
                await interaction.user.add_roles(backer)
                given_role = backer.mention

            elif tr_amount in range(25, 50000):
                await interaction.user.add_roles(top_donator)
                given_role = top_donator.mention

            payment_info_embed = base_embed(
                title=f"{emojis_config.CASHAPP} cashapp transaction",
                url=web_receipt_url,
                colour=hexcodes_config.CASHAPP,
                description=dedent(
                    f"-# thank you for the donation {interaction.user.mention}, you were given {given_role}"
                    )
                )

            payment_info_embed.set_footer(
                text=f"amount: ${tr_amount} | source: {tr_source}"
                )

            await interaction.channel.send(embed=payment_info_embed)
            await interaction.followup.edit_message(interaction.message.id, view=view)


class Crypto(ui.Modal, title="crypto donation"):
    currency_name = ui.TextInput(
        label="currency name",
        placeholder=dedent(
            """
            btc, eth, ltc, trc20-usdt, & erc20-usdt are supported
            """),
        style=TextStyle.short,
        min_length=3,
        required=True
        )

    transaction_id = ui.TextInput(
        label="transaction ID",
        placeholder="self explanatory",
        style=TextStyle.short,
        min_length=20,
        required=True
        )


    async def on_submit(self, interaction: Interaction) -> None:
        view = tickets.select_menus.PaymentMethodsView()
        currency_name = self.currency_name.value.lower().strip()
        donation: TicketOption = tkt_config.TKT_OPTIONS.get("donation")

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

        for child in view.children:
            child.disabled = True

        if currency_name not in currencies.keys():
            await interaction.response.defer()
            wrn_embed = base_embed(
                description="-# **invalid currency..** please choose from `btc`, `ltc`, `eth`, `erc20-usdt`, `trc20-usdt`"
                )
            return await interaction.followup.send(embed=wrn_embed, ephemeral=True)


        if donation.ticket_name in interaction.channel.name:
            await interaction.response.defer()
            returned_values = await currencies[currency_name](self.transaction_id.value)

            if isinstance(returned_values, str):
                wrn_embed = base_embed(description=f"-# {emojis_config.WARNING} invalid **transaction ID**")
                return await interaction.followup.send(embed=wrn_embed, ephemeral=True)

            token: str = returned_values[0]
            url: str = returned_values[1]
            emoji: str = returned_values[2]
            clr: int = returned_values[3]
            confirmed: str = returned_values[4]
            amount: str = round(float(self.sent_amount.value))

            try:
                usd_amount: str = f"(`{bot_config.CURRENCY}{returned_values[6]}`)"
            except IndexError:
                usd_amount = ""

            try:
                amount_details: str = f"{bot_config.SEPARATOR} amount: **{returned_values[5]}**"
            except IndexError:
                amount_details = ""

            given_role: str = ""
            donator = interaction.guild.get_role(roles_config.DONATOR)
            backer = interaction.guild.get_role(roles_config.BACKER)
            top_donator = interaction.guild.get_role(roles_config.TOP_DONATOR)

            if amount < 4:
                wrn_embed = base_embed(
                    description=f"-# the amount is **too low..** the minimum is `{bot_config.CURRENCY}5`"
                    )
                return await interaction.followup.send(embed=wrn_embed, ephemeral=True)

            if amount in range(4, 10):
                await interaction.user.add_roles(donator)
                given_role = donator.mention

            elif amount in range(10, 25):
                await interaction.user.add_roles(backer)
                given_role = backer.mention

            elif amount in range(25, 50000):
                await interaction.user.add_roles(top_donator)
                given_role = top_donator.mention

            payment_info_embed = base_embed(
                description=f"-# {emojis_config.LOADING} **processing {self.currency_name.value} transaction..** this may take a moment"
                )
            processing_msg = await interaction.followup.send(embed=payment_info_embed)
            await interaction.followup.edit_message(interaction.message.id, view=view)

            await asyncio.sleep(5)

            if returned_values[4] == "yes":
                processed_embed = base_embed(
                    title=f"{emoji} {token} transaction",
                    url=url,
                    colour=clr,
                    description=dedent(
                        f"""
                        -# {amount_details} {usd_amount}
                        -# {bot_config.SEPARATOR} confirmed: **{confirmed}**
                        """),
                        )

                await interaction.followup.edit_message(
                    processing_msg.id,
                    content=f"-# {interaction.user.mention} you were given {given_role}",
                    embed=processed_embed
                    )
