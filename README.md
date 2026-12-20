# Finance Tracker
A hackathon project ! 
A robust CLI-based finance tracking system to manage income, expenses, budgets, and recurring transactions.

## Features

- **Transaction Management**: Add, list, and delete transactions with descriptions, amounts, and dates.
- **Category Management**: Organize transactions into custom categories.
- **Budgeting**: Set monthly budget goals per category and track your progress.
- **Recurring Transactions**: Automatically handle transactions that repeat daily, weekly, or monthly.
- **Reporting**: Get monthly summaries of income vs. expenses and category-wise spending.
- **Search and Filtering**: Search for transactions by keywords, date ranges, or categories.
- **SQLite Backend**: All data is stored locally in a SQLite database for reliability and persistence.

## Installation

```bash
pip install -r requirements.txt # If any dependencies are added later
```

## Usage

```bash
python3 main.py --help
```

### Examples

Add an expense:
```bash
python3 main.py add --description "Grocery" --amount 50 --category "Food" --type expense
```

Set a budget:
```bash
python3 main.py budget set --category "Food" --amount 200 --month 2024-05
```

View report:
```bash
python3 main.py report monthly --month 2024-05
```
