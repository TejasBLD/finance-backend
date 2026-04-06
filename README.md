# Finance Dashboard API

A role-based financial records management backend built with **FastAPI**, **SQLAlchemy**, and **SQLite**.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | FastAPI |
| ORM | SQLAlchemy 2.0 |
| Database | SQLite (via `finance.db`) |
| Auth | JWT (python-jose) |
| Validation | Pydantic v2 |
| Password hashing | passlib + bcrypt |

---

## Project Structure

```
finance-backend/
├── app/
│   ├── main.py              # App factory, routers, middleware, lifespan
│   ├── database.py          # SQLAlchemy engine, session, Base, get_db dependency
│   ├── models/
│   │   ├── user.py          # User model + Role enum (viewer/analyst/admin)
│   │   └── transaction.py   # Transaction model + TransactionType enum
│   ├── schemas/
│   │   ├── user.py          # Pydantic request/response schemas for users
│   │   └── transaction.py   # Pydantic request/response schemas for transactions
│   ├── routers/
│   │   ├── auth.py          # POST /auth/register, POST /auth/login
│   │   ├── users.py         # User management (admin only)
│   │   ├── transactions.py  # Financial records CRUD + filtering
│   │   └── dashboard.py     # Summary, trends, category breakdown
│   ├── services/
│   │   ├── user_service.py  # User CRUD, password hashing, authentication logic
│   │   └── dashboard.py     # Aggregation queries (summary, trends, categories)
│   └── dependencies/
│       └── auth.py          # JWT helpers, get_current_user, require_roles()
├── config.py                # Pydantic settings (reads from .env)
├── seed.py                  # Seeds 3 users + 19 sample transactions
├── requirements.txt
├── .env.example
└── README.md
```

---

## Roles & Permissions

| Endpoint | Viewer | Analyst | Admin |
|---|:---:|:---:|:---:|
| `GET /dashboard/summary` | ✅ | ✅ | ✅ |
| `GET /dashboard/recent` | ✅ | ✅ | ✅ |
| `GET /dashboard/categories` | ❌ | ✅ | ✅ |
| `GET /dashboard/trends` | ❌ | ✅ | ✅ |
| `GET /transactions/` | ✅ | ✅ | ✅ |
| `GET /transactions/{id}` | ✅ | ✅ | ✅ |
| `POST /transactions/` | ❌ | ❌ | ✅ |
| `PATCH /transactions/{id}` | ❌ | ❌ | ✅ |
| `DELETE /transactions/{id}` | ❌ | ❌ | ✅ |
| `GET /users/` | ❌ | ❌ | ✅ |
| `POST /users/` | ❌ | ❌ | ✅ |
| `PATCH /users/{id}` | ❌ | ❌ | ✅ |
| `GET /users/me` | ✅ | ✅ | ✅ |

---

## Setup & Run

```bash
# 1. Clone and enter the project
git clone <your-repo-url>
cd finance-backend

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy env file (optional — defaults work out of the box)
cp .env.example .env

# 5. Seed the database with sample users and transactions
python seed.py

# 6. Start the server
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`.
Interactive docs (Swagger UI) at `http://localhost:8000/docs`.

---

## Seed Credentials

After running `python seed.py`:

| Role | Email | Password |
|---|---|---|
| Admin | admin@finance.dev | admin123 |
| Analyst | analyst@finance.dev | analyst123 |
| Viewer | viewer@finance.dev | viewer123 |

---

## API Overview

### Auth
```
POST /auth/register    Register a new user (always assigned viewer role)
POST /auth/login       Login and receive a Bearer JWT token
```

### Users (Admin only)
```
GET    /users/         List all users
POST   /users/         Create a user with any role
GET    /users/me       Get current authenticated user (all roles)
GET    /users/{id}     Get a specific user
PATCH  /users/{id}     Update name, role, or active status
```

### Transactions (role-restricted)
```
GET    /transactions/          List with optional filters (all roles)
POST   /transactions/          Create a record (admin only)
GET    /transactions/{id}      Get a record (all roles)
PATCH  /transactions/{id}      Update a record (admin only)
DELETE /transactions/{id}      Soft-delete a record (admin only)
```

**Filter query params for `GET /transactions/`:**
- `type` — `income` or `expense`
- `category` — string, case-insensitive
- `date_from` / `date_to` — format `YYYY-MM-DD`
- `skip` / `limit` — pagination

### Dashboard
```
GET /dashboard/summary     Total income, expenses, net balance (all roles)
GET /dashboard/recent      Latest N transactions (all roles)
GET /dashboard/categories  Per-category totals by type (analyst + admin)
GET /dashboard/trends      Monthly income vs expense by year (analyst + admin)
```

---

## Design Decisions & Assumptions

1. **Soft delete**: Transactions are never hard-deleted. A `deleted_at` timestamp is set instead. This preserves audit history and allows future recovery.

2. **Public registration always creates a viewer**: The `POST /auth/register` endpoint is open but always assigns the `viewer` role. Admins use `POST /users/` to create analyst or admin accounts.

3. **Role enforcement via dependency injection**: FastAPI's `Depends()` system is used for all access control via `require_roles(*roles)` in `app/dependencies/auth.py`. There are no if-else role checks scattered inside route handlers.

4. **Categories are normalised to lowercase**: On create and update, category strings are `.strip().lower()` so `Groceries`, `groceries`, and `GROCERIES` all resolve to the same bucket in aggregations.

5. **SQLite for simplicity**: The assignment scope doesn't require a production database. Swapping to PostgreSQL requires only changing `DATABASE_URL` in `.env` — SQLAlchemy handles the rest.

6. **No hard user deletion**: Users can be deactivated (`is_active=False`) by an admin. Inactive users cannot log in and receive a 403 on all requests.

7. **JWT contains role**: The token payload includes `sub` (user ID) and `role`. This avoids a DB lookup on every request for role checks — the role is read directly from the token.
