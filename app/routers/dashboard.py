from datetime import date, timedelta
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import User, Finance, Goal, Habit, HabitLog, HealthLog, MealLog
from app.template_utils import render

router = APIRouter()


@router.get("")
async def dashboard(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    today = date.today()
    month_ago = today - timedelta(days=30)
    month_start = today.replace(day=1)

    total_expenses = db.query(func.sum(Finance.amount)).filter(
        Finance.user_id == user.id,
        Finance.type == "expense",
        Finance.date >= month_start,
    ).scalar() or 0

    total_income = db.query(func.sum(Finance.amount)).filter(
        Finance.user_id == user.id,
        Finance.type == "income",
        Finance.date >= month_start,
    ).scalar() or 0

    active_goals = db.query(Goal).filter(
        Goal.user_id == user.id,
    ).count()

    subq = db.query(HabitLog.habit_id).filter(
        HabitLog.logged_date == today,
    ).subquery()
    habits_today = db.query(Habit).outerjoin(
        subq, Habit.id == subq.c.habit_id
    ).filter(
        Habit.user_id == user.id,
        subq.c.habit_id.is_(None),
    ).count()

    health_log = db.query(HealthLog).filter(
        HealthLog.user_id == user.id,
        HealthLog.date == today,
    ).first()

    meals_today = db.query(func.sum(MealLog.calories)).filter(
        MealLog.user_id == user.id,
        MealLog.date == today,
    ).scalar() or 0

    weight_logs = db.query(HealthLog).filter(
        HealthLog.user_id == user.id,
        HealthLog.weight.isnot(None),
        HealthLog.date >= month_ago,
    ).order_by(HealthLog.date).all()

    mood_logs = db.query(HealthLog).filter(
        HealthLog.user_id == user.id,
        HealthLog.mood.isnot(None),
        HealthLog.date >= month_ago,
    ).order_by(HealthLog.date).all()

    recent_goals = db.query(Goal).filter(Goal.user_id == user.id).order_by(Goal.created_at.desc()).limit(5).all()

    return render(request, "dashboard.html", {
        "total_expenses": float(total_expenses),
        "total_income": float(total_income),
        "active_goals": active_goals,
        "habits_today_remaining": habits_today,
        "calories_today": int(meals_today),
        "health_log": health_log,
        "weight_logs": weight_logs,
        "mood_logs": mood_logs,
        "recent_goals": recent_goals,
    })
