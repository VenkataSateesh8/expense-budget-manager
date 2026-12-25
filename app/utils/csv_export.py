"""CSV generation for transaction exports."""
import csv
import io

HEADER = ["ID", "Date", "Type", "Category", "Amount", "Payment Method", "Description"]


def _safe(value):
    """Stop spreadsheet programs from running user text as a formula."""
    if value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def transactions_to_csv(rows):
    buffer = io.StringIO()
    buffer.write("\ufeff")  # BOM so Excel reads UTF-8 correctly
    writer = csv.writer(buffer)
    writer.writerow(HEADER)
    for row in rows:
        writer.writerow([
            row["id"],
            row["txn_date"].isoformat(),
            row["type"].title(),
            _safe(row["category_name"]),
            f"{row['amount']:.2f}",
            row["payment_method"],
            _safe(row["description"]),
        ])
    return buffer.getvalue()
