import argparse
import sys
from finance_tracker.database import init_db
from finance_tracker import manager

def main():
    init_db()
    manager.process_recurring_transactions()

    parser = argparse.ArgumentParser(description="Finance Tracker CLI")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Add transaction
    add_parser = subparsers.add_parser("add", help="Add a new transaction")
    add_parser.add_argument("--description", required=True, help="Transaction description")
    add_parser.add_argument("--amount", type=float, required=True, help="Transaction amount")
    add_parser.add_argument("--type", choices=['income', 'expense'], required=True, help="Transaction type")
    add_parser.add_argument("--category", help="Category name")
    add_parser.add_argument("--date", help="Date (YYYY-MM-DD), defaults to today")

    # List transactions
    list_parser = subparsers.add_parser("list", help="List recent transactions")
    list_parser.add_argument("--limit", type=int, default=10, help="Number of transactions to show")

    # Search transactions
    search_parser = subparsers.add_parser("search", help="Search transactions")
    search_parser.add_argument("--query", help="Keyword in description")
    search_parser.add_argument("--start-date", help="Start date (YYYY-MM-DD)")
    search_parser.add_argument("--end-date", help="End date (YYYY-MM-DD)")
    search_parser.add_argument("--category", help="Category name")

    # Category management
    cat_parser = subparsers.add_parser("category", help="Manage categories")
    cat_sub = cat_parser.add_subparsers(dest="subcommand")
    cat_sub.add_parser("list", help="List all categories")
    cat_add = cat_sub.add_parser("add", help="Add a new category")
    cat_add.add_argument("name", help="Category name")

    # Budget management
    budget_parser = subparsers.add_parser("budget", help="Manage budgets")
    budget_sub = budget_parser.add_subparsers(dest="subcommand")
    budget_set = budget_sub.add_parser("set", help="Set a budget for a category")
    budget_set.add_argument("--category", required=True)
    budget_set.add_argument("--amount", type=float, required=True)
    budget_set.add_argument("--month", required=True, help="YYYY-MM")
    budget_report = budget_sub.add_parser("report", help="View budget report")
    budget_report.add_argument("--month", required=True, help="YYYY-MM")

    # Recurring transactions
    rec_parser = subparsers.add_parser("recurring", help="Manage recurring transactions")
    rec_sub = rec_parser.add_subparsers(dest="subcommand")
    rec_add = rec_sub.add_parser("add", help="Add a recurring transaction")
    rec_add.add_argument("--description", required=True)
    rec_add.add_argument("--amount", type=float, required=True)
    rec_add.add_argument("--type", choices=['income', 'expense'], required=True)
    rec_add.add_argument("--category", required=True)
    rec_add.add_argument("--frequency", choices=['daily', 'weekly', 'monthly'], required=True)

    # Reporting
    report_parser = subparsers.add_parser("report", help="View financial reports")
    report_sub = report_parser.add_subparsers(dest="subcommand")
    report_monthly = report_sub.add_parser("monthly", help="Monthly summary")
    report_monthly.add_argument("--month", required=True, help="YYYY-MM")

    args = parser.parse_args()

    if args.command == "add":
        manager.add_transaction(args.description, args.amount, args.type, args.category, args.date)
        print("Transaction added successfully.")

    elif args.command == "list":
        transactions = manager.list_transactions(args.limit)
        print(f"{'ID':<4} {'Date':<12} {'Description':<20} {'Amount':<10} {'Type':<10} {'Category':<10}")
        print("-" * 70)
        for t in transactions:
            print(f"{t.id:<4} {t.date:<12} {t.description:<20} {t.amount:<10.2f} {t.type:<10} {str(t.category_name):<10}")

    elif args.command == "search":
        transactions = manager.search_transactions(args.query, args.start_date, args.end_date, args.category)
        print(f"{'ID':<4} {'Date':<12} {'Description':<20} {'Amount':<10} {'Type':<10} {'Category':<10}")
        print("-" * 70)
        for t in transactions:
            print(f"{t.id:<4} {t.date:<12} {t.description:<20} {t.amount:<10.2f} {t.type:<10} {str(t.category_name):<10}")

    elif args.command == "category":
        if args.subcommand == "list":
            categories = manager.list_categories()
            for cat in categories:
                print(f"{cat.id}: {cat.name}")
        elif args.subcommand == "add":
            manager.add_category(args.name)
            print(f"Category '{args.name}' added.")

    elif args.command == "budget":
        if args.subcommand == "set":
            manager.set_budget(args.category, args.amount, args.month)
            print("Budget set.")
        elif args.subcommand == "report":
            rows = manager.get_budget_report(args.month)
            print(f"{'Category':<15} {'Budget':<10} {'Spent':<10} {'Remaining':<10}")
            print("-" * 50)
            for row in rows:
                name, budget, spent = row
                spent = spent or 0
                remaining = budget - spent
                print(f"{name:<15} {budget:<10.2f} {spent:<10.2f} {remaining:<10.2f}")

    elif args.command == "recurring":
        if args.subcommand == "add":
            manager.add_recurring_transaction(args.description, args.amount, args.type, args.category, args.frequency)
            print("Recurring transaction added.")

    elif args.command == "report":
        if args.subcommand == "monthly":
            rows = manager.get_monthly_summary(args.month)
            print(f"Summary for {args.month}:")
            for row in rows:
                print(f"{row[0].capitalize()}: {row[1]:.2f}")

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
