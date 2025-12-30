import discord
from discord import abc
from discord.ext import commands

import tickets

from utils.embeds import base_embed
from utils.config import (
    bot_config,
    channels_config,
    roles_config,
    emojis_config
    )


class Events(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot


    @commands.Cog.listener()
    async def on_connect(self) -> None:
        """ edits the ticket views everytime the bot loads up to avoid re-setups """

        await self.bot.wait_until_ready()
        guild = self.bot.get_guild(bot_config.MAIN_GUILD)
        channel = guild.get_channel(channels_config.TICKETS)

        async for msg in channel.history(limit=None):
            if msg.embeds and msg.author.name is self.bot.user.name:
                await msg.edit(view=tickets.select_menus.TicketsOptionsView())

            if msg.content.startswith("- docs"):
                await msg.edit(view=tickets.buttons.MainInfo(), suppress=True)


    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        """ sends a msg when a member joins the guild """

        if member.guild.id != bot_config.MAIN_GUILD:
            return

        welc_channel = member.guild.get_channel(channels_config.CHAT)
        ticket_channel = member.guild.get_channel(channels_config.TICKETS)
        base_role = member.guild.get_role(roles_config.BASE)

        await member.add_roles(base_role)

        welc_embed = base_embed(
            description=f"-# check {ticket_channel.mention} to order a **custom bot**"
            )

        await welc_channel.send(f"welcome {member.mention}", embed=welc_embed)


    @commands.Cog.listener()
    async def on_guild_channel_update(self, before: abc.GuildChannel, after: abc.GuildChannel) -> None:
        if not isinstance(before, discord.TextChannel):
            return

        channel = after.guild.get_channel(after.id)
        await channel.edit(nsfw=False)


    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        """ triggers when a member boosts the guild """

        if not message.guild or message.guild.id != bot_config.MAIN_GUILD:
            return

        keywords: tuple[str] = ("bleed http://", "bleed https://")

        if any(keyword in message.content.lower() for keyword in keywords):
            await message.delete()

        message_types: list = [
            discord.MessageType.premium_guild_subscription,
            discord.MessageType.premium_guild_tier_1,
            discord.MessageType.premium_guild_tier_2,
            discord.MessageType.premium_guild_tier_3
            ]

        booster = message.author
        boosts = message.guild.premium_subscription_count

        if message.type in message_types:
            await message.delete()

            bst_embed = base_embed(description=f"-# {emojis_config.BOOST} thx for **boosting**")
            bst_embed.set_footer(text=f"{boosts} boosts")

            await message.channel.send(booster.mention, embed=bst_embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Events(bot))
