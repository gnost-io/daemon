from textwrap import dedent

from discord.ext import commands
from jishaku.codeblocks import codeblock_converter

import tickets

from utils.embeds import base_embed
from views.buttons.admin import Panel
from utils.config import bot_config, emojis_config


class Developer(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot


    @commands.command(
        name="th",
        hidden=True
        )
    @commands.is_owner()
    async def transaction_handler(self, ctx: commands.Context, amount: str) -> None:
        """
        starts the transaction handler

        Parameters
        ----------
        amount: `str`
            the amount the client is required to send (in $)
        """

        payment_methods: str = "https://discord.com/channels/705778500782653473/998868431396937788/1172429972556750890"

        view_id: int = await self.bot.db.fetchval(
            """ 
            SELECT view_id
            FROM tickets
            WHERE thread_id = $1
            """, ctx.channel.id)

        payment_embed = base_embed(
            description=dedent(
                f"""
                -# {bot_config.SEPARATOR} send **${amount}** to one of the payment methods in {payment_methods}
                -# {bot_config.SEPARATOR} fill out the form below after you send the required amount
                """)
                )
        payment_embed.set_author(name="instructions")
        view = tickets.select_menus.PaymentMethodsView(view_id)

        await ctx.send(embed=payment_embed, view=view)


    @commands.command(hidden=True)
    @commands.is_owner()
    async def toggle(self, ctx: commands.Context, *, name: str) -> None:
        """
        enables or disables a command

        Parameters
        ----------
        name: `str`
            the name of the command to enable or disable
        """

        keyword: str = ""
        cmd = self.bot.get_command(name)

        if cmd.enabled:
            cmd.update(enabled=False)
            keyword = "disabled"
        else:
            cmd.update(enabled=True)
            keyword = "enabled"

        embed = base_embed(
            description=f"-# {emojis_config.SUCCESS} **{keyword}*  {cmd.qualified_name}*"
            )
        await ctx.send(embed=embed)


    @commands.command(
        name="eval",
        hidden=True
        )
    @commands.is_owner()
    async def custom_eval(self, ctx: commands.Context, *, argument: codeblock_converter):
        """ eval """
        print(argument)

        await ctx.invoke(self.bot.get_command("jishaku py"), argument=argument)


    @commands.command(hidden=True)
    @commands.is_owner()
    async def panel(self, ctx: commands.Context) -> None:
        """ to execute cmds easier lol """

        cmds: str = ""
        cmd_names: list = [
            Panel.shutdown.__name__,
            ]

        for count, cmd in enumerate(cmd_names, start=1):
            cmds += f"`{count}` | `{cmd}`\n"

        embed = base_embed(description=cmds)
        await ctx.send(embed=embed, view=Panel())


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Developer(bot))
