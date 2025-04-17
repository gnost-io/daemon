from discord import Role
from discord.ext import commands
from discord.utils import format_dt

from utils.embeds import base_embed
from utils.paginator import StaticPaginator
from utils.config import cooldown_config, emojis_config
from utils.checks import CustomCooldown, SomethingFailed


class Server(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.paginator = StaticPaginator


    @commands.command(aliases=["sexy"])
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def boosters(self, ctx: commands.Context) -> None:
        """ returns a list of the current boosters in the guild """

        count: int = 0
        _booster: str = ""
        boosters: list = []
        booster_list = ctx.guild.premium_subscribers

        embed = base_embed()
        embed.set_author(
            name=f"{ctx.guild.name}'s boosters",
            icon_url="https://cdn.discordapp.com/emojis/906895528023949372.webp"
            )

        for booster in booster_list:
            count += 1
            since = format_dt(booster.premium_since, style="D")
            _booster = f"-# `{count}` **{booster.name}** -> since {since}"
            boosters.append(_booster)

        buttons = self.paginator(boosters, user=ctx.author, base_embed=embed)
        embeds = buttons.get_page()

        buttons.message = await ctx.send(embed=embeds) if count <= 10 else await ctx.send(embed=embeds, view=buttons)


    @commands.command()
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def inrole(self, ctx: commands.Context, *, role: Role) -> None:
        """
        shows a list of members with a certain role

        Parameters
        ----------
        `role`: discord.Role
            the role to show the members of
        """

        count: int = 0
        members: list = []

        if not role.members:
            raise SomethingFailed(f"{emojis_config.WARNING} no **members** found in this role")

        embed = base_embed(
            title=f"members in {role.name} ({len(role.members)})",
            color=role.colour
            )

        for member in role.members:
            count += 1
            _member = f"-# `{count}.` **{str(member)}** (`{member.id}`)"
            members.append(_member)

        buttons = self.paginator(members, user=ctx.author, base_embed=embed)
        embeds = buttons.get_page()

        buttons.message = await ctx.send(embed=embeds) if count <= 10 else await ctx.send(embed=embeds, view=buttons)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Server(bot))
