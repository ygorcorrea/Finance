import enum
from datetime import date, datetime, timezone
from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class FlowType(str, enum.Enum):
    ENTRADA = "Entrada"
    SAIDA = "Saída"


class TransactionStatus(str, enum.Enum):
    PAGO_RECEBIDO = "Pago / Recebido"
    PENDENTE = "Pendente"


class BudgetBucket(str, enum.Enum):
    ESSENCIAL_50 = "Essencial (50%)"
    ESTILO_VIDA_30 = "Estilo de Vida (30%)"
    METAS_20 = "Metas e Investimentos (20%)"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class PaymentMethod(Base):
    __tablename__ = "payment_methods"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    is_credit_card: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Dia de fechamento da fatura (1 a 31), quando aplicável
    closing_day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    transactions: Mapped[list["Transaction"]] = relationship(back_populates="payment_method")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    bucket: Mapped[BudgetBucket] = mapped_column(Enum(BudgetBucket), nullable=False)
    flow_type: Mapped[FlowType] = mapped_column(Enum(FlowType), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    transactions: Mapped[list["Transaction"]] = relationship(back_populates="category")


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        Index("ix_transactions_competence", "competence_year", "competence_month"),
        Index("ix_transactions_status", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)

    # Competência calculada ou definida manualmente
    competence_month: Mapped[int] = mapped_column(Integer, nullable=False)
    competence_year: Mapped[int] = mapped_column(Integer, nullable=False)
    competence_overridden: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    flow_type: Mapped[FlowType] = mapped_column(Enum(FlowType), nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False)
    payment_method_id: Mapped[int] = mapped_column(
        ForeignKey("payment_methods.id", ondelete="RESTRICT"), nullable=False
    )

    description: Mapped[str] = mapped_column(String(140), default="", nullable=False)
    notes: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    status: Mapped[TransactionStatus] = mapped_column(
        Enum(TransactionStatus), default=TransactionStatus.PAGO_RECEBIDO, nullable=False
    )

    # Valor armazenado em centavos (ex.: R$ 778,00 -> 77800)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    category: Mapped["Category"] = relationship(back_populates="transactions")
    payment_method: Mapped["PaymentMethod"] = relationship(back_populates="transactions")