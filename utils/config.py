from typing import NamedTuple
from types import MappingProxyType


class ClientActionOptions(NamedTuple):
    archive_or_restore: str
    change_monthly_plan: str


class PaymentOptions(NamedTuple):
    cashapp: str
    crypto: str


class MonthlyPaymentPlans(NamedTuple):
    one_month: int
    three_months: int
    six_months: int


class TicketOption(NamedTuple):
    option_id: int
    option_name: str
    option_emoji: str
    ticket_name: str


class BotConfig:
    TOKEN            : str = ""

    PREFIX           : str = "k "
    SEPARATOR        : str = "-"
    MAX_CACHED_MSGS  : int = 1000
    DUMP_QUERY       : str = "pg_dump kirby > kirby.sql"
    ACTIVITY_MSG     : str = ""
    CURRENCY         : str = "$"

    MAIN_GUILD       : int    = 705778500782653473


class AsyncpgConfig:
    HOST     : str = "localhost"
    USER     : str = "postgres"
    PASSWRD  : str = ""
    DB_NAME  : str = "kirby"


class CooldownConfig:
    RATE           : float  = 1.0
    PER            : float  = 2.0
    IMMUNE_USERS   : frozenset = frozenset({700937948421685362})


class Roles:
    DEV          : int = 906656381115973632
    CLIENT       : int = 1054485213083869274
    PREV_CLIENT  : int = 1204877635864498186

    DONATOR      : int = 1070202745765777469
    BACKER       : int = 1072791283871002654
    TOP_DONATOR  : int = 1072792726417981492

    ARCHIVED     : int = 1205085626849034241
    UPDATES      : int = 1157999143038484520
    VANITY       : int = 1100738312542617671


class Channels:
    TICKET_CATEGORY  : int = 1066848157918576651
    TICKETS          : int = 998868431396937788

    DB_LOGS          : int = 1135572450269212813
    ACTION_LOGS      : int = 1217779456836374609
    PAYMENT_LOGS     : int = 1135567067886649374

    ANNOUNCEMENTS    : int = 1035594238307598458
    CHAT             : int = 1272487743628247100


class Owners:
    ELIAS  : int = 700937948421685362


class Emojis:
    # unicode emojis
    FORM             : str = u"\U0001f5d2"
    DESKTOP_STATS    : str = u"\U0001F5A5"
    MOBILE_STATS     : str = u"\U0001F4F1"
    WEB_STATS        : str = u"\U0001F578"

    # custom emojis
    SUCCESS          : str = "<:succ:1284877052025114660>"
    ERROR            : str = "<:fail:1284877024887836824>"
    WARNING          : str = "<:wrn:1284877038359941161>"
    LOADING          : str = "<a:loading:938545251105243147>"

    STOP             : str = "<:stop:1284876896198459392>"
    NEXT_PAGE        : str = "<:next:1284876879605534741> "
    PREVIOUS_PAGE    : str = "<:prev:1284876868624977991>"
    FIRST_PAGE       : str = "<:first:1284876842591064131>"
    LAST_PAGE        : str = "<:last:1284876854150565979>"

    TICKET           : str = "<:ticket:1284876540135477380>"
    FAQ              : str = "<:faq:1284876507013054526>"
    PAYMENT_METHODS  : str = "<:payments:1284876466152018002>"
    UPDATES          : str = "<:updates:1284876195577466984>"

    MONEY            : str = "<a:money2:1284876790371975249>"
    CRYPTO           : str = "<:x_crypto:1146471954233172130>"
    BTC              : str = "<:x_btc:969622967640268870>"
    LTC              : str = "<:x_ltc:1097127707046842458>"
    ETH              : str = "<:x_eth:969622140309622885>"
    TRX              : str = "<:x_trx:1149057410338656276>"
    USDT             : str = "<:x_usdt:969622012878270544>"
    PAYPAL           : str = "<:x_pp:1072509136996151306>"
    CASHAPP          : str = "<:x_ca:1072511568211890216>"
    NITRO            : str = "<:x_nitro:1102980085474152488>"
    ROBUX            : str = "<:x_rbx:1194678694313201775>"

    BOOST            : str = "<:boostheart:906898503773597696>"
    BOOST_BADGE      : str = "<:boost:906895528023949372>"

    CPU              : str = "<:cpu:1284875455715082321>"
    MEMORY           : str = "<:mem:1284876054825271296>"
    LATENCY          : str = "<:latency:1284876082952278027>"
    OS               : str = "<:unix:1284876816158556250>"
    CMDS             : str = "<:cmds:1284876760327913623>"
    LINES            : str = "<:nvim:1284998335974866946>"
    SYSTEM           : str = "<:y_bot:970262956371746818>"

    PARTNER          : str = "<:y_partner:1102980424860438549>"
    EARLY_SUPPORTER  : str = "<:y_early_supporter:1102979889411412098>"
    HS_BALANCE       : str = "<:y_hypesquad_balance:1102979933254455377>"
    HS_BRAVERY       : str = "<:y_hypesquad_bravery:1102979965001146445>"
    HS_BRILLIANCE    : str = "<:y_hypesquad_brilliance:1102979990460571648>"
    VERIFIED_BOT_DEV : str = "<:y_dev:938545234105745438>"
    ACTIVE_DEV       : str = "<:y_active_dev:1102979718749360228>"
    BUG_HUNTER       : str = "<:y_bug_hunter:1102979736751329363>"
    BUG_HUNTER_LVL_2 : str = "<:y_bug_hunter2:1102979754979766373>"
    LOSER            : str = "<:y_mod:1102980505449795635>"


class HexCodes:
    THEME       : int = int("ff7dc9", 16)
    TRANSPARENT : int = int("2b2d31", 16)
    SPOTIFY     : int = int("1DB954", 16)
    BOOSTER     : int = int("fe89ff", 16)
    CASHAPP     : int = int("2ed823", 16)
    BTC         : int = int("f87922", 16)
    ETH         : int = int("2f3146", 16)
    LTC         : int = int("d4d3d3", 16)
    USDT        : int = int("34ac85", 16)


class TicketConfig:
    PAYMENT_OPTIONS : PaymentOptions = PaymentOptions(cashapp="cashapp", crypto="crypto")
    MONTHLY_PLANS   : MonthlyPaymentPlans = MonthlyPaymentPlans(one_month=1, three_months=3, six_months=6)

    ACTION_OPTIONS  : ClientActionOptions = ClientActionOptions(
                                                archive_or_restore="archive or restore",
                                                change_monthly_plan="change monthly fees plan"
                                                )

    TKT_OPTIONS     : MappingProxyType[TicketOption] = MappingProxyType({
                                "bot_order": TicketOption(
                                    option_id=1,
                                    option_name="purchase a custom bot",
                                    option_emoji=Emojis.SYSTEM,
                                    ticket_name="bot order"
                                    ),

                                "bot_changes": TicketOption(
                                    option_id=2,
                                    option_name="request changes to a custom bot",
                                    option_emoji=Emojis.SYSTEM,
                                    ticket_name="bot changes"
                                    ),

                                "bot_issues": TicketOption(
                                    option_id=3,
                                    option_name="report issues with a custom bot",
                                    option_emoji=Emojis.SYSTEM,
                                    ticket_name="bot issues"
                                    ),

                                "fees": TicketOption(
                                    option_id=4,
                                    option_name="pay monthly fees",
                                    option_emoji=Emojis.MONEY,
                                    ticket_name="fees"
                                    ),

                                "donation": TicketOption(
                                    option_id=5,
                                    option_name="donate",
                                    option_emoji=Emojis.MONEY,
                                    ticket_name="donation"
                                    ),

                                "inquiry": TicketOption(
                                    option_id=6,
                                    option_name="inquiry or general help",
                                    option_emoji=Emojis.TICKET,
                                    ticket_name="inquiry"
                                    )
                                })


class InvoiceConfig:
    FONT            : str = "Roboto"
    LIGHT_GREY      : float = 0.529
    DARK_GREY       : float = 0.329

    MONTHS_MAPPING  : MappingProxyType = MappingProxyType({
                            1: (4.34, "Monthly"),
                            3: (13.0, "Trimonthly"),
                            6: (26.0, "Semiannual")
                            })


class PaymentMethods:
    CASHAPP         : str = "$bunniebvby"
    USDT_TRC_ADDR   : str = "TRD4Mjvus6dE4qemZ9DFneJcPJTk4Ky67U"
    TRC_ADDR        : str = "TRD4Mjvus6dE4qemZ9DFneJcPJTk4Ky67U"
    USDT_ERC_ADDR   : str = "0x19010e753a27d936e4f0f00317d8ad2d5179ce6a"
    ETH_ADDR        : str = "0x19010e753a27d936e4f0f00317d8ad2d5179ce6a"
    BTC_ADDR        : str = "19G1vJkERkQvsNAGnJrqN4VLkzBUPGsa1S"
    LTC_ADDR        : str = "LPk8L3GzGb1YEFwpPfNb9tA63i69bzzSNU"

    METHODS_MAPPING : MappingProxyType = MappingProxyType({
        Emojis.CASHAPP: CASHAPP,
        Emojis.USDT: [
            f"{USDT_TRC_ADDR}                **(trc-20)**",
            f"{USDT_ERC_ADDR}     **(erc-20)**"
            ],
        Emojis.ETH: ETH_ADDR,
        Emojis.BTC: BTC_ADDR,
        Emojis.LTC: LTC_ADDR
            })


class Links:
    BOTS_INVITE      : str    = "https://discord.gg/YxkSp5fKG3"
    DOCS_LINK        : str    = "https://eli6s.gitbook.io/docs"
    RESTORE_LINK     : str    = "https://eli6s.gitbook.io/docs/reference/client-guide/restoring-an-archived-bot-or-website"
    ARCHIVE_LINK     : str    = "https://eli6s.gitbook.io/docs/reference/client-guide/archiving-an-active-bot-or-website"


bot_config = BotConfig()
asyncpg_config = AsyncpgConfig()
cooldown_config = CooldownConfig()
tkt_config = TicketConfig()

roles_config = Roles()
channels_config = Channels()
owners_config = Owners()

emojis_config = Emojis()
hexcodes_config = HexCodes()
invoice_config = InvoiceConfig()

payment_methods_config = PaymentMethods()
links_config = Links()
