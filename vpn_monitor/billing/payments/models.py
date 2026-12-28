import re
from dataclasses import dataclass
from datetime import date, datetime

from vpn_monitor.core.formatting import MSK

PAYMENTS_PER_PAGE = 5


@dataclass(frozen=True, slots=True)
class Payment:
    email: str
    amount: int
    paid_at: int
    admin_id: int
    message_id: int


@dataclass(frozen=True, slots=True)
class PaymentReport:
    total: int
    count: int
    clients: int
    recent: tuple[Payment, ...]
    page: int
    page_count: int


def month_start(moment: datetime) -> date:
    local = moment.astimezone(MSK)
    return date(local.year, local.month, 1)


def shift_month(month: date, offset: int) -> date:
    year, index = divmod(month.year * 12 + month.month - 1 + offset, 12)
    return date(year, index + 1, 1)


def parse_payment(value: str) -> int:
    value = value.strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,2})?", value):
        raise ValueError("Введите сумму в рублях, например 500 или 499,90.")
    rubles, _, fraction = value.partition(".")
    amount = int(rubles) * 100 + int(fraction.ljust(2, "0"))
    if amount == 0:
        raise ValueError("Сумма оплаты должна быть больше нуля.")
    return amount
