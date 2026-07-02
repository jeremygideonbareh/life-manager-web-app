# Life Manager — Design Spec

## Stack

- **Backend:** FastAPI (async Python)
- **Frontend:** Jinja2 server-rendered templates + HTMX for partial swaps
- **Database:** SQLite via SQLAlchemy + Alembic migrations
- **Charts:** Chart.js (CDN)
- **Auth:** JWT-based (python-jose + passlib)

## Architecture

```
Browser ←→ FastAPI (Jinja2 + HTMX endpoints)
                ↓
           SQLAlchemy ORM
                ↓
           SQLite (.db file)
```

No JS framework build step. HTMX swaps partial HTML fragments. Chart.js renders on the client from JSON data endpoints.

## Modules

### 1. Finances
- Income/expense CRUD
- Categories (customizable)
- Monthly budget with spending vs limit
- Net-worth trend chart
- CSV export

### 2. Goals
- SMART goals with title, description, target date, priority
- Milestones sub-tasks per goal
- Progress percentage (auto-calculated from milestones)
- Goal dashboard with status cards

### 3. Habits
- Good habits (build): daily check-off, streak counter
- Bad habits (break): relapse log, frequency tracking
- Calendar view of habit history
- Streak freeze / recovery logic

### 4. Health
- Daily weight log with trend line
- Water intake (glasses per day)
- Sleep hours tracking
- Mood scale (1-10) with weekly pattern

### 5. Diet
- Meal logging (type: breakfast/lunch/dinner/snack)
- Calorie tracking
- Daily / weekly calorie summary
- Food name + portion size

### 6. Dashboard
- Summary cards (total spent, active goals, habit streaks, today's calories)
- 7-day mini charts for weight, mood, calories, spending
- Quick-add forms for each module

### 7. Settings
- Profile (username, password change)
- Data export (CSV for each module)
- Theme toggle (light/dark)
- Account management

## Data Model

```
User
  id: int PK
  username: str unique
  password_hash: str
  created_at: datetime

Finance
  id: int PK
  user_id: int FK
  type: enum(income, expense)
  amount: float
  category: str
  date: date
  note: str optional
  created_at: datetime

Goal
  id: int PK
  user_id: int FK
  title: str
  description: text optional
  target_date: date optional
  priority: enum(low, medium, high)
  progress_pct: float default 0
  created_at: datetime

Milestone
  id: int PK
  goal_id: int FK
  title: str
  completed: bool default false
  due_date: date optional

Habit
  id: int PK
  user_id: int FK
  name: str
  habit_type: enum(good, bad)
  frequency: enum(daily, weekly)
  streak: int default 0
  created_at: datetime

HabitLog
  id: int PK
  habit_id: int FK
  logged_date: date
  note: str optional

HealthLog
  id: int PK
  user_id: int FK
  date: date
  weight: float optional
  water_glasses: int optional
  sleep_hours: float optional
  mood: int optional (1-10)

MealLog
  id: int PK
  user_id: int FK
  date: date
  meal_type: enum(breakfast, lunch, dinner, snack)
  food_name: str
  calories: int optional
  portion: str optional

Budget
  id: int PK
  user_id: int FK
  category: str
  monthly_limit: float
  month: str (YYYY-MM)
```

## Routes

### Auth
- `GET/POST /register`
- `GET/POST /login`
- `GET /logout`

### Dashboard
- `GET /` — main dashboard with all summaries

### Finances
- `GET /finances` — list + chart
- `POST /finances/add` — HTMX form add
- `DELETE /finances/{id}` — HTMX delete
- `GET /finances/export` — CSV download

### Goals
- `GET /goals` — list all goals
- `POST /goals/add` — create
- `GET /goals/{id}` — detail with milestones
- `POST /goals/{id}/milestone` — add milestone
- `PATCH /goals/{id}/milestone/{mid}` — toggle complete
- `DELETE /goals/{id}` — delete

### Habits
- `GET /habits` — today's habits + streaks
- `POST /habits/add` — create habit
- `POST /habits/{id}/log` — log today
- `DELETE /habits/{id}` — delete

### Health
- `GET /health` — weight trend + daily log
- `POST /health/log` — log today's data

### Diet
- `GET /diet` — today's meals + calorie summary
- `POST /diet/add` — add meal
- `DELETE /diet/{id}` — delete meal

### Settings
- `GET /settings`
- `POST /settings/profile` — update profile
- `GET /settings/export/{module}` — CSV export

## Implementation Order

1. Project scaffold (FastAPI app, config, database setup)
2. Auth (register, login, JWT middleware)
3. Base template + HTMX layout
4. Dashboard (summary cards)
5. Finances module (CRUD + chart)
6. Goals + Milestones module
7. Habits module (with streaks)
8. Health module (weight trend)
9. Diet module (calorie tracking)
10. Settings (profile, export, theme)
11. Polish (error handling, responsive, dark mode)
