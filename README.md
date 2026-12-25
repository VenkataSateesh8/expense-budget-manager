# Expense & Budget Management System

A single-user personal finance web app built with Flask and MySQL. Record income and
expenses, set monthly and category budgets, watch a live dashboard and export reports.

> **There is no login.** Run it on your own computer. Do not expose it to a network or the internet.

## Features

- **Dashboard:** total income, expenses and balance, this month's budget and remainder,
  recent transactions, 6-month income vs expense chart, category doughnut, budget progress bars.
- **Income and expenses:** add, edit, delete and browse, with amount, category, date,
  description and payment method.
- **Categories:** predefined and custom, kept separate for income and expenses. Custom ones
  can be renamed or deleted; any category can be archived.
- **Budgets:** overall and per-category monthly budgets, warning at 80%, alert above 100%,
  duplicates blocked.
- **Transaction history:** filter by type, category and date range, search descriptions,
  sort by date or amount, pagination.
- **Reports:** monthly income, expenses and savings; category breakdown; budget vs actual; CSV export.
- **REST API** for transactions, categories, budgets, dashboard and reports.

## Technology stack

Python 3.9+, Flask 3.1, MySQL 8.0.16+, mysql-connector-python, python-dotenv,
HTML/CSS/JavaScript, Bootstrap 5.3 and Chart.js 4 (loaded from the jsDelivr CDN), pytest.

## Screenshots

The data shown is made up for the screenshots; the app ships with no transactions.

| Dashboard | Budgets |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Budgets](docs/screenshots/budgets.png) |

| Transactions | Reports |
|---|---|
| ![Transactions](docs/screenshots/transactions.png) | ![Reports](docs/screenshots/reports.png) |

## Architecture

```
Browser ── HTML pages ─┐
        └─ JSON API  ──┴─> routes ─> services (rules + SQL) ─> db.py ─> MySQL
```

Pages and API call the same service functions, so validation and calculations exist once.

```
expense-budget-manager/
├── run.py                  # development server
├── config.py               # settings from environment / .env
├── requirements.txt        # requirements-dev.txt adds pytest
├── .env.example
├── database/
│   ├── schema.sql
│   └── seed.sql            # default categories only
├── scripts/init_db.py      # creates database, tables, categories
├── app/
│   ├── __init__.py         # app factory, CSRF, error handlers
│   ├── db.py               # connection, queries, transactions
│   ├── routes/             # dashboard, transactions, categories, budgets, reports, api
│   ├── services/           # category, transaction, budget, report
│   ├── utils/              # validation, formatting, dates, CSV, errors, constants
│   ├── templates/
│   └── static/             # css/styles.css, js/app.js, js/charts.js
├── tests/
└── docs/screenshots/
```

## Database

| Table | Key columns | Rules |
|---|---|---|
| `categories` | name, type (income/expense), is_default, is_active | unique (type, name) |
| `transactions` | category_id, type, amount `DECIMAL(12,2)`, txn_date, description, payment_method | amount > 0; (category_id, type) references categories |
| `budgets` | month (1st of month), category_id (NULL = overall), amount | unique per month and category; expense categories only |

All tables have `created_at` and `updated_at`.

## Installation

### 1. Get the code and install dependencies

```bash
cd expense-budget-manager
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

### 2. Create a MySQL user

Log in as an administrator (`mysql -u root -p`) and run, choosing your own password:

```sql
CREATE USER 'expense_app'@'localhost' IDENTIFIED BY 'change-me';
GRANT ALL PRIVILEGES ON expense_manager.* TO 'expense_app'@'localhost';
GRANT ALL PRIVILEGES ON expense_manager_test.* TO 'expense_app'@'localhost';
```

If MySQL sees your connection as coming from `127.0.0.1` and refuses it (common with
Docker), create the same user for `'expense_app'@'%'`.

### 3. Configure

```bash
cp .env.example .env               # Windows: copy .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"   # paste as SECRET_KEY
```

Set `DB_PASSWORD` in `.env`. Other settings are explained in the file.

### 4. Initialise the database and run

```bash
python scripts/init_db.py
python run.py
```

Open <http://127.0.0.1:5000>. `python scripts/init_db.py --reset` deletes all data and starts over.

## Testing

```bash
python -m pytest
```

Tests run against a real MySQL database named by `TEST_DB_NAME` (default
`expense_manager_test`). **Its tables are dropped and recreated**, and the suite refuses
names that do not end in `_test`.

## REST API

Send and receive JSON. Money is returned as strings (for example `"1250.50"`).

| Method | Path | Notes |
|---|---|---|
| GET, POST | `/api/transactions` | GET accepts `type, category_id, date_from, date_to, q, sort, order, page` |
| GET, PUT, DELETE | `/api/transactions/<id>` | PUT replaces the record; type cannot change |
| GET, POST | `/api/categories` | `?type=income` or `expense` |
| PUT, DELETE | `/api/categories/<id>` | PUT accepts `name` and/or `is_active` |
| GET, POST | `/api/budgets` | `?month=YYYY-MM` |
| GET, PUT, DELETE | `/api/budgets/<id>` | omit `category_id` for the overall budget |
| GET | `/api/dashboard`, `/api/dashboard/charts` | |
| GET | `/api/reports/yearly?year=`, `/api/reports/categories?month=` | |

```bash
curl -X POST http://127.0.0.1:5000/api/transactions -H "Content-Type: application/json" \
  -d '{"type":"expense","category_id":6,"amount":"250","txn_date":"2026-01-15","payment_method":"UPI","description":"Lunch"}'
```

## How figures are calculated

- **Available balance** = all income minus all expenses.
- **Spent** for a budget = expenses dated in that month (in that category, if set).
- **Budget status:** near limit from 80% up to and including 100%; exceeded above 100%.
- Category budgets are independent of the overall budget; the app notes when they add up to more.

## Limitations

- Single user, no authentication.
- One currency per installation.
- Future-dated transactions are rejected, and there are no recurring transactions.
- Needs internet access for the Bootstrap and Chart.js CDN files.
- `python run.py` is Flask's development server, not meant for production.
- Month pickers show as plain `YYYY-MM` text boxes in browsers without `type="month"` support.

## Future enhancements

- User accounts: add a `users` table, a `user_id` column on all three tables, include it in
  unique keys and filter queries by it in the service layer.
- Recurring transactions, CSV import, multiple accounts and currencies.
- Bundled front-end assets for offline use.
