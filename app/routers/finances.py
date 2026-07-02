import csv
from datetime import date, datetime
from io import StringIO
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse, StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import User, Finance, FinanceType
from app.template_utils import render

router = APIRouter()


def _parse_date(value: str) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def _parse_float(value: str) -> float | None:
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


@router.get("")
async def finances_page(
    request: Request,
    db: Session = Depends(get_db),
    month: str | None = None,
):
    user: User = request.state.user
    today = date.today()
    month = month or today.strftime("%Y-%m")
    year, m = month.split("-")
    start_date = date(int(year), int(m), 1)
    if int(m) == 12:
        end_date = date(int(year) + 1, 1, 1)
    else:
        end_date = date(int(year), int(m) + 1, 1)

    records = db.query(Finance).filter(
        Finance.user_id == user.id,
        Finance.date >= start_date,
        Finance.date < end_date,
    ).order_by(Finance.date.desc()).all()

    total_income = db.query(func.sum(Finance.amount)).filter(
        Finance.user_id == user.id,
        Finance.type == FinanceType.income,
        Finance.date >= start_date,
        Finance.date < end_date,
    ).scalar() or 0

    total_expenses = db.query(func.sum(Finance.amount)).filter(
        Finance.user_id == user.id,
        Finance.type == FinanceType.expense,
        Finance.date >= start_date,
        Finance.date < end_date,
    ).scalar() or 0

    categories = db.query(
        Finance.category,
        func.sum(Finance.amount).label("total"),
    ).filter(
        Finance.user_id == user.id,
        Finance.type == FinanceType.expense,
        Finance.date >= start_date,
        Finance.date < end_date,
    ).group_by(Finance.category).all()

    return render(request, "finances.html", {
        "records": records,
        "total_income": float(total_income),
        "total_expenses": float(total_expenses),
        "categories": categories,
        "month": month,
        "today": today,
    })


@router.post("/add")
async def add_finance(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    form = await request.form()

    type_str = form.get("type")
    try:
        ftype = FinanceType(type_str)
    except ValueError:
        return render(request, "finances.html", {"error": "Invalid type"})

    amount = _parse_float(form.get("amount"))
    if amount is None or amount <= 0:
        return render(request, "finances.html", {"error": "Valid amount required"})

    category = form.get("category", "").strip()
    if not category:
        return render(request, "finances.html", {"error": "Category required"})

    record_date = _parse_date(form.get("date"))
    if record_date is None:
        return render(request, "finances.html", {"error": "Valid date required"})

    record = Finance(
        user_id=user.id,
        type=ftype,
        amount=amount,
        category=category,
        date=record_date,
        note=form.get("note", "").strip() or None,
    )
    db.add(record)
    db.commit()
    return RedirectResponse(url="/finances", status_code=303)


@router.post("/delete/{finance_id}")
async def delete_finance(finance_id: int, request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    record = db.query(Finance).filter(Finance.id == finance_id, Finance.user_id == user.id).first()
    if record:
        db.delete(record)
        db.commit()
    return RedirectResponse(url="/finances", status_code=303)


@router.get("/export")
async def export_finances(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    records = db.query(Finance).filter(Finance.user_id == user.id).order_by(Finance.date.desc()).all()
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Type", "Amount", "Category", "Date", "Note"])
    for r in records:
        writer.writerow([r.type.value, float(r.amount), r.category, r.date, r.note or ""])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=finances.csv"},
    )
