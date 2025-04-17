import os
import datetime

from textwrap import dedent
from psutil import Process
from typing import Optional, Union
from sysconfig import get_platform
from dateutil.relativedelta import relativedelta

import humanize

from arrow import utcnow
from discord import User, Member
from discord.ext import commands
from discord.utils import format_dt

from utils.embeds import base_embed
from helpers.funcs import line_count
from utils.checks import CustomCooldown

from utils.config import (
    cooldown_config,
    emojis_config
    )


class Info(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.start_time = utcnow()


    @commands.command(
        aliases=["whois", "wi"]
        )
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def ui(
        self, ctx: commands.Context,
        *, member: Optional[Union[Member, User]]
        ) -> None:
        """
        shows info about a user

        Parameters
        ----------
        member: `Optional[discord.Member]`
            the user to get the info of (defaults to ctx.author)
        """

        badges_emojis: dict = {
            "partner"                       : emojis_config.PARTNER,
            "early_supporter"               : emojis_config.EARLY_SUPPORTER,
            "hypesquad_balance"             : emojis_config.HS_BALANCE,
            "hypesquad_bravery"             : emojis_config.HS_BRAVERY,
            "hypesquad_brilliance"          : emojis_config.HS_BRILLIANCE,
            "early_verified_bot_developer"  : emojis_config.VERIFIED_BOT_DEV,
            "verified_bot_developer"        : emojis_config.VERIFIED_BOT_DEV,
            "active_developer"              : emojis_config.ACTIVE_DEV,
            "bug_hunter"                    : emojis_config.BUG_HUNTER,
            "bug_hunter_level_2"            : emojis_config.BUG_HUNTER_LVL_2,
            "discord_certified_moderator"   : emojis_config.LOSER
            }

        member = member or ctx.author
        user_badges = member.public_flags.all()
        badges: list = []

        [badges.append(badges_emojis[badge_name])
         for badge_name in badges_emojis.keys()
         if badge_name in str(user_badges)
         ]

        if isinstance(member, Member):
            if member.premium_since and emojis_config.NITRO not in badges:
                badges.append(emojis_config.NITRO)
                badges.append(emojis_config.BOOST_BADGE)

            elif member.premium_since and emojis_config.NITRO in badges:
                badges.append(emojis_config.BOOST_BADGE)

        if member.display_avatar.is_animated() and emojis_config.NITRO not in badges:
            badges.append(emojis_config.NITRO)

        if member.banner and emojis_config.NITRO not in badges:
            badges.append(emojis_config.NITRO)

        if member.bot:
            badges.append(emojis_config.SYSTEM)


        created_r_format = format_dt(member.created_at, style="R")
        created_d_format = format_dt(member.created_at, style="D")

        joined_r_format: str = ""
        joined_d_format: str = "`N/A`"
        boosted_r_format: str = ""
        boosted_d_format: str = "`N/A`"

        if isinstance(member, Member):
            joined_r_format = f"""({format_dt(
                member.joined_at, style="R")
                })""" if member.joined_at else ""

            joined_d_format = format_dt(
                member.joined_at, style="D"
                )

            boosted_r_format = f"""({format_dt(
                member.premium_since, style="R")
                })""" if member.premium_since else ""

            boosted_d_format = format_dt(
                member.premium_since, style="D"
            ) if member.premium_since else "`N/A`"


        embed = base_embed(
            title=f"{member.name} {' '.join(badge for badge in badges)}",
            timestamp=datetime.datetime.now()
            )

        embed.add_field(
            name="dates",
            value=dedent(f"""
            -# **created:** {created_d_format} ({created_r_format})
            -# **joined:** {joined_d_format} {joined_r_format}
            -# **boosted:** {boosted_d_format} {boosted_r_format}
            """),
            inline=False)

        await ctx.send(embed=embed)


    @commands.command(
            aliases=[
                "si",
                "sinfo",
                "ginfo"
                ]
            )
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def gi(self, ctx: commands.Context) -> None:
        """ shows info about the guild """

        created_r_format = format_dt(
            ctx.guild.created_at, style="R"
            )
        created_d_format = format_dt(
            ctx.guild.created_at, style="D"
            )

        boost_count: int = ctx.guild.premium_subscription_count
        boost_level: int = ctx.guild.premium_tier


        embed = base_embed(
            description=f"-# created on {created_d_format} ({created_r_format})",
            timestamp=datetime.datetime.now()
            )

        embed.add_field(
            name="info",
            value=dedent(f"""
            -# owner: `{ctx.guild.owner}`
            -# member count: `{ctx.guild.member_count}`
            """),
            )

        embed.add_field(
            name="levels",
            value=dedent(f"""
            -# nsfw: `{ctx.guild.nsfw_level.name}`
            -# verification: `{ctx.guild.verification_level}`
            """),
            )

        embed.add_field(
            name="boost",
            value=dedent(f"""
            -# boost count: `{boost_count}`
            -# boost level: `{boost_level}/3`
            """),
            )

        embed.add_field(
            name="count",
            value=dedent(f"""
            -# roles: `{len(ctx.guild.roles)}`
            -# emojis: `{len(ctx.guild.emojis)}`
            """),
            )

        embed.set_thumbnail(url=ctx.guild.icon)
        embed.set_footer(text=f"ID: {ctx.guild.id}")
        embed.set_author(
            name=f"{ctx.guild.name}'s info",
            icon_url=ctx.guild.icon
            )

        await ctx.send(embed=embed)


    @commands.command(
            aliases=[
                "about",
                "info"
                ]
            )
    @commands.guild_only()
    @commands.dynamic_cooldown(
        CustomCooldown(
            cooldown_config.RATE,
            cooldown_config.PER
            ),
        type=commands.BucketType.user
        )
    async def botinfo(self, ctx: commands.Context) -> None:
        """ shows info & stats about the bot """

        pid = os.getpid()
        process = Process(pid)

        difference = relativedelta(self.start_time - utcnow())

        uptime: str = self.start_time.shift(
            seconds=-difference.seconds,
            minutes=-difference.minutes,
            hours=-difference.hours,
            days=-difference.days
        ).humanize()

        os_name = get_platform()
        cmds = list(self.bot.walk_commands())

        latency = round(self.bot.latency * 1000, 2)
        used_cpu = process.cpu_percent()
        used_memory = humanize.naturalsize(process.memory_info()[0])

        embed = base_embed()
        embed.set_footer(text=f"started up {uptime}")
        embed.set_thumbnail(url=self.bot.user.display_avatar)

        embed.add_field(
            inline=True,
            name="usage",
            value=dedent(
                f"""
                -# {emojis_config.LATENCY} latency: **{latency} ms**
                -# {emojis_config.MEMORY} memory: **{used_memory}**
                -# {emojis_config.CPU} cpu: **{used_cpu}%**
                """)
                )

        embed.add_field(
            inline=False,
            name="system",
            value=dedent(
                f"""
                -# {emojis_config.OS} os: **{os_name}**
                -# {emojis_config.CMDS} cmds: **{len(cmds)}**
                -# {emojis_config.LINES} lines: **{line_count()}**
                """)
                )

        await ctx.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Info(bot))
