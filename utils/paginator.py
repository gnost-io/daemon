from math import ceil
from typing import Optional

import discord
from discord import ui

from utils.embeds import base_embed
from utils.config import emojis_config


class Paginator(ui.View):
    def __init__(
            self,
            embeds: list[discord.Embed],
            user: discord.User,
            timeout: float = 120.0,
            **kwargs
            ):
        super().__init__(timeout=timeout, **kwargs)
        self.embeds = embeds
        self.user = user
        self.total_pages: int = len(embeds)
        self.current_page: int = 0
        self.pages: list[tuple] = []

        self.init_embeds()


    def init_embeds(self) -> None:
        for page, emb in enumerate(self.embeds, start=1):
            footer = f"| {emb.footer.text}" if emb.footer.text else ""

            emb.set_footer(text=f"page {page}/{self.total_pages} {footer}")
            self.pages.append((page, emb))


    def get_page(self, page: int = 1) -> base_embed:
        page_nums: tuple[int] = [p[0] for p in self.pages]

        if page not in page_nums:
            return

        return self.pages[page - 1][1]


    @ui.button(emoji=emojis_config.PREVIOUS_PAGE)
    async def prev_button(self, interaction: discord.Interaction, _,) -> None:
        self.current_page -= 1

        if self.total_pages - (self.current_page * -1) == 0:
            self.current_page = 0

        page_embed = self.embeds[self.current_page]
        await interaction.response.edit_message(embed=page_embed, view=self)


    @ui.button(emoji=emojis_config.NEXT_PAGE)
    async def next_button(self, interaction: discord.Interaction,  _,) -> None:
        self.current_page += 1

        if self.total_pages - self.current_page == 0:
            self.current_page = 0

        page_embed = self.embeds[self.current_page]
        await interaction.response.edit_message(embed=page_embed, view=self)

    async def on_timeout(self) -> None:
        for view in self.children:
            view.disabled = True
        await self.message.edit(view=self)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.user == interaction.user:
            return True

        warning_embed = self.embed(
            description=f"-# {emojis_config.WARNING} you are not the **author** of this message"
            )
        await interaction.response.send_message(embed=warning_embed, ephemeral=True)
        return False


class StaticPaginator(ui.View):
    def __init__(
            self,
            lines: list[str], *,
            line_limit: Optional[int] = 10,
            user: discord.User,
            base_embed: Optional[discord.Embed] = None,
            timeout: float = 120.0,
            **kwargs
            ):
        super().__init__(timeout=timeout, **kwargs)
        self.user = user
        self.lines = lines
        self.line_limit = line_limit
        self.base_embed = base_embed or discord.Embed()

        self.pages: list[tuple] = []
        self.current_page: int = 1
        self.current_page_index: int = 0
        self.total_pages: int = ceil(len(lines) / self.line_limit)

        self.generate_pages()


    def generate_pages(self) -> None:
        for _ in range(self.total_pages):
            start: int = (self.current_page - 1) * self.line_limit
            stop: int = self.current_page * self.line_limit

            embed = self.base_embed.copy()
            embed.description = "\n".join(self.lines[start:stop])
            footer = f"| {self.base_embed.footer.text}" if self.base_embed.footer.text else ""
            embed.set_footer(text=f"page {self.current_page}/{self.total_pages} {footer}")

            self.pages.append((self.current_page, embed))
            self.current_page += 1


    def get_page(self, page: int = 1) -> base_embed:
        page_nums: tuple[int] = [p[0] for p in self.pages]

        if page not in page_nums:
            return

        return self.pages[page - 1][1]


    @ui.button(emoji=emojis_config.PREVIOUS_PAGE)
    async def prev_button(self, interaction: discord.Interaction, _,) -> None:
        self.current_page_index -= 1

        if self.total_pages - (self.current_page_index * -1) == 0:
            self.current_page_index = 0

        page_embed = self.pages[self.current_page_index][1]
        await interaction.response.edit_message(embed=page_embed, view=self)


    @ui.button(emoji=emojis_config.NEXT_PAGE)
    async def next_button(self, interaction: discord.Interaction,  _,) -> None:
        self.current_page_index += 1

        if self.total_pages - self.current_page_index == 0:
            self.current_page_index = 0

        page_embed = self.pages[self.current_page_index][1]
        await interaction.response.edit_message(embed=page_embed, view=self)

    async def on_timeout(self) -> None:
        for view in self.children:
            view.disabled = True
        await self.message.edit(view=self)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.user == interaction.user:
            return True

        warning_embed = self.embed(
            description=f"-# {emojis_config.WARNING} you are not the **author** of this message"
            )
        await interaction.response.send_message(embed=warning_embed, ephemeral=True)
        return False
