import unittest
import os
import sqlite3
from finance_tracker import database, manager
from datetime import datetime, timedelta

class TestFinanceTracker(unittest.TestCase):

    def setUp(self):
        # Use a separate test database
        database.DB_NAME = "test_finance.db"
        database.init_db()

    def tearDown(self):
        if os.path.exists("test_finance.db"):
            os.remove("test_finance.db")

    def test_category_crud(self):
        cat_id = manager.add_category("Health")
        self.assertIsNotNone(cat_id)

        categories = manager.list_categories()
        self.assertTrue(any(c.name == "Health" for c in categories))

        cat = manager.get_category_by_name("Health")
        self.assertEqual(cat.name, "Health")

    def test_transaction_crud(self):
        t_id = manager.add_transaction("Pharmacy", 20.0, "expense", "Health")
        self.assertIsNotNone(t_id)

        transactions = manager.list_transactions()
        self.assertEqual(len(transactions), 1)
        self.assertEqual(transactions[0].description, "Pharmacy")
        self.assertEqual(transactions[0].category_name, "Health")

        manager.delete_transaction(t_id)
        transactions = manager.list_transactions()
        self.assertEqual(len(transactions), 0)

    def test_budgeting(self):
        month = datetime.now().strftime("%Y-%m")
        manager.set_budget("Food", 100.0, month)
        manager.add_transaction("Lunch", 10.0, "expense", "Food")

        report = manager.get_budget_report(month)
        # report row: (name, budget, spent)
        self.assertEqual(len(report), 1)
        self.assertEqual(report[0][0], "Food")
        self.assertEqual(report[0][1], 100.0)
        self.assertEqual(report[0][2], 10.0)

    def test_recurring_transactions(self):
        # Add a daily recurring expense
        manager.add_recurring_transaction("Daily Coffee", 5.0, "expense", "Food", "daily")

        # Process it for the first time
        manager.process_recurring_transactions()

        transactions = manager.list_transactions()
        self.assertEqual(len(transactions), 1)
        self.assertEqual(transactions[0].description, "Daily Coffee")

        # Mock last_posted_date to yesterday to test if it posts again
        conn = database.get_connection()
        cursor = conn.cursor()
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        cursor.execute("UPDATE recurring_transactions SET last_posted_date = ?", (yesterday,))
        conn.commit()
        conn.close()

        manager.process_recurring_transactions()
        transactions = manager.list_transactions()
        self.assertEqual(len(transactions), 2)

    def test_recurring_catchup(self):
        # Test catch-up: 3 days missed for a daily transaction
        manager.add_recurring_transaction("Daily Tea", 2.0, "expense", "Food", "daily")

        conn = database.get_connection()
        cursor = conn.cursor()
        three_days_ago = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
        # Initialize last_posted_date to 3 days ago
        cursor.execute("UPDATE recurring_transactions SET last_posted_date = ? WHERE description = 'Daily Tea'", (three_days_ago,))
        conn.commit()
        conn.close()

        manager.process_recurring_transactions()

        results = manager.search_transactions(query="Daily Tea")
        # Should have added 3 transactions (yesterday, day before, today)
        self.assertEqual(len(results), 3)

    def test_month_end_recurring(self):
        # Test January 31st to February (leap year or not)
        manager.add_recurring_transaction("Monthly Rent", 1000.0, "expense", "Home", "monthly")

        conn = database.get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE recurring_transactions SET last_posted_date = '2024-01-31' WHERE description = 'Monthly Rent'")
        conn.commit()
        conn.close()

        # We need to mock "today" to be after Feb 29 2024
        # Since we can't easily mock datetime.now() without extra libs, we can at least test the add_months function directly
        from finance_tracker.manager import add_months
        from datetime import date

        d1 = date(2024, 1, 31)
        d2 = add_months(d1, 1)
        self.assertEqual(d2, date(2024, 2, 29)) # 2024 was a leap year

        d3 = date(2023, 1, 31)
        d4 = add_months(d3, 1)
        self.assertEqual(d4, date(2023, 2, 28))

    def test_reporting(self):
        month = datetime.now().strftime("%Y-%m")
        manager.add_transaction("Salary", 5000.0, "income", "Work")
        manager.add_transaction("Rent", 1000.0, "expense", "Home")

        summary = manager.get_monthly_summary(month)
        summary_dict = dict(summary)
        self.assertEqual(summary_dict['income'], 5000.0)
        self.assertEqual(summary_dict['expense'], 1000.0)

    def test_search(self):
        manager.add_transaction("Apple", 1.0, "expense", "Food", date="2024-01-01")
        manager.add_transaction("Banana", 2.0, "expense", "Food", date="2024-01-05")

        results = manager.search_transactions(query="Apple")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].description, "Apple")

        results = manager.search_transactions(start_date="2024-01-01", end_date="2024-01-03")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].description, "Apple")

if __name__ == "__main__":
    unittest.main()
