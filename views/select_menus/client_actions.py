from textwrap import dedent

from discord import ui, SelectOption, Interaction

import views
from utils.embeds import base_embed

from utils.config import (
    bot_config,
    tkt_config,
    emojis_config,
    links_config
    )


class ClientActions(ui.Select):
    def __init__(self) -> None:
        options = [
            SelectOption(label=tkt_config.ACTION_OPTIONS.archive_or_restore),
            SelectOption(label=tkt_config.ACTION_OPTIONS.change_monthly_plan)
            ]

        super().__init__(
            placeholder="manage your bots",
            options=options
            )

    async def callback(self, interaction: Interaction) -> None:
        if self.values[0] == tkt_config.ACTION_OPTIONS.archive_or_restore:
            embed = base_embed(
                title="notice",
                description=dedent(
                    f"""
                    -# {bot_config.SEPARATOR} if your bot is **archived**, it'll be **restored**, or vice versa.
                    -# {bot_config.SEPARATOR} check this guide on how to [archive a bot]({links_config.ARCHIVE_LINK})
                    -# {bot_config.SEPARATOR} check this guide on how to [restore a bot]({links_config.RESTORE_LINK})
                    """)
                    )
            return await interaction.response.send_message(
                embed=embed,
                view=views.ConfirmClientAction(),
                ephemeral=True
                )

        if self.values[0] == tkt_config.ACTION_OPTIONS.change_monthly_plan:
            return await interaction.response.send_modal(views.ChangeMonthlyPlan())


class ClientActionsView(ui.View):
    def __init__(self, author_id: int) -> None:
        super().__init__(timeout=90.0)
        self.author_id = author_id
        self.add_item(ClientActions())

    async def on_timeout(self) -> None:
        for view in self.children:
            view.disabled = True

        await self.message.edit(view=self)

    async def interaction_check(self, interaction: Interaction) -> bool:
        if self.author_id == interaction.user.id:
            return True

        wrn_embed = base_embed(
            description=f"-# {emojis_config.WARNING} you are not the **author** of this message"
            )
        await interaction.response.send_message(embed=wrn_embed, ephemeral=True)
        return False
