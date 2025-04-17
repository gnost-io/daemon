import asyncio

from objects.bot import kirby
from utils.config import bot_config
from helpers.funcs import clear_console


async def main() -> None:
    async with kirby:
        await kirby.start(bot_config.TOKEN, reconnect=True)


if __name__ == "__main__":
    clear_console()
    asyncio.run(main())
