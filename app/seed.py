"""Idempotent seeding of the three team accounts (prd.md target audience).

One shared role this slice — anyone logged in can see and do everything. Re-running
is safe: existing emails are skipped.
"""
from app import db as db_module
from app.config import SEED_ACCOUNTS
from app.models import User
from app.security import hash_password


def run() -> None:
    # Resolve SessionLocal at call time so a test-swapped factory is honored.
    db = db_module.SessionLocal()
    try:
        for account in SEED_ACCOUNTS:
            exists = db.query(User).filter(User.email == account.email).first()
            if exists is not None:
                continue
            db.add(
                User(
                    name=account.name,
                    email=account.email,
                    password_hash=hash_password(account.password),
                )
            )
        db.commit()
    finally:
        db.close()
