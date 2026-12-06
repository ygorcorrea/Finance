from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.dashboard import get_dashboard_summary

router = APIRouter(tags=["Dashboard"])


@router.get("/dashboard")
def dashboard(
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000, le=2100),
    db: Session = Depends(get_db),
):
    return get_dashboard_summary(db=db, month=month, year=year)