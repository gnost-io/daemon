import datetime
import dateparser

from typing import Union
from bs4 import BeautifulSoup

import discord
import aiohttp

from scrapingant_client import ScrapingAntClient
from scrapingant_client.errors import (
    ScrapingantInternalException as internal_exception,
    ScrapingantInvalidInputException as invalid_input_exception,
    ScrapingantSiteNotReachableException as not_reachable_exception
    )

from utils.config import (
    bot_config,
    emojis_config,
    hexcodes_config,
    )


def comms_closed(date: Union[datetime.datetime, datetime.date]) -> bool:
    """
    checks if the date's day is in the days of the weekend

    Parameters
    ----------
    date: `Union[datetime.datetime, datetime.date]`
        the date to check

    Returns
    -------
    `bool`
        `True` if the day is Saturday or Sunday, `False` otherwise
    """

    weekend_days: tuple[str] = ("Sat", "Sun")
    date_day: str = date.strftime("%a")

    return date_day in weekend_days


async def has_open_ticket(
    interaction: discord.Interaction,
    type_name: str
    ) -> Union[int, None]:
    ticket_type_id: int = await interaction.client.db.fetchval(
        """ 
        SELECT type_id
        FROM ticket_types
        WHERE type_name = $1
        """, type_name)

    thread_id: int = await interaction.client.db.fetchval(
        """ 
        SELECT thread_id
        FROM tickets
        WHERE member_id = $1 and ticket_type_id = $2
        """, interaction.user.id, ticket_type_id)

    if thread_id:
        return thread_id
    return None


async def update_payment_date(
    ctx: discord.Interaction,
    bot_or_website: str
    ) -> Union[str, datetime.datetime]:
    """
    updates a client's payment date according to their payment plan

    Parameters
    ----------
    ctx: `discord.Interaction`
        the interaction context

    bot_or_website: `str`
        the bot name or website url the client is paying for

    Returns
    -------
    `Union[str, datetime.datetime]`
        the updated payment date, or an error message otherwise
    """

    client_id: int = ctx.user.id

    months_and_weeks: dict = {
        6: 26.0,
        3: 13.0,
        1: 4.34
        }

    client_bot_data = await ctx.client.db.fetchrow(
        """
        SELECT client_user_id, payment_date, payment_plan_id
        FROM clients_bots
        WHERE client_user_id = $1 AND bot_name = $2
        """, client_id, bot_or_website)

    payment_plan_id: int = client_bot_data.get("payment_plan_id")
    payment_plan_months: int = await ctx.client.db.fetchval(
        """
        SELECT plan_months
        FROM payment_plans
        WHERE plan_id = $1
        """, payment_plan_id)

    if not client_bot_data:
        return f"-# you don't own the bot **{bot_or_website}**"

    weeks: float = 0
    payment_date = client_bot_data.get("payment_date")

    if payment_plan_months in months_and_weeks.keys():
        weeks = months_and_weeks.get(payment_plan_months)

    new_date = payment_date + datetime.timedelta(weeks=weeks)

    await ctx.client.db.execute(
        """
        UPDATE clients_bots
        SET payment_date = $2
        WHERE client_user_id = $1 AND bot_name = $3
        """,
        ctx.user.id,
        new_date,
        bot_or_website)

    return new_date


async def log_transaction(
    ctx: discord.Interaction,
    bot_or_website_id: int,
    transaction_type_id: int,
    transaction_date: str,
    transaction_amount: float,
    transaction_url: str,
    transaction_note: str,
    is_bot_transaction: bool = True
    ) -> None:
    """
    logs a transaction for a client's bot or website

    Parameters
    ----------
    ctx: `discord.Interaction`
        the interaction context

    bot_or_website_id: `int`
        the bot or website id

    transaction_type_id: `int`
        the id of the transaction type

    transaction_date: `str`
        the date of the transaction

    transaction_amount: `float`
        the amount of the transaction

    transaction_url: `str`
        the url of the transaction

    transaction_note: `str`
        the note attached to the transaction

    is_bot_transaction: `bool`
        whether the transaction was done for a custom bot or website
    """

    if not is_bot_transaction:
        return await ctx.client.db.execute(
            """
            INSERT INTO website_transactions (
                website_id,
                transaction_author_id,
                transaction_type_id,
                transaction_date,
                transaction_amount,
                transaction_url,
                transaction_note
                )
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            """,
            bot_or_website_id, ctx.user.id, transaction_type_id,
            transaction_date, float(transaction_amount),
            transaction_url, transaction_note)

    await ctx.client.db.execute(
        """
        INSERT INTO bot_transactions (
            bot_id,
            transaction_author_id,
            transaction_type_id,
            transaction_date,
            transaction_amount,
            transaction_url,
            transaction_note
            )
        VALUES ($1, $2, $3, $4, $5, $6, $7)
        """,
        bot_or_website_id, ctx.user.id, transaction_type_id,
        transaction_date, float(transaction_amount),
        transaction_url, transaction_note)


async def scrape_webpage(url: str) -> None:
    """
    scrapes the given webpage

    Parameters
    ----------
    url: `str`
        the URL of the webpage to scrape
    """

    client = ScrapingAntClient(token=bot_config.SANT_API_TOKEN)
    html = await client.general_request_async(url)

    return html


async def get_data(url: str) -> dict:
    """
    returns data

    Parameters
    ----------
    url: `str`
        the url to get the data from

    Returns
    -------
    `dict`
        the json data as a dict
    """

    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            payload = await resp.json()
            await session.close()

    return payload


async def get_eth_rate() -> float:
    """
    returns the price of one ethereum

    Returns
    -------
    `float`
        the price of one ethereum in USD
    """

    request_url: str = "https://api.coinbase.com/v2/prices/ETH-USD/buy"
    payload = await get_data(request_url)

    return round(float(payload["data"]["amount"]), 2)


async def process_btc_token(transaction_id: str) -> Union[str, tuple]:
    """
    returns details about the given btc transaction

    Parameters
    ----------
    transaction_id: `str`
        the ID of the transaction

    Returns
    -------
    `Union[str, tuple]`
        details about the transaction and its embed or an error if the ID is invalid
    """

    url: str = f"https://blockchair.com/bitcoin/transaction/{transaction_id}"
    KEYWORD: str = "transaction-status__confirmations__header"

    html = await scrape_webpage(url)
    soup = BeautifulSoup(html.content, "html.parser")

    try:
        status_details = soup.find_all("span", class_=KEYWORD)
        status: str = status_details[0].text.strip().lower()
        confirmed: str = "yes" if status == "confirmed" else "no"
        token: str = "btc"

        return token, url, emojis_config.BTC, hexcodes_config.BTC, confirmed
    except IndexError:
        return "invalid transaction ID"


async def process_ltc_token(transaction_id: str) -> Union[str, tuple]:
    """
    returns details about the given ltc transaction

    Parameters
    ----------
    transaction_id: `str`
        the ID of the transaction

    Returns
    -------
    `Union[str, tuple]`
        details about the transaction and its embed or an error if the ID is invalid
    """

    url: str = f"https://blockchair.com/litecoin/transaction/{transaction_id}"
    KEYWORD: str = "transaction-status__confirmations__header"

    html = await scrape_webpage(url)
    soup = BeautifulSoup(html.content, "html.parser")

    try:
        status_details = soup.find_all("span", class_=KEYWORD)
        status: str = status_details[0].text.strip().lower()
        confirmed: str = "yes" if status == "confirmed" else "no"
        token: str = "ltc"

        return token, url, emojis_config.LTC, hexcodes_config.LTC, confirmed
    except IndexError:
        return "-# invalid transaction ID"


async def process_erc20_usdt_token(transaction_id: str) -> Union[str, tuple]:
    """
    returns details about the given erc20 usdt transaction

    Parameters
    ----------
    transaction_id: `str`
        the ID of the transaction

    Returns
    -------
    `Union[str, tuple]`
        details about the transaction and its embed or an error if the ID is invalid
    """

    url: str = f"https://etherscan.io/tx/{transaction_id}"
    html = await scrape_webpage(url)
    soup = BeautifulSoup(html.content, "html.parser")

    try:
        confirmations = soup.find_all(
            "span",
            class_="badge bg-secondary bg-opacity-10 border border-secondary border-opacity-25 text-dark fw-medium text-start text-wrap py-1.5 px-2"
            )
        details = soup.find_all("span", class_="me-1")

        num_of_confirmations: str = confirmations[0].text.split(" ")[0]
        confirmed: bool = "yes" if int(num_of_confirmations) >= 1 else "no"
        amount = round(float(details[3].text.strip().replace(",", "")), 2)
        usdt_token = "erc20 usdt"

        return usdt_token, url, emojis_config.USDT, hexcodes_config.USDT, confirmed, amount
    except IndexError:
        return "-# invalid transaction ID"


async def process_erc20_tokens(transaction_id: str) -> Union[str, tuple]:
    """
    returns details about the given erc20 transaction

    Parameters
    ----------
    transaction_id: `str`
        the ID of the transaction

    Returns
    -------
    `Union[str, tuple]`
        details about the transaction and its embed or an error if the ID is invalid
    """

    url: str = f"https://etherscan.io/tx/{transaction_id}"
    html = await scrape_webpage(url)
    soup = BeautifulSoup(html.content, "html.parser")

    try:
        confirmations = soup.find_all(
            "span",
            class_="badge bg-secondary bg-opacity-10 border border-secondary border-opacity-25 text-dark fw-medium text-start text-wrap py-1.5 px-2"
            )
        details = soup.find_all("span", class_="me-1")


        num_of_confirmations: str = confirmations[0].text.split(" ")[0]
        confirmed: str = "yes" if int(num_of_confirmations) >= 1 else "no"
        amount: float = float(details[3].text.strip().replace(",", ""))
        token: str = details[4].text.lower()


        if token not in ["eth", "ether"]:
            return await process_erc20_usdt_token(transaction_id)
        else:
            eth_rate = await get_eth_rate()
            usd_amount = amount * eth_rate

        return token, url, emojis_config.ETH, hexcodes_config.ETH, confirmed, amount, round(usd_amount, 2)
    except IndexError:
        return "-# invalid transaction ID"


async def process_trc20_usdt_token(transaction_id: str) -> Union[str, tuple]:
    """
    returns details about the given trc20 usdt transaction

    Parameters
    ----------
    transaction_id: `str`
        the ID of the transaction

    Returns
    -------
    `Union[str, tuple]`
        details about the transaction and its embed or an error if the ID is invalid
    """

    url: str = f"https://tronscan.org/#/transaction/{transaction_id}"
    html = await scrape_webpage(url)
    soup = BeautifulSoup(html.content, "html.parser")

    try:
        status_details = soup.find_all(
            "span",
            class_="badge badge-success text-uppercase font-weight-normal bage-status-text"
            )

        amount_details = soup.find_all(
            "span",
            class_="bg-fa mr-1 ml-1 mt-1 d-inline-block"
            )

        token: str = "trc20 usdt"
        amount = round(float(amount_details[0].text.split(" ")[0].replace(",", "")), 2)
        status: str = status_details[len(status_details) - 1].text.strip().lower()
        confirmed: str = "yes" if status == "confirmed" else "no"

        return token, url, emojis_config.USDT, hexcodes_config.USDT, confirmed, amount
    except IndexError:
        return "-# invalid transaction ID"


async def process_web_receipt(web_receipt: str) -> Union[tuple, str]:
    """
    returns details about the given cashapp web receipt

    Parameters
    ----------
    web_receipt: `str`
        the URL of the web receipt to process

    Returns
    -------
    `Union[tuple, str]`
        the amount & source of the web receipt or an error if the ID is invalid
    """

    try:
        html = await scrape_webpage(web_receipt)
        soup = BeautifulSoup(html.content, features="html.parser")

        payment_info = soup.find_all("dd")
        extra_info = soup.find_all("p")

        # tr_note: str = ""
        tr_date = None

        tr_w_note_extracted_date = extra_info[1].text.split("at")[0].rstrip()
        tr_no_note_extracted_date = extra_info[0].text.split("at")[0].rstrip()

        parsed_w_note_date = dateparser.parse(tr_w_note_extracted_date)
        parsed_no_note_date = dateparser.parse(tr_no_note_extracted_date)

        if parsed_no_note_date:
            tr_date = parsed_no_note_date
            # tr_note = "N/A"

        elif parsed_w_note_date:
            tr_date = parsed_w_note_date
            # tr_note = extra_info[0].text.lower()

        tr_amount: str = payment_info[0].text.strip("$")
        tr_source: str = payment_info[1].text.strip().lower()

        return tr_amount, tr_source, tr_date

    except (
        internal_exception,
        invalid_input_exception,
        not_reachable_exception
        ):
        return "-# invalid web receipt"
