from datetime import date, timedelta
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, HealthLog
from app.template_utils import render

router = APIRouter()


@router.get("")
async def health_page(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    today = date.today()
    month_ago = today - timedelta(days=30)

    logs = db.query(HealthLog).filter(
        HealthLog.user_id == user.id,
    ).order_by(HealthLog.date.desc()).limit(30).all()

    today_log = db.query(HealthLog).filter(
        HealthLog.user_id == user.id,
        HealthLog.date == today,
    ).first()

    weight_data = db.query(HealthLog).filter(
        HealthLog.user_id == user.id,
        HealthLog.weight.isnot(None),
        HealthLog.date >= month_ago,
    ).order_by(HealthLog.date).all()

    mood_data = db.query(HealthLog).filter(
        HealthLog.user_id == user.id,
        HealthLog.mood.isnot(None),
        HealthLog.date >= month_ago,
    ).order_by(HealthLog.date).all()

    return render(request, "health.html", {
        "logs": logs,
        "today_log": today_log,
        "weight_data": weight_data,
        "mood_data": mood_data,
        "today": today,
    })


def _parse_int(value: str) -> int | None:
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _parse_float(value: str) -> float | None:
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


@router.post("/log")
async def log_health(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    form = await request.form()
    today = date.today()

    existing = db.query(HealthLog).filter(
        HealthLog.user_id == user.id,
        HealthLog.date == today,
    ).first()

    weight = _parse_float(form.get("weight"))
    water = _parse_int(form.get("water_glasses"))
    sleep = _parse_float(form.get("sleep_hours"))
    mood = _parse_int(form.get("mood"))

    if existing:
        if weight is not None:
            existing.weight = weight
        if water is not None:
            existing.water_glasses = water
        if sleep is not None:
            existing.sleep_hours = sleep
        if mood is not None:
            existing.mood = mood
    else:
        log = HealthLog(
            user_id=user.id,
            date=today,
            weight=weight,
            water_glasses=water,
            sleep_hours=sleep,
            mood=mood,
        )
        db.add(log)

    db.commit()
    return RedirectResponse(url="/health", status_code=303)
