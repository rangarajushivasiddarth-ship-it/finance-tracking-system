import calendar
from datetime import datetime, timedelta
from .database import get_connection
from .models import Transaction, Category, Budget, RecurringTransaction

def add_category(name):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        conn.commit()
        return cursor.lastrowid
    except Exception as e:
        print(f"Error adding category: {e}")
        return None
    finally:
        conn.close()

def list_categories():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM categories")
    rows = cursor.fetchall()
    conn.close()
    return [Category(id=row[0], name=row[1]) for row in rows]

def get_category_by_name(name):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM categories WHERE name = ?", (name,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return Category(id=row[0], name=row[1])
    return None

def add_transaction(description, amount, type, category_name=None, date=None):
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")

    category_id = None
    if category_name:
        category = get_category_by_name(category_name)
        if not category:
            category_id = add_category(category_name)
        else:
            category_id = category.id

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO transactions (description, amount, date, type, category_id)
        VALUES (?, ?, ?, ?, ?)
    """, (description, amount, date, type, category_id))
    conn.commit()
    transaction_id = cursor.lastrowid
    conn.close()
    return transaction_id

def list_transactions(limit=10):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT t.id, t.description, t.amount, t.date, t.type, c.name, t.category_id
        FROM transactions t
        LEFT JOIN categories c ON t.category_id = c.id
        ORDER BY t.date DESC
        LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()

    transactions = []
    for row in rows:
        t = Transaction(
            id=row[0],
            description=row[1],
            amount=row[2],
            date=row[3],
            type=row[4],
            category_id=row[6],
            category_name=row[5]
        )
        transactions.append(t)
    return transactions

def delete_transaction(transaction_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
    conn.commit()
    conn.close()

# Reporting and Search logic
def get_monthly_summary(month):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT type, SUM(amount)
        FROM transactions
        WHERE strftime('%Y-%m', date) = ?
        GROUP BY type
    """, (month,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def search_transactions(query=None, start_date=None, end_date=None, category_name=None):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
        SELECT t.id, t.description, t.amount, t.date, t.type, c.name, t.category_id
        FROM transactions t
        LEFT JOIN categories c ON t.category_id = c.id
        WHERE 1=1
    """
    params = []

    if query:
        sql += " AND t.description LIKE ?"
        params.append(f"%{query}%")
    if start_date:
        sql += " AND t.date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND t.date <= ?"
        params.append(end_date)
    if category_name:
        sql += " AND c.name = ?"
        params.append(category_name)

    sql += " ORDER BY t.date DESC"

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    transactions = []
    for row in rows:
        t = Transaction(
            id=row[0],
            description=row[1],
            amount=row[2],
            date=row[3],
            type=row[4],
            category_id=row[6],
            category_name=row[5]
        )
        transactions.append(t)
    return transactions

# Budgeting logic
def set_budget(category_name, amount, month):
    category = get_category_by_name(category_name)
    if not category:
        category_id = add_category(category_name)
    else:
        category_id = category.id

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO budgets (category_id, amount, month)
        VALUES (?, ?, ?)
        ON CONFLICT(category_id, month) DO UPDATE SET amount = excluded.amount
    """, (category_id, amount, month))
    conn.commit()
    conn.close()

def get_budget_report(month):
    conn = get_connection()
    cursor = conn.cursor()
    # Join budgets with categories and sum transactions for that category and month
    cursor.execute("""
        SELECT c.name, b.amount,
               (SELECT SUM(t.amount) FROM transactions t
                WHERE t.category_id = b.category_id
                AND strftime('%Y-%m', t.date) = b.month
                AND t.type = 'expense') as spent
        FROM budgets b
        JOIN categories c ON b.category_id = c.id
        WHERE b.month = ?
    """, (month,))
    rows = cursor.fetchall()
    conn.close()
    return rows

# Recurring transactions logic
def add_recurring_transaction(description, amount, type, category_name, frequency):
    category = get_category_by_name(category_name)
    if not category:
        category_id = add_category(category_name)
    else:
        category_id = category.id

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO recurring_transactions (description, amount, type, category_id, frequency)
        VALUES (?, ?, ?, ?, ?)
    """, (description, amount, type, category_id, frequency))
    conn.commit()
    conn.close()

def add_months(sourcedate, months):
    month = sourcedate.month - 1 + months
    year = sourcedate.year + month // 12
    month = month % 12 + 1
    day = min(sourcedate.day, calendar.monthrange(year, month)[1])
    return sourcedate.replace(year=year, month=month, day=day)

def process_recurring_transactions():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, description, amount, type, category_id, frequency, last_posted_date
        FROM recurring_transactions
    """)
    recurring = cursor.fetchall()

    today = datetime.now().date()

    for r in recurring:
        r_id, desc, amount, r_type, cat_id, freq, last_date_str = r

        if last_date_str:
            last_date = datetime.strptime(last_date_str, "%Y-%m-%d").date()
        else:
            last_date = None

        if last_date is None:
            # Post the first occurrence today
            cursor.execute("""
                INSERT INTO transactions (description, amount, date, type, category_id)
                VALUES (?, ?, ?, ?, ?)
            """, (desc, amount, today.strftime("%Y-%m-%d"), r_type, cat_id))
            cursor.execute("""
                UPDATE recurring_transactions SET last_posted_date = ? WHERE id = ?
            """, (today.strftime("%Y-%m-%d"), r_id))
            continue

        next_date = last_date
        while True:
            if freq == 'daily':
                next_date = next_date + timedelta(days=1)
            elif freq == 'weekly':
                next_date = next_date + timedelta(weeks=1)
            elif freq == 'monthly':
                next_date = add_months(next_date, 1)

            if next_date <= today:
                # Add transaction
                cursor.execute("""
                    INSERT INTO transactions (description, amount, date, type, category_id)
                    VALUES (?, ?, ?, ?, ?)
                """, (desc, amount, next_date.strftime("%Y-%m-%d"), r_type, cat_id))

                # Update last_posted_date
                cursor.execute("""
                    UPDATE recurring_transactions SET last_posted_date = ? WHERE id = ?
                """, (next_date.strftime("%Y-%m-%d"), r_id))
            else:
                break

    conn.commit()
    conn.close()
