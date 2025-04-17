from typing import Optional

from discord import User
from discord.ext import commands
from aiohttp import ClientSession

from utils.embeds import base_embed
from utils.config import cooldown_config
from utils.checks import CustomCooldown, SomethingFailed
from utils.embed_parser import embed_replacement, to_object


class Utility(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot


    @commands.command(
        aliases=["av", "pfp"]
        )
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def avatar(self, ctx: commands.Context, *, user: Optional[User]) -> None:
        """
        shows a user's avatar

        Parameters
        ----------
        user: `Optional[discord.User]`
            the user to get the avatar of (defaults to ctx.author)
        """

        user = user or ctx.author
        user = await self.bot.fetch_user(user.id)

        av_embed = base_embed(title=f"{user}'s avatar", url=f"{user.display_avatar}")
        av_embed.set_image(url=user.display_avatar)

        await ctx.send(embed=av_embed)


    @commands.command(
        aliases=["ub", "ubanner"]
        )
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def banner(self, ctx: commands.Context, *, user: Optional[User]) -> None:
        """
        shows a user's banner

        Parameters
        ----------
        user: `Optional[discord.User]`
            the user to get the banner of (defaults to ctx.author)
        """

        user = user or ctx.author
        user = await self.bot.fetch_user(user.id)

        if not user.banner:
            raise SomethingFailed(f"**{user.name}** does not have a banner set")

        bnr_embed = base_embed(title=f"{user}'s banner", url=user.banner)
        bnr_embed.set_image(url=user.banner)

        await ctx.send(embed=bnr_embed)


    @commands.command(aliases=["ss"])
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def screenshot(self, ctx: commands.Context, *, page_url: str) -> None:
        """
        returns a screenshot of a webpage

        Parameters
        ----------
        page_url: `str`
            the URL of the page to screenshot
        """

        request_url: str = "https://api.microlink.io"

        params: dict = {
            "url": page_url,
            "screenshot": "True",
            }

        async with ClientSession() as cs:
            async with cs.get(request_url, params=params) as response:
                json_data = await response.json()
                await cs.close()

        await ctx.send((json_data["data"]["screenshot"]["url"]))


    @commands.command(aliases=["ce"])
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def buildembed(self, ctx: commands.Context, *, code: str) -> None:
        """
        creates an embed from scratch

        Parameters
        ----------
        `code`: str
            the embed code
        """

        converter = commands.PartialEmojiConverter()

        try:
            em = await to_object(await embed_replacement(ctx.author, code, ctx.channel))
            msg = await ctx.send(content=em[0], embed=em[1], view=em[2], file=em[4])

            if em[3]:
                if isinstance(em[3], str):
                    await msg.add_reaction(em[3].strip())
                else:
                    emoji = await converter.convert(ctx, em[3])
                    await msg.add_reaction(emoji)

        except Exception as e:
            error_embed = base_embed(description=f"{e}")
            await ctx.send(embed=error_embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Utility(bot))
