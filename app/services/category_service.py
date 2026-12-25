"""Category business rules."""
import mysql.connector
from mysql.connector import errorcode

from .. import db
from ..utils import validators as v
from ..utils.constants import TYPES
from ..utils.errors import ConflictError, NotFoundError, ValidationError

_USAGE = """
    SELECT c.*,
           (SELECT COUNT(*) FROM transactions t WHERE t.category_id = c.id) AS transaction_count,
           (SELECT COUNT(*) FROM budgets b WHERE b.category_id = c.id) AS budget_count
    FROM categories c
"""


def list_categories(category_type=None, active_only=False, include_id=None):
    """include_id keeps an archived category selectable while editing a record that uses it."""
    clauses, params = [], []
    if category_type:
        clauses.append("c.type = %s")
        params.append(category_type)
    if active_only:
        clauses.append("(c.is_active = TRUE OR c.id = %s)")
        params.append(include_id or 0)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    return db.query_all(f"{_USAGE}{where} ORDER BY c.type, c.is_default DESC, c.name", tuple(params))


def get_category(category_id):
    row = db.query_one(f"{_USAGE} WHERE c.id = %s", (category_id,))
    if not row:
        raise NotFoundError("Category not found.")
    return row


def _clean_name(value):
    name = " ".join(v.text(value).split())
    if not name:
        raise ValueError("Category name is required.")
    if len(name) > 60:
        raise ValueError("Category name cannot exceed 60 characters.")
    return name


def _write(sql, params):
    try:
        return db.execute(sql, params)
    except mysql.connector.IntegrityError as exc:
        if exc.errno == errorcode.ER_DUP_ENTRY:
            raise ConflictError("A category with this name already exists for that type.") from None
        raise


def create_category(data):
    def parse_type():
        value = v.text(data.get("type")).lower()
        if value not in TYPES:
            raise ValueError("Type must be income or expense.")
        return value

    values = v.collect({"name": lambda: _clean_name(data.get("name")), "type": parse_type})
    return _write("INSERT INTO categories (name, type) VALUES (%s, %s)", (values["name"], values["type"]))


def rename_category(category_id, data):
    """Only custom categories can be renamed. A category's type never changes."""
    category = get_category(category_id)
    if category["is_default"]:
        raise ConflictError("Predefined categories cannot be renamed.")
    values = v.collect({"name": lambda: _clean_name(data.get("name"))})
    _write("UPDATE categories SET name = %s WHERE id = %s", (values["name"], category_id))


def set_active(category_id, active):
    if not isinstance(active, bool):
        raise ValidationError({"is_active": "is_active must be true or false."})
    get_category(category_id)
    db.execute("UPDATE categories SET is_active = %s WHERE id = %s", (active, category_id))


def delete_category(category_id):
    in_use = "This category has transactions or budgets. Archive it instead."
    try:
        with db.transaction():
            category = db.query_one("SELECT * FROM categories WHERE id = %s FOR UPDATE", (category_id,))
            if not category:
                raise NotFoundError("Category not found.")
            if category["is_default"]:
                raise ConflictError("Predefined categories cannot be deleted. Archive it instead.")
            usage = get_category(category_id)
            if usage["transaction_count"] or usage["budget_count"]:
                raise ConflictError(in_use)
            db.execute("DELETE FROM categories WHERE id = %s", (category_id,))
    except mysql.connector.IntegrityError:
        raise ConflictError(in_use) from None


def resolve_for_record(raw_id, category_type, current_id=None):
    """Validate a category chosen for a transaction or budget. Raises ValueError."""
    category_id = v.parse_id(raw_id, "Category")
    row = db.query_one("SELECT id, type, is_active FROM categories WHERE id = %s", (category_id,))
    if not row or row["type"] != category_type:
        raise ValueError(f"Select a valid {category_type} category.")
    if not row["is_active"] and category_id != current_id:
        raise ValueError("That category is archived.")
    return category_id
