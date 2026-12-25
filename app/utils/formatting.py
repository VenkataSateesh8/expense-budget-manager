"""Money/date formatting and shared template context."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal


def _group(digits, style):
    if style != "indian" or len(digits) <= 3:
        return f"{int(digits):,}"
    head, tail = digits[:-3], digits[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ",".join([head, *parts, tail])


def format_money(value, symbol="₹", grouping="indian"):
    amount = Decimal(value or 0).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    sign = "-" if amount < 0 else ""
    whole, fraction = f"{abs(amount):.2f}".split(".")
    return f"{sign}{symbol}{_group(whole, grouping)}.{fraction}"


def register_template_helpers(app):
    @app.template_filter("money")
    def money(value):
        return format_money(value, app.config["CURRENCY_SYMBOL"], app.config["NUMBER_GROUPING"])

    @app.template_filter("day")
    def day(value):
        return value.strftime("%d %b %Y")

    @app.template_filter("month_name")
    def month_name(value):
        return value.strftime("%B %Y")

    @app.context_processor
    def shared():
        return {
            "today": date.today(),
            "currency_symbol": app.config["CURRENCY_SYMBOL"],
            "locale": "en-IN" if app.config["NUMBER_GROUPING"] == "indian" else "en-US",
        }
