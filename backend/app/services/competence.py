import calendar
from datetime import date

from app.models.financial import PaymentMethod


def _add_months(year: int, month: int, delta_months: int) -> tuple[int, int]:
    total_months = (year * 12 + (month - 1)) + delta_months
    new_year = total_months // 12
    new_month = (total_months % 12) + 1
    return new_year, new_month


def calculate_competence(
    tx_date: date,
    payment_method: PaymentMethod | None,
    manual_month: int | None = None,
    manual_year: int | None = None,
) -> tuple[int, int, bool]:
    """
    Retorna (competence_month, competence_year, competence_overridden).
    - Se o usuário informou mês/ano manualmente, respeita e marca como overridden.
    - Se for cartão de crédito com closing_day e o dia da compra >= closing_day
      (ajustado ao último dia do mês, ex.: fev), empurra para o mês seguinte.
    """
    if manual_month is not None and manual_year is not None:
        return manual_month, manual_year, True

    year = tx_date.year
    month = tx_date.month

    if payment_method and payment_method.is_credit_card and payment_method.closing_day:
        last_day_of_month = calendar.monthrange(year, month)[1]
        effective_closing_day = min(payment_method.closing_day, last_day_of_month)
        if tx_date.day >= effective_closing_day:
            year, month = _add_months(year, month, 1)

    return month, year, False