from datetime import date, datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Numeric, Boolean, Text, Date, DateTime, Enum,
    ForeignKey, UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base

import enum


class FinanceType(str, enum.Enum):
    income = "income"
    expense = "expense"


class MealType(str, enum.Enum):
    breakfast = "breakfast"
    lunch = "lunch"
    dinner = "dinner"
    snack = "snack"


class Frequency(str, enum.Enum):
    daily = "daily"
    weekly = "weekly"


class Priority(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"


class HabitType(str, enum.Enum):
    good = "good"
    bad = "bad"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(80), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    finances = relationship("Finance", back_populates="user", cascade="all, delete-orphan")
    goals = relationship("Goal", back_populates="user", cascade="all, delete-orphan")
    habits = relationship("Habit", back_populates="user", cascade="all, delete-orphan")
    health_logs = relationship("HealthLog", back_populates="user", cascade="all, delete-orphan")
    meal_logs = relationship("MealLog", back_populates="user", cascade="all, delete-orphan")
    budgets = relationship("Budget", back_populates="user", cascade="all, delete-orphan")


class Finance(Base):
    __tablename__ = "finances"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    type = Column(Enum(FinanceType), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    category = Column(String(100), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    note = Column(Text, nullable=True)

    user = relationship("User", back_populates="finances")


class Goal(Base):
    __tablename__ = "goals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    target_date = Column(Date, nullable=True)
    priority = Column(Enum(Priority), default=Priority.medium, nullable=False)
    progress_pct = Column(Float, default=0.0, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="goals")
    milestones = relationship("Milestone", back_populates="goal", cascade="all, delete-orphan", lazy="selectin")


class Milestone(Base):
    __tablename__ = "milestones"

    id = Column(Integer, primary_key=True, index=True)
    goal_id = Column(Integer, ForeignKey("goals.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    completed = Column(Boolean, default=False, nullable=False)
    due_date = Column(Date, nullable=True)

    goal = relationship("Goal", back_populates="milestones")


class Habit(Base):
    __tablename__ = "habits"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    habit_type = Column(Enum(HabitType), nullable=False)
    frequency = Column(Enum(Frequency), default=Frequency.daily, nullable=False)
    streak = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="habits")
    logs = relationship("HabitLog", back_populates="habit", cascade="all, delete-orphan")


class HabitLog(Base):
    __tablename__ = "habit_logs"

    id = Column(Integer, primary_key=True, index=True)
    habit_id = Column(Integer, ForeignKey("habits.id"), nullable=False, index=True)
    logged_date = Column(Date, nullable=False, index=True)

    __table_args__ = (
        UniqueConstraint("habit_id", "logged_date", name="uq_habit_log"),
    )

    habit = relationship("Habit", back_populates="logs")


class HealthLog(Base):
    __tablename__ = "health_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    weight = Column(Float, nullable=True)
    water_glasses = Column(Integer, nullable=True)
    sleep_hours = Column(Float, nullable=True)
    mood = Column(Integer, nullable=True)

    __table_args__ = (
        UniqueConstraint("user_id", "date", name="uq_health_log_user_date"),
    )

    user = relationship("User", back_populates="health_logs")


class MealLog(Base):
    __tablename__ = "meal_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    meal_type = Column(Enum(MealType), nullable=False)
    food_name = Column(String(200), nullable=False)
    calories = Column(Integer, nullable=True)
    portion = Column(String(100), nullable=True)

    user = relationship("User", back_populates="meal_logs")


class Budget(Base):
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    category = Column(String(100), nullable=False)
    monthly_limit = Column(Float, nullable=False)
    month = Column(Date, nullable=False)

    __table_args__ = (
        UniqueConstraint("user_id", "category", "month", name="uq_budget_user_cat_month"),
    )

    user = relationship("User", back_populates="budgets")
