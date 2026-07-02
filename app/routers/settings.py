import csv
from io import StringIO
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Finance, Goal, Habit, HealthLog, MealLog
from app.auth import hash_password, verify_password
from app.template_utils import render

router = APIRouter()


@router.get("")
async def settings_page(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    return render(request, "settings.html", {"user": user})


@router.post("/profile")
async def update_profile(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    form = await request.form()
    username = form.get("username", "").strip()
    current_pw = form.get("current_password", "")
    new_pw = form.get("new_password", "")

    if username and username != user.username:
        existing = db.query(User).filter(User.username == username).first()
        if existing:
            return render(request, "settings.html", {"user": user, "error": "Username taken"})
        user.username = username

    if current_pw and new_pw:
        if not verify_password(current_pw, user.password_hash):
            return render(request, "settings.html", {"user": user, "error": "Current password incorrect"})
        if len(new_pw) < 8:
            return render(request, "settings.html", {"user": user, "error": "New password must be at least 8 characters"})
        user.password_hash = hash_password(new_pw)

    db.commit()
    return render(request, "settings.html", {"user": user, "success": "Profile updated"})


@router.get("/export/{module}")
async def export_module(module: str, request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    models_map = {
        "finances": (Finance, ["Type", "Amount", "Category", "Date", "Note"], lambda r: [r.type.value, float(r.amount), r.category, r.date, r.note or ""]),
        "goals": (Goal, ["Title", "Description", "Target Date", "Priority", "Progress%", "Created"], lambda r: [r.title, r.description or "", r.target_date or "", r.priority.value, r.progress_pct, r.created_at]),
        "habits": (Habit, ["Name", "Type", "Frequency", "Streak", "Created"], lambda r: [r.name, r.habit_type.value, r.frequency.value, r.streak, r.created_at]),
        "health": (HealthLog, ["Date", "Weight", "Water", "Sleep", "Mood"], lambda r: [r.date, r.weight or "", r.water_glasses or "", r.sleep_hours or "", r.mood or ""]),
        "diet": (MealLog, ["Date", "Meal Type", "Food", "Calories", "Portion"], lambda r: [r.date, r.meal_type.value, r.food_name, r.calories or "", r.portion or ""]),
    }
    if module not in models_map:
        return RedirectResponse(url="/settings", status_code=303)
    model_cls, headers, row_fn = models_map[module]
    records = db.query(model_cls).filter(model_cls.user_id == user.id).order_by(model_cls.id.desc()).all()
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    for r in records:
        writer.writerow(row_fn(r))
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={module}.csv"},
    )
