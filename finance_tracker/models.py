from dataclasses import dataclass
from typing import Optional

@dataclass
class Category:
    name: str
    id: Optional[int] = None

@dataclass
class Transaction:
    description: str
    amount: float
    date: str
    type: str  # 'income' or 'expense'
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    id: Optional[int] = None

@dataclass
class Budget:
    category_id: int
    amount: float
    month: str  # YYYY-MM
    id: Optional[int] = None

@dataclass
class RecurringTransaction:
    description: str
    amount: float
    category_id: int
    frequency: str  # 'daily', 'weekly', 'monthly'
    type: str
    last_posted_date: Optional[str] = None
    id: Optional[int] = None
