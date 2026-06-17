"""Application configuration and constants.

No secret is hard-coded as a committed value: SESSION_SECRET is read from the
environment, with a clearly-marked development fallback so local runs work out of
the box. A real deploy must set SESSION_SECRET (and the seed passwords) via env.
"""
import os
from pathlib import Path
from typing import NamedTuple

# Repo root (one level up from app/).
BASE_DIR = Path(__file__).resolve().parent.parent

# SQLite single-file database (techstack.md). DATABASE_URL can be overridden via
# env so a container can point it at a persistent volume.
DB_PATH = BASE_DIR / "app.db"
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DB_PATH}")

# Where finalized PDFs are written and served from. The PDF is the permanent
# record, so this directory must survive across runs (mount a volume in prod).
PDF_DIR = Path(os.environ.get("PDF_DIR", BASE_DIR / "generated_pdfs"))

# Session cookie signing key. Dev fallback only — override in production.
SESSION_SECRET = os.environ.get("SESSION_SECRET", "dev-only-insecure-secret-change-me")


class SeedAccount(NamedTuple):
    name: str
    email: str
    # Dev fallback password; override per-account via env in a real deploy.
    password_env: str
    default_password: str

    @property
    def password(self) -> str:
        return os.environ.get(self.password_env, self.default_password)


# The three seeded team accounts (prd.md target audience). One shared role.
SEED_ACCOUNTS: tuple[SeedAccount, ...] = (
    SeedAccount("Andrew", "andrew@windbrook.example", "SEED_PW_ANDREW", "changeme-andrew"),
    SeedAccount("Rebecca", "rebecca@windbrook.example", "SEED_PW_REBECCA", "changeme-rebecca"),
    SeedAccount("Maryann", "maryann@windbrook.example", "SEED_PW_MARYANN", "changeme-maryann"),
)
