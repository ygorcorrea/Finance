from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.financial import Category, PaymentMethod, Transaction, TransactionStatus
from app.schemas.financial import (
    CategoryCreate,
    CategoryOut,
    PaymentMethodCreate,
    PaymentMethodOut,
    TransactionCreate,
    TransactionOut,
    TransactionStatusUpdate,
)
from app.services.competence import calculate_competence

router = APIRouter(tags=["Transactions"])


@router.get("/payment-methods", response_model=list[PaymentMethodOut])
def list_payment_methods(db: Session = Depends(get_db)):
    return db.scalars(select(PaymentMethod).where(PaymentMethod.active.is_(True)).order_by(PaymentMethod.id)).all()


@router.post("/payment-methods", response_model=PaymentMethodOut, status_code=status.HTTP_201_CREATED)
def create_payment_method(payload: PaymentMethodCreate, db: Session = Depends(get_db)):
    existing = db.scalar(select(PaymentMethod).where(PaymentMethod.name == payload.name))
    if existing:
        raise HTTPException(status_code=409, detail="Forma de pagamento já cadastrada.")

    pm = PaymentMethod(
        name=payload.name,
        is_credit_card=payload.is_credit_card,
        closing_day=payload.closing_day if payload.is_credit_card else None,
    )
    db.add(pm)
    db.commit()
    db.refresh(pm)
    return pm


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.scalars(select(Category).where(Category.active.is_(True)).order_by(Category.id)).all()


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)):
    existing = db.scalar(select(Category).where(Category.name == payload.name))
    if existing:
        raise HTTPException(status_code=409, detail="Categoria já cadastrada.")

    cat = Category(name=payload.name, bucket=payload.bucket, flow_type=payload.flow_type)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.get("/transactions", response_model=list[TransactionOut])
def list_transactions(
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
    status_filter: TransactionStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    stmt = select(Transaction)
    if month is not None:
        stmt = stmt.where(Transaction.competence_month == month)
    if year is not None:
        stmt = stmt.where(Transaction.competence_year == year)
    if status_filter is not None:
        stmt = stmt.where(Transaction.status == status_filter)

    stmt = stmt.order_by(Transaction.date.desc(), Transaction.id.desc())
    txs = db.scalars(stmt).all()
    return [TransactionOut.from_model(tx) for tx in txs]


@router.post("/transactions", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db)):
    category = db.get(Category, payload.category_id)
    if not category or not category.active:
        raise HTTPException(status_code=404, detail="Categoria não encontrada ou inativa.")

    payment_method = db.get(PaymentMethod, payload.payment_method_id)
    if not payment_method or not payment_method.active:
        raise HTTPException(status_code=404, detail="Forma de pagamento não encontrada ou inativa.")

    comp_month, comp_year, overridden = calculate_competence(
        tx_date=payload.date,
        payment_method=payment_method,
        manual_month=payload.competence_month,
        manual_year=payload.competence_year,
    )

    tx = Transaction(
        date=payload.date,
        competence_month=comp_month,
        competence_year=comp_year,
        competence_overridden=overridden,
        flow_type=payload.flow_type,
        category_id=category.id,
        payment_method_id=payment_method.id,
        description=payload.description,
        notes=payload.notes,
        status=payload.status,
        amount_cents=payload.to_amount_cents(),
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return TransactionOut.from_model(tx)


@router.patch("/transactions/{transaction_id}/status", response_model=TransactionOut)
def update_transaction_status(
    transaction_id: int,
    payload: TransactionStatusUpdate,
    db: Session = Depends(get_db),
):
    tx = db.get(Transaction, transaction_id)
    if not tx:
        raise HTTPException(status_code=404, detail="Lançamento não encontrado.")

    tx.status = payload.status
    db.commit()
    db.refresh(tx)
    return TransactionOut.from_model(tx)


@router.delete("/transactions/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(transaction_id: int, db: Session = Depends(get_db)):
    tx = db.get(Transaction, transaction_id)
    if not tx:
        raise HTTPException(status_code=404, detail="Lançamento não encontrado.")

    db.delete(tx)
    db.commit()
    return None