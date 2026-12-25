from datetime import date
from decimal import Decimal

TYPES = ("income", "expense")

PAYMENT_METHODS = (
    "Cash", "UPI", "Credit Card", "Debit Card",
    "Bank Transfer", "Digital Wallet", "Cheque", "Other",
)

MIN_DATE = date(2000, 1, 1)
MAX_AMOUNT = Decimal("9999999999.99")  # limit of DECIMAL(12, 2)
BUDGET_WARNING_PERCENT = 80
BUDGET_YEARS_AHEAD = 5
