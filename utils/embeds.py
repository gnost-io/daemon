from textwrap import dedent
from typing import Optional

from discord import Embed
from utils.config import hexcodes_config


class DefaultEmbed(Embed):
    """ simple subclassed embed to create embeds easily """
    def __init__(
        self,
        description: Optional[str] = None,
        colour: int = hexcodes_config.THEME,
        fields: tuple = (),
        is_inline: bool = False,
        **kwargs
        ) -> None:

        super().__init__(colour=colour, description=description, **kwargs)

        if description:
            dedent(description)

        for name, value in fields:
            self.add_field(name=name, value=value, inline=is_inline)


base_embed = DefaultEmbed