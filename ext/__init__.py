from pkgutil import iter_modules
from utils.mobile_status import identify
from discord.gateway import DiscordWebSocket

EXTENSIONS: list = [
    module.name for module in iter_modules(__path__, f'{__package__}.')
    ]

DiscordWebSocket.identify = identify
