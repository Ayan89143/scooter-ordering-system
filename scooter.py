"""Local scooter ordering demo. Run with python scooter.py."""
import sqlite3
from contextlib import closing
from pathlib import Path

from pricing import MAX_QUANTITY, MODELS, TYPES, calculate, money

# Store private files outside the repository.
DATA = Path.home() / "ScooterDemoData"


def initialise(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY,
            created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            kind TEXT NOT NULL,
            units INTEGER NOT NULL CHECK (units > 0),
            total_pence INTEGER NOT NULL CHECK (total_pence > 0),
            summary TEXT NOT NULL
        )
    """)


def summary(customer, kind, counts, amounts):
    lines = [customer, kind, ""]
    for quantity, (model, price, _) in zip(counts, MODELS):
        if quantity:
            lines.append(f"{model} x {quantity} at {money(price)} = {money(quantity * price)}")
    lines.append("-" * 40)
    for label, value in amounts.items():
        lines.append(f"{label:<15}{money(value):>25}")
    return "\n".join(lines)


def save(db, customer, kind, counts):
    """Keep the original receipt even if the prices change later."""
    amounts = calculate(kind, counts)
    text = summary(customer, kind, counts, amounts)
    with db:
        row = db.execute(
            "INSERT INTO orders (kind, units, total_pence, summary) VALUES (?, ?, ?, ?)",
            (kind, sum(counts), amounts["Total"], text),
        )
    return row.lastrowid


def export_receipt(db, order_id, folder):
    row = db.execute(
        "SELECT created, summary FROM orders WHERE id = ?", (order_id,)
    ).fetchone()
    if row is None:
        raise ValueError("Order not found.")
    text = f"SCOOTER ORDERS   #{order_id}\n{row[0]} UTC\n{row[1]}\n"
    path = folder / f"order-{order_id}.txt"
    path.write_text(text, encoding="utf-8")
    return path


def sales(db):
    return db.execute("""
        SELECT kind, COUNT(*), SUM(units), SUM(total_pence)
        FROM orders GROUP BY kind ORDER BY kind
    """).fetchall()


def ask(prompt, valid, hint):
    while True:
        value = input(prompt + ": ").strip()
        if valid(value):
            return value
        print(hint)


def number(prompt, low, high):
    def valid(value):
        return (value.isascii() and value.isdigit()
                and len(value) <= 18 and low <= int(value) <= high)

    return int(ask(prompt, valid, f"Enter a whole number from {low} to {high}."))


def valid_name(text):
    return (len(text) <= 70 and any(c.isalpha() for c in text)
            and all(c.isalpha() or c in " '-." for c in text))


def valid_phone(text):
    return text.isascii() and text.isdigit() and len(text) == 11


def customer_details():
    print("Use fictional details only. Press Enter for a demo customer.")
    name = ask("Full name", lambda s: not s or valid_name(s), "Enter a name or press Enter.")
    if not name:
        return "Demo customer"
    address = ask("Address including postcode", lambda s: 3 <= len(s) <= 150,
                  "Use 3 to 150 characters.")
    phone = ask("Phone (demo format)", valid_phone, "Enter exactly 11 digits.")
    return f"{name}\n{address}\n{phone}"


def new_order(db):
    customer = customer_details()
    for index, kind in enumerate(TYPES, 1):
        print(f"  {index}  {kind}")
    kind = TYPES[number("Customer type", 1, len(TYPES)) - 1]
    while True:
        counts = []
        for model, price, fee in MODELS:
            prompt = f"{model} ({money(price)} + {money(fee)} delivery each) - quantity"
            counts.append(number(prompt, 0, MAX_QUANTITY))
        if sum(counts):
            break
        print("Choose at least one scooter. Try again.")

    print("\nORDER PREVIEW")
    print(summary(customer, kind, counts, calculate(kind, counts)))
    answer = ask("Save order? [y/N]", lambda s: s.lower() in ("y", "n", ""),
                 "Enter y to save or n to cancel.")
    if answer.lower() == "y":
        order_id = save(db, customer, kind, counts)
        print(f"Saved order #{order_id}.")
        return order_id
    print("Cancelled. Nothing saved.")
    return None


def history(db):
    rows = db.execute(
        "SELECT id, created, kind, total_pence FROM orders ORDER BY id DESC"
    ).fetchall()
    if not rows:
        print("No saved orders yet.")
        return None
    for key, date, kind, total in rows:
        print(f"#{key:<5} {date} UTC  {kind:<18} {money(total):>15}")
    return number("Receipt ID (0 to go back)", 0, rows[0][0])


def show_sales(db):
    rows = sales(db)
    if not rows:
        print("No saved orders yet.")
        return
    print(f"{'Customer type':<19}{'Orders':>8}{'Units':>9}{'Order value':>19}")
    for kind, orders, units, total in rows:
        print(f"{kind:<19}{orders:>8}{units:>9}{money(total):>19}")
    print("-" * 55)
    print(f"{'All orders':<19}{sum(r[1] for r in rows):>8}{sum(r[2] for r in rows):>9}"
          f"{money(sum(r[3] for r in rows)):>19}")


def main():
    DATA.mkdir(exist_ok=True)
    print("SCOOTER ORDERS  |  Local demo\nData folder:", DATA)
    with closing(sqlite3.connect(DATA / "orders.db")) as db:
        initialise(db)
        while True:
            print("\n1 New order   2 Order history   3 Sales report   4 Exit")
            action = number("Choose", 1, 4)
            if action == 4:
                return
            if action == 3:
                show_sales(db)
                continue
            order_id = new_order(db) if action == 1 else history(db)
            if order_id:
                try:
                    path = export_receipt(db, order_id, DATA)
                    if action == 2:
                        print(path.read_text(encoding="utf-8"))
                    print("Receipt:", path)
                except ValueError as error:
                    print(error)
                except OSError as error:
                    print("Order saved. Retry the receipt from order history.", error)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nClosed.")
    except (sqlite3.Error, OSError) as error:
        print("Storage error:", error)
