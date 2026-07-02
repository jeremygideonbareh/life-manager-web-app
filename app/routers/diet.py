from datetime import date
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, MealLog, MealType
from app.template_utils import render

router = APIRouter()


def _parse_int(value: str) -> int | None:
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


@router.get("")
async def diet_page(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    today = date.today()

    meals = db.query(MealLog).filter(
        MealLog.user_id == user.id,
        MealLog.date == today,
    ).order_by(MealLog.meal_type).all()

    total_calories = sum(m.calories or 0 for m in meals)

    meal_groups = {"breakfast": [], "lunch": [], "dinner": [], "snack": []}
    for m in meals:
        meal_groups[m.meal_type.value].append(m)

    week_meals = db.query(MealLog).filter(
        MealLog.user_id == user.id,
    ).order_by(MealLog.date.desc()).limit(50).all()

    return render(request, "diet.html", {
        "meal_groups": meal_groups,
        "total_calories": total_calories,
        "today": today,
        "week_meals": week_meals,
    })


@router.post("/add")
async def add_meal(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    form = await request.form()
    meal_type_str = form.get("meal_type", "snack")
    try:
        meal_type = MealType(meal_type_str)
    except ValueError:
        return render(request, "diet.html", {"error": "Invalid meal type"})
    food_name = form.get("food_name", "").strip()
    if not food_name:
        return render(request, "diet.html", {"error": "Food name required"})
    meal = MealLog(
        user_id=user.id,
        date=date.today(),
        meal_type=meal_type,
        food_name=food_name,
        calories=_parse_int(form.get("calories")),
        portion=form.get("portion", "").strip() or None,
    )
    db.add(meal)
    db.commit()
    return RedirectResponse(url="/diet", status_code=303)


@router.post("/delete/{meal_id}")
async def delete_meal(meal_id: int, request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    meal = db.query(MealLog).filter(MealLog.id == meal_id, MealLog.user_id == user.id).first()
    if meal:
        db.delete(meal)
        db.commit()
    return RedirectResponse(url="/diet", status_code=303)
