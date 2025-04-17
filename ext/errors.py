from discord.ext import commands

from utils.embeds import base_embed
from utils.config import emojis_config


class ErrorHandler(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot


    @commands.Cog.listener()
    async def on_command_error(self, ctx: commands.Context, error) -> None:
        """ main error handler """

        if isinstance(error, commands.MissingRequiredArgument):
            return await ctx.send_help(ctx.command)


        if isinstance(error, commands.NotOwner):
            embed = base_embed(description="-# only **elias** may execute this command")
            return await ctx.reply(embed=embed, mention_author=False)


        if isinstance(error, commands.CheckFailure):
            embed = base_embed(description=f"-# {emojis_config.WARNING} {str(error)}")
            return await ctx.reply(embed=embed, mention_author=False)


        if isinstance(error, commands.CommandOnCooldown):
            if error.retry_after > 120:
                error = f"**{round(error.retry_after / 60)}** minutes"
            else:
                error = f"**{round(error.retry_after)}** seconds"

            embed = base_embed(description=f"-# **cooling down..** try again in {error}")
            return await ctx.reply(embed=embed, mention_author=False)


        if isinstance(error, commands.MissingPermissions):
            embed = base_embed(
                description="-# you are not allowed to **execute** this command")
            return await ctx.reply(embed=embed, mention_author=False)


        if isinstance(error, commands.MissingRole):
            embed = base_embed(
                description="-# you dont have a permitted role to **execute** this command")
            return await ctx.reply(embed=embed, mention_author=False)


        if isinstance(error, commands.BotMissingPermissions):
            embed = base_embed(
                description="-# im not allowed to **execute** this command")
            return await ctx.reply(embed=embed, mention_author=False)


        if isinstance(error, commands.GuildNotFound):
            embed = base_embed(
                description="-# I was unable to find that **guild**")
            return await ctx.reply(embed=embed, mention_author=False)


        if isinstance(error, commands.RoleNotFound):
            embed = base_embed(
                description="-# I was unable to find that **role**")
            return await ctx.reply(embed=embed, mention_author=False)


        if isinstance(error, commands.MemberNotFound):
            embed = base_embed(
                description="-# I was unable to find that **member**")
            return await ctx.reply(embed=embed, mention_author=False)


        if isinstance(error, commands.ChannelNotFound):
            embed = base_embed(
                description="-# I was unable to find that **channel**")
            return await ctx.reply(embed=embed, mention_author=False)


        if isinstance(error, commands.ThreadNotFound):
            embed = base_embed(
                description="-# I was unable to find that **thread**")
            return await ctx.reply(embed=embed, mention_author=False)


        if isinstance(error, commands.NoPrivateMessage):
            embed = base_embed(
                description="-# this command cannot be used in **private messages**")
            return await ctx.reply(embed=embed, mention_author=False)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ErrorHandler(bot))
