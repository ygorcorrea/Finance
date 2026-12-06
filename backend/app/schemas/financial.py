from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.financial import BudgetBucket, FlowType, TransactionStatus


class PaymentMethodCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    is_credit_card: bool = False
    closing_day: int | None = Field(default=None, ge=1, le=31)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if not cleaned:
            raise ValueError("Nome inválido.")
        return cleaned

    @model_validator(mode="after")
    def validate_closing_day(self):
        if self.is_credit_card and self.closing_day is None:
            raise ValueError("Cartão de crédito exige closing_day entre 1 e 31.")
        return self


class PaymentMethodOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    is_credit_card: bool
    closing_day: int | None
    active: bool


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    bucket: BudgetBucket
    flow_type: FlowType

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if not cleaned:
            raise ValueError("Nome da categoria inválido.")
        return cleaned


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    bucket: BudgetBucket
    flow_type: FlowType
    active: bool


class TransactionCreate(BaseModel):
    date: date
    flow_type: FlowType
    category_id: int = Field(..., gt=0)
    payment_method_id: int = Field(..., gt=0)
    description: str = Field(default="", max_length=140)
    notes: str = Field(default="", max_length=255)
    status: TransactionStatus = TransactionStatus.PAGO_RECEBIDO

    # Aceita valor decimal em reais (ex.: 778.00) e converte com segurança para centavos
    amount: Decimal = Field(..., gt=Decimal("0"), max_digits=12, decimal_places=2)

    # Opcional: se informado, trava a competência manualmente
    competence_month: int | None = Field(default=None, ge=1, le=12)
    competence_year: int | None = Field(default=None, ge=2000, le=2100)

    @field_validator("description", "notes")
    @classmethod
    def clean_text(cls, v: str) -> str:
        return v.strip()

    @model_validator(mode="after")
    def validate_manual_competence(self):
        has_month = self.competence_month is not None
        has_year = self.competence_year is not None
        if has_month != has_year:
            raise ValueError("Informe competence_month e competence_year juntos ou omita ambos.")
        return self

    def to_amount_cents(self) -> int:
        quantized = self.amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return int(quantized * 100)


class TransactionStatusUpdate(BaseModel):
    status: TransactionStatus


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    date: date
    competence_month: int
    competence_year: int
    competence_overridden: bool
    flow_type: FlowType
    category_id: int
    payment_method_id: int
    description: str
    notes: str
    status: TransactionStatus
    amount_cents: int
    amount: float

    @classmethod
    def from_model(cls, tx) -> "TransactionOut":
        return cls(
            id=tx.id,
            date=tx.date,
            competence_month=tx.competence_month,
            competence_year=tx.competence_year,
            competence_overridden=tx.competence_overridden,
            flow_type=tx.flow_type,
            category_id=tx.category_id,
            payment_method_id=tx.payment_method_id,
            description=tx.description,
            notes=tx.notes,
            status=tx.status,
            amount_cents=tx.amount_cents,
            amount=round(tx.amount_cents / 100, 2),
        )