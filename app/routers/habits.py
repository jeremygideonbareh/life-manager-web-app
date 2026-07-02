from datetime import date, timedelta
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Habit, HabitLog, HabitType, Frequency
from app.template_utils import render

router = APIRouter()


@router.get("")
async def habits_page(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    today = date.today()
    habits = db.query(Habit).filter(Habit.user_id == user.id).order_by(Habit.created_at.desc()).all()

    subq = db.query(HabitLog.habit_id).filter(
        HabitLog.logged_date == today,
    ).subquery()
    habit_status = db.query(Habit, subq.c.habit_id).outerjoin(
        subq, Habit.id == subq.c.habit_id,
    ).filter(Habit.user_id == user.id).all()

    status_list = [{"habit": h, "logged_today": sid is not None} for h, sid in habit_status]

    return render(request, "habits.html", {
        "habit_status": status_list,
        "today": today,
    })


@router.post("/add")
async def add_habit(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    form = await request.form()
    name = form.get("name", "").strip()
    if not name:
        return render(request, "habits.html", {"error": "Name required"})
    habit_type_str = form.get("habit_type", "good")
    try:
        habit_type = HabitType(habit_type_str)
    except ValueError:
        habit_type = HabitType.good
    freq_str = form.get("frequency", "daily")
    try:
        frequency = Frequency(freq_str)
    except ValueError:
        frequency = Frequency.daily
    habit = Habit(
        user_id=user.id,
        name=name,
        habit_type=habit_type,
        frequency=frequency,
    )
    db.add(habit)
    db.commit()
    return RedirectResponse(url="/habits", status_code=303)


@router.post("/{habit_id}/log")
async def log_habit(habit_id: int, request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    habit = db.query(Habit).filter(Habit.id == habit_id, Habit.user_id == user.id).first()
    if not habit:
        return RedirectResponse(url="/habits", status_code=303)
    today = date.today()
    existing = db.query(HabitLog).filter(
        HabitLog.habit_id == habit.id,
        HabitLog.logged_date == today,
    ).first()
    if not existing:
        log_entry = HabitLog(habit_id=habit.id, logged_date=today)
        db.add(log_entry)
        _update_streak(habit, db)
        db.commit()
    return RedirectResponse(url="/habits", status_code=303)


@router.post("/{habit_id}/delete")
async def delete_habit(habit_id: int, request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    habit = db.query(Habit).filter(Habit.id == habit_id, Habit.user_id == user.id).first()
    if habit:
        db.delete(habit)
        db.commit()
    return RedirectResponse(url="/habits", status_code=303)


def _update_streak(habit: Habit, db: Session):
    logs = db.query(HabitLog).filter(
        HabitLog.habit_id == habit.id,
    ).order_by(HabitLog.logged_date.desc()).limit(365).all()

    if not logs:
        habit.streak = 0
        return

    today = date.today()
    streak = 0
    check_date = today

    for log in logs:
        while check_date > log.logged_date and streak > 0:
            break
        if log.logged_date == check_date:
            streak += 1
            check_date -= timedelta(days=1)
        elif log.logged_date < check_date:
            break

    habit.streak = streak
