from datetime import datetime
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Goal, Milestone, Priority
from app.template_utils import render

router = APIRouter()


@router.get("")
async def goals_page(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    goals = db.query(Goal).filter(Goal.user_id == user.id).order_by(Goal.created_at.desc()).all()
    return render(request, "goals.html", {"goals": goals})


@router.get("/{goal_id}")
async def goal_detail(goal_id: int, request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == user.id).first()
    if not goal:
        return RedirectResponse(url="/goals", status_code=303)
    return render(request, "goal_detail.html", {"goal": goal})


@router.post("/add")
async def add_goal(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    form = await request.form()
    title = form.get("title", "").strip()
    if not title:
        return render(request, "goals.html", {"error": "Title required"})
    target_date_str = form.get("target_date", "")
    priority_str = form.get("priority", "medium")
    try:
        priority = Priority(priority_str)
    except ValueError:
        priority = Priority.medium
    goal = Goal(
        user_id=user.id,
        title=title,
        description=form.get("description", "").strip() or None,
        target_date=datetime.strptime(target_date_str, "%Y-%m-%d").date() if target_date_str else None,
        priority=priority,
    )
    db.add(goal)
    db.commit()
    return RedirectResponse(url="/goals", status_code=303)


@router.post("/{goal_id}/delete")
async def delete_goal(goal_id: int, request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == user.id).first()
    if goal:
        db.delete(goal)
        db.commit()
    return RedirectResponse(url="/goals", status_code=303)


@router.post("/{goal_id}/milestone")
async def add_milestone(goal_id: int, request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == user.id).first()
    if not goal:
        return RedirectResponse(url="/goals", status_code=303)
    form = await request.form()
    title = form.get("title", "").strip()
    if not title:
        return RedirectResponse(url=f"/goals/{goal_id}", status_code=303)
    milestone = Milestone(goal_id=goal.id, title=title)
    db.add(milestone)
    db.commit()
    _update_goal_progress(goal, db)
    return RedirectResponse(url=f"/goals/{goal_id}", status_code=303)


@router.post("/milestone/{milestone_id}/toggle")
async def toggle_milestone(milestone_id: int, request: Request, db: Session = Depends(get_db)):
    milestone = db.query(Milestone).filter(Milestone.id == milestone_id).first()
    if not milestone:
        return RedirectResponse(url="/goals", status_code=303)
    goal = db.query(Goal).filter(Goal.id == milestone.goal_id).first()
    if not goal or goal.user_id != request.state.user.id:
        return RedirectResponse(url="/goals", status_code=303)
    milestone.completed = not milestone.completed
    db.commit()
    _update_goal_progress(goal, db)
    return RedirectResponse(url=f"/goals/{milestone.goal_id}", status_code=303)


def _update_goal_progress(goal: Goal, db: Session):
    total = db.query(Milestone).filter(Milestone.goal_id == goal.id).count()
    done = db.query(Milestone).filter(Milestone.goal_id == goal.id, Milestone.completed.is_(True)).count()
    goal.progress_pct = round((done / total * 100) if total > 0 else 0, 1)
    db.commit()
