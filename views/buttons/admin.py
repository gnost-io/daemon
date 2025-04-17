from discord import (
    ui,
    errors,
    Interaction,
    ButtonStyle
    )

import views
from utils.config import emojis_config
from utils.embeds import base_embed


class ConfirmClientAction(ui.View):
    def __init__(self) -> None:
        super().__init__()

    @ui.button(
        label="proceed",
        style=ButtonStyle.blurple
        )
    async def proceed(self, interaction: Interaction, button: ui.Button) -> None:
        await interaction.response.send_modal(views.ArchiveOrRestore())


class ApproveRestorationRequest(ui.View):
    def __init__(
            self,
            author_id: int,
            bot_or_website: str,
            _type: str
            ) -> None:
        super().__init__(timeout=None)
        self._type = _type
        self.author_id = author_id
        self.bot_or_website = bot_or_website

    def disable_children(self, condition: str) -> None:
        label: str = ""

        if condition == "approved":
            label = "request was approved"
        elif condition == "denied":
            label = "request was denied"

        for view in self.children:
            view.label = label
            view.disabled = True

    @ui.button(label="approve", style=ButtonStyle.green)
    async def approve(self, interaction: Interaction, button: ui.Button) -> None:
        author = interaction.guild.get_member(self.author_id)

        if self._type == "bot":
            await interaction.client.db.execute(
                """
                UPDATE clients_bots
                SET is_archived = $3
                WHERE client_user_id = $1 AND bot_name = $2
                """, self.author_id, self.bot_or_website, False)

            self.remove_item(self.children[1])
            self.disable_children("approved")

            apr_embed = base_embed(
                description=f"-# {emojis_config.SUCCESS} your request has been **approved!** your bot **{self.bot_or_website}** should be up & running shortly"
                )
            await interaction.response.edit_message(view=self)

            try:
                return await author.send(embed=apr_embed)
            except errors.Forbidden:
                return


    @ui.button(label="deny", style=ButtonStyle.red)
    async def deny(self, interaction: Interaction, button: ui.Button) -> None:
        deny_msg: str = ""
        author = interaction.guild.get_member(self.author_id)

        self.remove_item(self.children[0])
        self.disable_children("denied")

        if self._type == "bot":
            deny_msg = f"-# {emojis_config.ERROR} your restoration request for the bot **{self.bot_or_website}** has been `denied`"

        deny_embed = base_embed(description=deny_msg)
        await interaction.response.edit_message(view=self)

        try:
            await author.send(embed=deny_embed)
        except errors.Forbidden:
            return await interaction.message.edit(content="couldn't DM the client")


class Panel(ui.View):
    """ execute owner cmds via buttons """
    def __init__(self) -> None:
        super().__init__()
        self.value = None

    def disable_children(self) -> None:
        for child in self.children:
            child.disabled = True

    async def interaction_check(self, interaction: Interaction) -> bool:
        if interaction.user == interaction.client.application.owner:
            return True

        embed = base_embed(description=f"-# {emojis_config.WARNING} you are not the **bot owner**")
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return False


    @ui.button(label="1", style=ButtonStyle.blurple)
    async def shutdown(self, interaction: Interaction, button: ui.Button) -> None:
        self.disable_children()

        embed = base_embed(description=f"-# {emojis_config.SUCCESS} bot was **shutdown**")

        await interaction.response.edit_message(embed=embed, view=self)
        await interaction.client.close()
