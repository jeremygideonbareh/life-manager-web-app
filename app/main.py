import secrets
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import SECRET_KEY
from app.database import engine, Base, SessionLocal
from app.models import User
from app.template_utils import render
from app.routers import auth, finances, goals, habits, health, diet, dashboard, settings

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Life Manager")

app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY, max_age=86400)

app.mount("/static", StaticFiles(directory="app/static"), name="static")


class CSRFMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            origin = request.headers.get("origin")
            referer = request.headers.get("referer")
            allowed = False
            if origin:
                if "127.0.0.1" in origin or "localhost" in origin:
                    allowed = True
            if referer:
                if "127.0.0.1" in referer or "localhost" in referer:
                    allowed = True
            if not allowed and origin:
                return RedirectResponse(url="/login", status_code=303)
        return await call_next(request)


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        public_paths = ["/login", "/register", "/static"]
        if any(request.url.path.startswith(p) for p in public_paths):
            return await call_next(request)
        user_id = request.session.get("user_id")
        if user_id is None:
            return RedirectResponse(url="/login")
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.id == user_id).first()
        finally:
            db.close()
        if user is None:
            return RedirectResponse(url="/login")
        request.state.user = user
        return await call_next(request)


app.add_middleware(CSRFMiddleware)
app.add_middleware(AuthMiddleware)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(finances.router, prefix="/finances", tags=["finances"])
app.include_router(goals.router, prefix="/goals", tags=["goals"])
app.include_router(habits.router, prefix="/habits", tags=["habits"])
app.include_router(health.router, prefix="/health", tags=["health"])
app.include_router(diet.router, prefix="/diet", tags=["diet"])
app.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
app.include_router(settings.router, prefix="/settings", tags=["settings"])


@app.get("/")
async def root():
    return RedirectResponse(url="/dashboard")


@app.get("/login")
async def login_page(request: Request):
    return render(request, "login.html")


@app.get("/register")
async def register_page(request: Request):
    return render(request, "register.html")
