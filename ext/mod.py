from typing import Union, Optional

from discord import User, Member
from discord.ext import commands

from utils.embeds import base_embed
from utils.checks import CustomCooldown
from utils.config import cooldown_config, emojis_config


class Mod(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot


    @commands.command(
            aliases=["p", "purge"]
            )
    @commands.has_permissions(
        manage_messages=True
        )
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def c(self, ctx: commands.Context, limit: int) -> None:
        """
        deletes a certain amount of msgs from a channel

        Parameters
        ----------
        limit: `int`
            the number of msgs to purge
        """

        await ctx.message.delete()
        await ctx.channel.purge(limit=limit)


    @commands.command(
            aliases=["gr"]
            )
    @commands.has_permissions(
        manage_roles=True
        )
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def role(
        self, ctx: commands.Context,
        member: Optional[Member] = None,
        *, roles: str
        ) -> None:
        """
        adds role(s) to a member

        Parameters
        ----------
        member: `discord.Member`
            the member to add role(s) to (defaults to ctx.author)
        role: `str`
            the role(s) to add to the member
        """

        converter = commands.RoleConverter()
        member = member or ctx.author
        SEPARATOR = ","

        roles = [
            await converter.convert(
            ctx, role) for role in roles.replace(", ", ",").split(SEPARATOR)
            ]
        mention_roles = ", ".join([str(role.mention) for role in roles])


        if all(member.get_role(int(role.id))
            for role in roles):

            await member.remove_roles(*roles)
            embed = base_embed(
                description=f"-# {emojis_config.SUCCESS} **removed** {mention_roles} from {member.mention}"
                )
            await ctx.send(embed=embed)
        else:
            await member.add_roles(*roles)
            embed = base_embed(
                description=f"-# {emojis_config.SUCCESS} **added** {mention_roles} to {member.mention}"
                )
            await ctx.send(embed=embed)


    @commands.command(aliases=["getout"])
    @commands.has_permissions(
        kick_members=True
        )
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def kick(
        self, ctx: commands.Context,
        member: Member,
        *, reason: Optional[str] = None
        ) -> None:
        """
        kicks a member from the guild

        Parameters
        ----------
        member: `discord.Member`
            the member to kick
        """

        reason = reason or f"kicked by {ctx.author}"

        if member is ctx.author:
            return await ctx.send("-# just leave the server dumbass")

        if member is self.bot.user:
            return await ctx.send("-# no")

        await ctx.guild.kick(member, reason=reason)

        embed = base_embed(
            description=f"-# {emojis_config.SUCCESS} {member.mention} was **kicked**")

        await ctx.send(embed=embed)


    @commands.command(
        aliases=[
            "rip",
            "die",
            "smoke"
            ]
        )
    @commands.has_permissions(
        ban_members=True
        )
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def ban(
        self, ctx: commands.Context,
        user: Union[Member, User],
        *, reason: Optional[str] = None
        ) -> None:
        """
        bans a user from the guild

        Parameters
        ----------
        user: `Union[discord.Member, discord.User]`
            the user to ban
        reason: Optional[str]
            `the reason for the ban (defaults to the ban author)`
        """

        reason = reason or f"banned by {ctx.author}"
        bans = [entry.user.id async for entry in ctx.guild.bans()]


        if user is ctx.author:
            return await ctx.send("-# just leave the server dumbass")

        if user is self.bot.user:
            return await ctx.send("no")

        if user.id in bans:
            embed = base_embed(
                description=f"-# {emojis_config.WARNING} {user.mention} is already **banned**"
                )
            return await ctx.send(embed=embed)


        await ctx.guild.ban(user, reason=reason)

        embed = base_embed(
            description=f"-# {emojis_config.SUCCESS} {user.mention} 🚬")
        await ctx.send(embed=embed)


    @commands.command()
    @commands.has_permissions(
        ban_members=True
        )
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def unban(self, ctx: commands.Context, *, user: User) -> None:
        """
        unbans a user

        Parameters
        ----------
        user: `discord.User`
            the user to unban
        """

        await ctx.guild.unban(user)

        embed = base_embed(
            description=f"-# {emojis_config.SUCCESS} {user.mention} was **unbanned**"
            )
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Mod(bot))
