"""
Seed script — creates an admin user and sample transactions for testing.

Usage:
    python seed.py

Safe to run multiple times (skips existing records).
"""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from datetime import date
from app.database import SessionLocal, Base, engine
from app.models.user import User, Role
from app.models.transaction import Transaction, TransactionType
from app.services.user_service import hash_password, get_user_by_email

Base.metadata.create_all(bind=engine)

ADMIN_EMAIL = "admin@finance.dev"
ANALYST_EMAIL = "analyst@finance.dev"
VIEWER_EMAIL = "viewer@finance.dev"

SAMPLE_TRANSACTIONS = [
    {"amount": 5000.00, "type": TransactionType.income,  "category": "salary",      "date": date(2024, 1, 31), "notes": "January salary"},
    {"amount": 5000.00, "type": TransactionType.income,  "category": "salary",      "date": date(2024, 2, 29), "notes": "February salary"},
    {"amount": 5000.00, "type": TransactionType.income,  "category": "salary",      "date": date(2024, 3, 31), "notes": "March salary"},
    {"amount":  800.00, "type": TransactionType.income,  "category": "freelance",   "date": date(2024, 2, 15), "notes": "Website project"},
    {"amount":  300.00, "type": TransactionType.income,  "category": "freelance",   "date": date(2024, 3, 10), "notes": "Logo design"},
    {"amount": 1200.00, "type": TransactionType.expense, "category": "rent",        "date": date(2024, 1, 5),  "notes": "January rent"},
    {"amount": 1200.00, "type": TransactionType.expense, "category": "rent",        "date": date(2024, 2, 5),  "notes": "February rent"},
    {"amount": 1200.00, "type": TransactionType.expense, "category": "rent",        "date": date(2024, 3, 5),  "notes": "March rent"},
    {"amount":  250.00, "type": TransactionType.expense, "category": "groceries",   "date": date(2024, 1, 12)},
    {"amount":  275.00, "type": TransactionType.expense, "category": "groceries",   "date": date(2024, 2, 18)},
    {"amount":  310.00, "type": TransactionType.expense, "category": "groceries",   "date": date(2024, 3, 20)},
    {"amount":   89.99, "type": TransactionType.expense, "category": "utilities",   "date": date(2024, 1, 20), "notes": "Electricity"},
    {"amount":   95.00, "type": TransactionType.expense, "category": "utilities",   "date": date(2024, 2, 20), "notes": "Electricity"},
    {"amount":   45.00, "type": TransactionType.expense, "category": "transport",   "date": date(2024, 1, 8)},
    {"amount":   60.00, "type": TransactionType.expense, "category": "transport",   "date": date(2024, 3, 14)},
    {"amount":  120.00, "type": TransactionType.expense, "category": "dining",      "date": date(2024, 2, 10)},
    {"amount":   15.99, "type": TransactionType.expense, "category": "subscriptions","date": date(2024, 1, 1),  "notes": "Netflix"},
    {"amount":   15.99, "type": TransactionType.expense, "category": "subscriptions","date": date(2024, 2, 1),  "notes": "Netflix"},
    {"amount":   15.99, "type": TransactionType.expense, "category": "subscriptions","date": date(2024, 3, 1),  "notes": "Netflix"},
]


def seed():
    db = SessionLocal()
    try:
        # ── Users ────────────────────────────────────────────────────────────
        users_to_create = [
            {"email": ADMIN_EMAIL,   "name": "Admin User",   "role": Role.admin,   "password": "admin123"},
            {"email": ANALYST_EMAIL, "name": "Analyst User", "role": Role.analyst, "password": "analyst123"},
            {"email": VIEWER_EMAIL,  "name": "Viewer User",  "role": Role.viewer,  "password": "viewer123"},
        ]

        created_users = {}
        for u in users_to_create:
            existing = get_user_by_email(db, u["email"])
            if existing:
                print(f"  skip  user: {u['email']} (already exists)")
                created_users[u["email"]] = existing
            else:
                user = User(
                    email=u["email"],
                    name=u["name"],
                    role=u["role"],
                    hashed_password=hash_password(u["password"]),
                )
                db.add(user)
                db.flush()
                created_users[u["email"]] = user
                print(f"  created user: {u['email']}  role={u['role'].value}")

        db.commit()

        # ── Transactions ─────────────────────────────────────────────────────
        admin = created_users[ADMIN_EMAIL]
        existing_count = db.query(Transaction).count()

        if existing_count > 0:
            print(f"  skip  transactions ({existing_count} already exist)")
        else:
            for t in SAMPLE_TRANSACTIONS:
                txn = Transaction(**t, created_by=admin.id)
                db.add(txn)
            db.commit()
            print(f"  created {len(SAMPLE_TRANSACTIONS)} sample transactions")

        print("\nSeed complete.")
        print(f"\n  Admin:   {ADMIN_EMAIL}   / admin123")
        print(f"  Analyst: {ANALYST_EMAIL} / analyst123")
        print(f"  Viewer:  {VIEWER_EMAIL}  / viewer123")

    finally:
        db.close()


if __name__ == "__main__":
    seed()
