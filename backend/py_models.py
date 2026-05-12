from pydantic import BaseModel
from typing import List

class Expense (BaseModel):
    id: int =None
    user_id: int 
    notes: str
    amount: float
    date: str
    category: str