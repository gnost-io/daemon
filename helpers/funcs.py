import io
import os
import datetime

from discord.ext import commands
from pypdf import PdfReader, PdfWriter

from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase.ttfonts import TTFont

from tickets.select_menus import PaymentMethodsView

from utils.config import (
    tkt_config,
    invoice_config,
    )


async def refresh_payment_handlers(bot: commands.Bot) -> tuple:
    tkts_data = await bot.db.fetch(
        """ 
        SELECT *
        FROM tickets
        """)

    if not tkts_data:
        return

    return tuple(PaymentMethodsView(tkt.get("view_id")) for tkt in tkts_data)


async def populate_tables(bot: commands.Bot) -> None:
    """
    populates database tables with the necessary data

    Parameters
    ----------
    bot: `commands.Bot`
        the bot object (kirby) to access the db pool attr
    """

    transaction_types: list[tuple] = [
        ("cashapp",),
        ("btc",),
        ("ltc",),
        ("eth",),
        ("usdt",),
        ("paypal",),
        ("nitro",),
        ("robux",)
        ]

    payment_plans: list[tuple] = [
        ("bot", 4.99, 1),
        ("bot", 14.99, 3),
        ("bot", 29.99, 6),
        ("website", 1.99, 1),
        ("website", 5.99, 3),
        ("website", 11.99, 6)
        ]

    ticket_types: list[tuple] = [
        (option.ticket_name,) 
        for option in tkt_config.TKT_OPTIONS.values()
        ]

    tr_types_data = await bot.db.fetch(
        """ 
        SELECT *
        FROM transaction_types
        """)

    payment_plans_data = await bot.db.fetch(
        """ 
        SELECT *
        FROM payment_plans
        """)

    ticket_types_data = await bot.db.fetch(
        """ 
        SELECT *
        FROM ticket_types
        """)

    if not tr_types_data:
        await bot.db.executemany(
            """ 
            INSERT INTO transaction_types (type_name)
            VALUES ($1)
            """, transaction_types)

    if not payment_plans_data:
        await bot.db.executemany(
            """ 
            INSERT INTO payment_plans (plan_type, plan_fees, plan_months)
            VALUES ($1, $2, $3)
            """, payment_plans) 

    if not ticket_types_data:
        await bot.db.executemany(
            """ 
            INSERT INTO ticket_types (type_name)
            VALUES ($1)
            """, ticket_types) 


async def populate_db_backup_date(bot: commands.Bot) -> datetime.date:
    """
    populates the the db backup reset date column in the database, if null

    Parameters
    ----------
    bot : commands.Bot
        _description_

    Returns
    -------
    datetime.date
        _description_
    """

    db_backup_date = await bot.db.fetchval(
        """
        SELECT db_backup
        FROM reset_dates
        """)

    if db_backup_date:
        return

    return await bot.db.fetchval(
        """
        INSERT INTO reset_dates (db_backup)
        VALUES (DEFAULT)
        RETURNING db_backup
        """)


def generate_invoice(invoice_data: tuple) -> str:
    """
    generates a PDF invoice using the provided data

    Parameters
    ----------
    invoice_data: `tuple`
        the data used to generate the invoice

    Returns
    -------
    `str`
        the path of the generated PDF
    """

    BASE_PDF_PATH: str = "invoices/base/base-invoice.pdf"
    ROBOTO_FONT_PATH: str = "invoices/base/Roboto.ttf"

    font = invoice_config.FONT
    light_grey = invoice_config.LIGHT_GREY
    dark_grey = invoice_config.DARK_GREY

    packet = io.BytesIO()
    pdfmetrics.registerFont(TTFont(font, ROBOTO_FONT_PATH))
    canvs = canvas.Canvas(packet, pagesize=letter)

    payment_date = invoice_data[5]
    new_date = invoice_data[6]
    monthly_fees: float = f"${invoice_data[7]}"

    payment_date_pf: str = payment_date.strftime("%b %d, %Y")
    new_date_pf: str = new_date.strftime("%b %d, %Y")

    period: str = f"{payment_date_pf} - {new_date_pf}"

    # header
    canvs.setFont(font, 11.5)
    canvs.setFillColorRGB(light_grey, light_grey, light_grey)
    canvs.drawString(240, 652, invoice_data[3])

    # invoice id, client id, & date
    canvs.setFont(font, 9.5)
    canvs.drawString(434, 785, invoice_data[0])
    canvs.drawString(434, 773, invoice_data[1])
    canvs.drawString(434, 760, invoice_data[2].strftime("%m/%d/%Y"))

    # notice message
    canvs.setFont(font, 10)
    textobject = canvs.beginText(57, 470)

    for line in invoice_data[-1]:
        textobject.textLine(line)
    
    canvs.drawText(textobject)

    # invoice details
    canvs.setFont(font, 8)
    canvs.setFillColorRGB(dark_grey, dark_grey, dark_grey)
    # monthly fee
    canvs.drawString(305, 580, invoice_data[4])
    # period
    canvs.drawString(370, 580, period)
    # amount
    canvs.drawString(517, 580, monthly_fees)

    # subtotal
    canvs.setFont(font, 9)
    canvs.drawString(517, 552, monthly_fees) 

    # total
    canvs.setFont(font, 9.5)
    canvs.drawString(57, 595, f"{invoice_data[8]} bot")
    canvs.drawString(517, 517, monthly_fees)

    canvs.save()
    packet.seek(0)

    invoice_pdf = PdfReader(packet)
    base_pdf = PdfReader(open(BASE_PDF_PATH, "rb"))
    pdf_writer = PdfWriter()

    first_page = base_pdf.pages[0]
    first_page.merge_page(invoice_pdf.pages[0])
    pdf_writer.add_page(first_page)

    invoice_name: str = f"invoices/{invoice_data[8]}-{invoice_data[0]}.pdf"

    output_stream = open(invoice_name, "wb")
    pdf_writer.write(output_stream)
    output_stream.close()
    
    return invoice_name


def line_count() -> int:
    """
    counts the lines of code in the current dir

    Returns
    -------
    `int`
        the number of lines of code
    """

    total_lines: int = 0

    for root, _, files in os.walk(os.getcwd()):
        for filename in files:

            if filename.endswith('.py'):
                file = os.path.join(root, filename)

                with open(file, mode='r', encoding='utf-8') as f:
                    all_lines = f.readlines()
                    total_lines += len(all_lines)
    return total_lines


def clear_console() -> None:
    """ clears the console """
    os.system("cls" if os.name == "nt" else "clear")
