from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.financial import BudgetBucket, FlowType, Transaction, TransactionStatus


def get_dashboard_summary(db: Session, month: int, year: int) -> dict:
    stmt = (
        select(Transaction)
        .options(joinedload(Transaction.category), joinedload(Transaction.payment_method))
        .where(
            Transaction.competence_month == month,
            Transaction.competence_year == year,
        )
    )
    rows = db.scalars(stmt).all()

    paid_income_cents = 0
    paid_expense_cents = 0
    pending_income_cents = 0
    pending_expense_cents = 0

    bucket_expense_cents = {
        BudgetBucket.ESSENCIAL_50: 0,
        BudgetBucket.ESTILO_VIDA_30: 0,
        BudgetBucket.METAS_20: 0,
    }
    category_totals: dict[str, dict] = {}

    for tx in rows:
        is_paid = tx.status == TransactionStatus.PAGO_RECEBIDO

        if tx.flow_type == FlowType.ENTRADA:
            if is_paid:
                paid_income_cents += tx.amount_cents
            else:
                pending_income_cents += tx.amount_cents
        else:
            # Regra: status "Pendente" não entra no total de saída efetivado
            if is_paid:
                paid_expense_cents += tx.amount_cents
                bucket = tx.category.bucket
                bucket_expense_cents[bucket] = bucket_expense_cents.get(bucket, 0) + tx.amount_cents

                cat_name = tx.category.name
                if cat_name not in category_totals:
                    category_totals[cat_name] = {
                        "category": cat_name,
                        "bucket": bucket.value,
                        "amount_cents": 0,
                    }
                category_totals[cat_name]["amount_cents"] += tx.amount_cents
            else:
                pending_expense_cents += tx.amount_cents

    current_balance_cents = paid_income_cents - paid_expense_cents

    buckets_summary = []
    for bucket in (
        BudgetBucket.ESSENCIAL_50,
        BudgetBucket.ESTILO_VIDA_30,
        BudgetBucket.METAS_20,
    ):
        spent_cents = bucket_expense_cents[bucket]
        pct_of_income = (
            round((spent_cents / paid_income_cents) * 100, 2) if paid_income_cents > 0 else 0.0
        )
        buckets_summary.append(
            {
                "bucket": bucket.value,
                "spent_cents": spent_cents,
                "spent": round(spent_cents / 100, 2),
                "pct_of_income": pct_of_income,
            }
        )

    categories_list = sorted(
        [
            {
                "category": item["category"],
                "bucket": item["bucket"],
                "amount_cents": item["amount_cents"],
                "amount": round(item["amount_cents"] / 100, 2),
                "pct_of_income": (
                    round((item["amount_cents"] / paid_income_cents) * 100, 2)
                    if paid_income_cents > 0
                    else 0.0
                ),
            }
            for item in category_totals.values()
        ],
        key=lambda x: x["amount_cents"],
        reverse=True,
    )

    return {
        "month": month,
        "year": year,
        "total_income_cents": paid_income_cents,
        "total_income": round(paid_income_cents / 100, 2),
        "total_expense_cents": paid_expense_cents,
        "total_expense": round(paid_expense_cents / 100, 2),
        "current_balance_cents": current_balance_cents,
        "current_balance": round(current_balance_cents / 100, 2),
        "pending_income_cents": pending_income_cents,
        "pending_income": round(pending_income_cents / 100, 2),
        "pending_expense_cents": pending_expense_cents,
        "pending_expense": round(pending_expense_cents / 100, 2),
        "buckets_50_30_20": buckets_summary,
        "by_category": categories_list,
    }