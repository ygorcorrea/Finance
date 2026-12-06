from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.models.financial import BudgetBucket, Category, FlowType, PaymentMethod
from app.routes import dashboard, transactions


def seed_initial_data() -> None:
    db = SessionLocal()
    try:
        if db.scalar(select(PaymentMethod.id).limit(1)) is None:
            db.add_all(
                [
                    PaymentMethod(name="Pix", is_credit_card=False, closing_day=None),
                    PaymentMethod(name="Cartão de Débito", is_credit_card=False, closing_day=None),
                    PaymentMethod(name="Cartão de Crédito", is_credit_card=True, closing_day=1),
                    PaymentMethod(name="Transferência / TED", is_credit_card=False, closing_day=None),
                    PaymentMethod(name="Boleto", is_credit_card=False, closing_day=None),
                ]
            )

        if db.scalar(select(Category.id).limit(1)) is None:
            db.add_all(
                [
                    # Entradas
                    Category(name="Salário", bucket=BudgetBucket.METAS_20, flow_type=FlowType.ENTRADA),
                    Category(name="Renda Extra", bucket=BudgetBucket.METAS_20, flow_type=FlowType.ENTRADA),

                    # Essencial (50%)
                    Category(name="Dízimo", bucket=BudgetBucket.ESSENCIAL_50, flow_type=FlowType.SAIDA),
                    Category(name="Moradia", bucket=BudgetBucket.ESSENCIAL_50, flow_type=FlowType.SAIDA),
                    Category(name="Alimentação", bucket=BudgetBucket.ESSENCIAL_50, flow_type=FlowType.SAIDA),
                    Category(name="Saúde", bucket=BudgetBucket.ESSENCIAL_50, flow_type=FlowType.SAIDA),
                    Category(name="Educação", bucket=BudgetBucket.ESSENCIAL_50, flow_type=FlowType.SAIDA),
                    Category(name="Combustível", bucket=BudgetBucket.ESSENCIAL_50, flow_type=FlowType.SAIDA),
                    Category(name="Manutenção Carro", bucket=BudgetBucket.ESSENCIAL_50, flow_type=FlowType.SAIDA),
                    Category(name="Internet", bucket=BudgetBucket.ESSENCIAL_50, flow_type=FlowType.SAIDA),
                    Category(name="Tarifas e Seguros", bucket=BudgetBucket.ESSENCIAL_50, flow_type=FlowType.SAIDA),

                    # Estilo de Vida (30%)
                    Category(name="Enxoval", bucket=BudgetBucket.ESTILO_VIDA_30, flow_type=FlowType.SAIDA),
                    Category(name="Lazer", bucket=BudgetBucket.ESTILO_VIDA_30, flow_type=FlowType.SAIDA),
                    Category(name="Assinaturas", bucket=BudgetBucket.ESTILO_VIDA_30, flow_type=FlowType.SAIDA),
                    Category(name="Transporte", bucket=BudgetBucket.ESTILO_VIDA_30, flow_type=FlowType.SAIDA),
                    Category(name="Presentes", bucket=BudgetBucket.ESTILO_VIDA_30, flow_type=FlowType.SAIDA),
                    Category(name="Ajuda", bucket=BudgetBucket.ESTILO_VIDA_30, flow_type=FlowType.SAIDA),
                    Category(name="Viagem", bucket=BudgetBucket.ESTILO_VIDA_30, flow_type=FlowType.SAIDA),

                    # Metas e Investimentos (20%)
                    Category(name="Reserva de Emergência", bucket=BudgetBucket.METAS_20, flow_type=FlowType.SAIDA),
                    Category(name="Caixinha", bucket=BudgetBucket.METAS_20, flow_type=FlowType.SAIDA),
                    Category(name="Capitalização", bucket=BudgetBucket.METAS_20, flow_type=FlowType.SAIDA),
                    Category(name="Fundo Imobiliário", bucket=BudgetBucket.METAS_20, flow_type=FlowType.SAIDA),
                ]
            )

        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_initial_data()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception):
    return JSONResponse(status_code=500, content={"detail": "Erro interno no servidor."})


@app.get("/health")
def health_check():
    return {"status": "ok", "env": settings.app_env}


app.include_router(transactions.router)
app.include_router(dashboard.router)