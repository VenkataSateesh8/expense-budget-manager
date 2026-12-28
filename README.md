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

The following instructions use **Windows PowerShell**. Run PowerShell commands from the project folder unless stated otherwise. Run SQL commands only inside the MySQL prompt (`mysql>`).

### Prerequisites

- Git
- Python 3.9+
- MySQL Server 8.0.16+ running locally (default port: `3306`)

Check that Python and Git are available:

```powershell
python --version
git --version
```

### 1. Clone the repository

Open PowerShell, navigate to the folder where you keep projects, and run:

```powershell
git clone https://github.com/VenkataSateesh8/expense-budget-manager.git
cd expense-budget-manager
```

If you have already cloned the repository, just open PowerShell in the existing project folder.

### 2. Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

When activation succeeds, the prompt starts with `(.venv)`.

If PowerShell blocks script activation, run the following for the current PowerShell process, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

Install the application and development/test dependencies:

```powershell
python -m pip install -r requirements-dev.txt
```

This includes the packages from `requirements.txt` as well as pytest.

### 4. Create a MySQL application user

Make sure the MySQL Server service is running. Open a **separate** Command Prompt or PowerShell window and log in as a MySQL administrator:

```text
mysql -u root -p
```

Enter your MySQL root password. At the `mysql>` prompt, create a dedicated application user (replace `change-me` with a strong password of your choice) and grant access to the application and test databases:

```sql
CREATE USER 'expense_app'@'localhost' IDENTIFIED BY 'change-me';
GRANT ALL PRIVILEGES ON expense_manager.* TO 'expense_app'@'localhost';
GRANT ALL PRIVILEGES ON expense_manager_test.* TO 'expense_app'@'localhost';
```

**If the user already exists:** Do not run `CREATE USER` again. Instead, set its password and apply the grants:

```sql
ALTER USER 'expense_app'@'localhost' IDENTIFIED BY 'change-me';
GRANT ALL PRIVILEGES ON expense_manager.* TO 'expense_app'@'localhost';
GRANT ALL PRIVILEGES ON expense_manager_test.* TO 'expense_app'@'localhost';
```

If your MySQL setup matches connections to `127.0.0.1` to a separate `%` host account, create or update that account too, using the **same password**:

```sql
CREATE USER 'expense_app'@'%' IDENTIFIED BY 'change-me';
GRANT ALL PRIVILEGES ON expense_manager.* TO 'expense_app'@'%';
GRANT ALL PRIVILEGES ON expense_manager_test.* TO 'expense_app'@'%';
```

If `expense_app`@ `%` already exists, use `ALTER USER 'expense_app'@'%' IDENTIFIED BY 'change-me';` instead of `CREATE USER`.

Exit the MySQL prompt when finished:

```sql
EXIT;
```

Do not type PowerShell commands such as `Copy-Item` or `python` at the `mysql>` prompt.

### 5. Create and configure the environment file

Back in the **project PowerShell window**, create your local environment file:

```powershell
Copy-Item .env.example .env
```

Generate a random Flask secret key:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Copy the generated value, then open the environment file:

```powershell
notepad .env
```

Set `SECRET_KEY` to the generated value and make sure the database settings match the MySQL user/password you configured:

```env
SECRET_KEY=paste-your-generated-secret-key-here
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=expense_app
DB_PASSWORD=change-me
DB_NAME=expense_manager
TEST_DB_NAME=expense_manager_test
```

Keep the other settings from `.env.example` unless you need to change them. Save the file and close Notepad. Use the same password for `DB_PASSWORD` as the MySQL account. Do not commit or share `.env` or your secret key.

### 6. Initialize the database

In the project PowerShell window, with `(.venv)` active, run:

```powershell
python scripts/init_db.py
```

A successful setup reports:

```text
Database 'expense_manager' is ready.
```

The script creates the application database and prepares its tables and default categories. Run it again if you need to ensure the schema is initialized; do not use `--reset` unless you intentionally want to delete existing application data.

### 7. Start the application

```powershell
python run.py
```

Keep this terminal open while using the application. Open <http://127.0.0.1:5000> in your browser. To stop the development server, press `Ctrl+C` in the terminal.

### macOS / Linux command equivalents

From the repository folder, use these commands instead of the Windows virtual-environment commands:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
cp .env.example .env
python scripts/init_db.py
python run.py
```

## Testing

With the virtual environment activated and MySQL running, run from the project folder:

```powershell
python -m pytest
```

Tests run against a real MySQL database named by `TEST_DB_NAME` (default
`expense_manager_test`). **The test suite drops and recreates tables in that test database.**
Never set `TEST_DB_NAME` to your application database or to a database containing data you need.
The suite refuses database names that do not end in `_test`.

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
