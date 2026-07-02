import os
from pathlib import Path

SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY environment variable is required. Set it before starting the app.")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24
DATABASE_PATH = str(Path(__file__).resolve().parent.parent / "life_manager.db")
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"
