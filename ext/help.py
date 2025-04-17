from textwrap import dedent
import datetime

from discord.ext import commands
from discord import (
    ui,
    Interaction,
    SelectOption,
    User
    )

from utils.embeds import base_embed

from utils.config import (
    bot_config,
    cooldown_config,
    emojis_config
    )


category_embeds: dict = {}


class HelpCategories(ui.Select):
    def __init__(self, bot: commands.Bot, user: User, options: list) -> None:
        super().__init__(
            placeholder="select a category",
            options=options
            )

    async def callback(self, interaction: Interaction) -> None:
        cog_name = self.values[0]

        if cog_name in category_embeds.keys():
            await interaction.response.send_message(embed=category_embeds[cog_name], ephemeral=True)


class HelpCategoriesView(ui.View):
    def __init__(self, bot: commands.Bot, user: User, options: list) -> None:
        super().__init__(timeout=90.0)
        self.add_item(HelpCategories(bot, user, options))
        self.user = user

    async def interaction_check(self, interaction: Interaction) -> bool:
        if self.user == interaction.user:
            return True

        wrn_embed = base_embed(
            description=f"-# {emojis_config.WARNING} you are not the **author** of this message"
            )
        await interaction.response.send_message(embed=wrn_embed, ephemeral=True)
        return False


class KirbyHelp(commands.HelpCommand):
    def __init__(self) -> None:

        cmd_attrs = {
            "cooldown": commands.CooldownMapping.from_cooldown(
                cooldown_config.RATE,
                cooldown_config.PER,
                commands.BucketType.user
                ),
            "aliases": ["cmds", "commands"],
            "hidden": True,
            }

        super().__init__(command_attrs=cmd_attrs)


    async def send_bot_help(self, mapping: dict) -> None:
        """ triggers when <prefix>help is executed """

        ctx = self.context
        bot = ctx.bot
        prefix = ctx.clean_prefix
        bot_avatar = bot.user.avatar
        application_owner = bot.application.owner

        options: list = []

        restricted_cogs: tuple[str] = ("Jishaku",)
        group_cogs: tuple[str] = ("ticket", "autopayment")

        group_names: tuple[str] = (
            "client",
            "ticket",
            "emoji"
            )

        help_embed = base_embed(
            description=dedent(
                f"""
                -# {bot_config.SEPARATOR} custom bot for this server
                -# {bot_config.SEPARATOR} developed by {application_owner.mention}
                """)
                )

        help_embed.set_thumbnail(url=bot_avatar)
        help_embed.set_footer(text=f"prefix: {prefix}")
        help_embed.set_author(name=f"{bot.user.name}'s help menu", icon_url=bot_avatar)

        for cog, cmds in mapping.items():
            if filtered_commands := await self.filter_commands(cmds):
                if cog and cog.qualified_name not in restricted_cogs:
                    options.append(SelectOption(label=cog.qualified_name.lower()))

                    if cog.qualified_name.lower() in group_cogs:
                        filtered_commands = cog.walk_commands()

                    name: str = cog.qualified_name.lower()

                    category_embeds.update(
                        {name: base_embed(
                            title=f"ㅤㅤㅤㅤ{name}ㅤㅤㅤㅤ",
                            description="\n".join(
                                f"ㅤㅤㅤㅤ-# `{c}`ㅤㅤㅤㅤ" for c in filtered_commands
                                if str(c) not in group_names)
                                )
                            }
                        )

        channel = self.get_destination()
        view = HelpCategoriesView(ctx.bot, ctx.author, options)

        await channel.send(embed=help_embed, view=view)


    async def send_command_help(self, command: commands.Command) -> None:
        """ triggers when <prefix>help <command> is executed """

        usage: str = ""
        command_signature = f"""{
            command.signature
            .replace("=None", "")
            .replace("[", "(")
            .replace("]", ")")
            }"""

        prefix: str = self.context.clean_prefix
        bot_avatar = self.context.bot.user.avatar

        if not command.hidden:
            aliases = command.aliases

            if command.parent:
                usage = f"{prefix}{command.parent} {command.name} {command_signature}"
            else:
                usage = f"{prefix}{command.name} {command_signature}"

            if aliases:
                value = ", ".join(f"`{alias}`" for alias in aliases)
            else:
                value = "`N/A`"

            embed = base_embed(
                description=f"-# **{command.short_doc}**",
                timestamp=datetime.datetime.now()
                )

            embed.add_field(name="command", value=f"`{command.name}`", inline=True)
            embed.add_field(name="aliases", value=value, inline=True)
            embed.add_field(name="usage", value=f"```{usage}```", inline=False)
            embed.set_author(name=f"{command.cog_name.lower()} module", icon_url=bot_avatar)

            channel = self.get_destination()
            await channel.send(embed=embed)


    async def send_group_help(self, group: commands.Group) -> None:
        """ triggers when <prefix>help <group> is executed """

        bot_avatar = self.context.bot.user.avatar

        if not group.hidden:
            cmds = group.commands

            if cmds:
                value = ", ".join(f"`{cmd.name}`" for cmd in cmds)
            else:
                value = "N/A"

            embed = base_embed(
                description=f"-# {group.help}",
                timestamp=datetime.datetime.now()
                )

            embed.add_field(name="group", value=f"`{group.name}`", inline=True)
            embed.add_field(name="subcommands", value=value, inline=True)
            embed.set_author(name=f"{group.cog_name.lower()} module", icon_url=bot_avatar)

            channel = self.get_destination()
            await channel.send(embed=embed)


class Help(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        help_command = KirbyHelp()
        help_command.cog = self
        bot.help_command = help_command


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Help(bot))
