import random
import string
import re
from typing import List, Any


def generate_otp(length: int = 6) -> str:
    return "".join(random.choices(string.digits, k=length))


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text.strip("-")


def paginate(items: List[Any], page: int, limit: int) -> dict:
    total  = len(items)
    offset = (page - 1) * limit
    return {
        "data":  items[offset: offset + limit],
        "total": total,
        "page":  page,
        "pages": -(-total // limit),   # ceiling division
    }


def format_currency(amount: float) -> str:
    return f"₹{amount:,.0f}"
