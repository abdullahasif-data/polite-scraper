"""Normalize raw text and validate the finished record."""
import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class Book(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    title: str = Field(min_length=1)
    product_url: str = Field(pattern=r"^https://")
    price_text: str = Field(min_length=1)
    price_gbp: float = Field(ge=0, allow_inf_nan=False)
    availability_text: str = Field(min_length=1)
    rating_text: str = Field(pattern=r"^(One|Two|Three|Four|Five)$")
    description: Optional[str] = None
    source_page: str = Field(pattern=r"^https://")
    fetched_at: str


def parse_price(text):
    match = re.fullmatch(r"\s*£\s*(\d+(?:\.\d{1,2})?)\s*", text or "")
    return float(match.group(1)) if match else None


def validate(raw):
    """Return the clean record, or raise ValueError."""
    datetime.strptime(raw["fetched_at"], "%Y-%m-%dT%H:%M:%SZ")
    return Book(**raw, price_gbp=parse_price(raw["price_text"])).model_dump()
