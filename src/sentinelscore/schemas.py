"""Strict request/response contracts for the scoring API."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Binary = Field(ge=0, le=1)


class Application(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")  # no type coercion, no unknown fields
    income: float = Field(ge=0, le=1)
    name_email_similarity: float = Field(ge=0, le=1)
    prev_address_months_count: int
    current_address_months_count: int
    customer_age: int = Field(ge=0, le=120)
    days_since_request: float
    intended_balcon_amount: float
    payment_type: str = Field(max_length=10)
    zip_count_4w: int
    velocity_6h: float
    velocity_24h: float
    velocity_4w: float
    bank_branch_count_8w: int
    date_of_birth_distinct_emails_4w: int
    employment_status: str = Field(max_length=10)
    credit_risk_score: int
    email_is_free: int = Binary
    housing_status: str = Field(max_length=10)
    phone_home_valid: int = Binary
    phone_mobile_valid: int = Binary
    bank_months_count: int
    has_other_cards: int = Binary
    proposed_credit_limit: float
    foreign_request: int = Binary
    source: str = Field(max_length=20)
    session_length_in_minutes: float
    device_os: str = Field(max_length=20)
    keep_alive_session: int = Binary
    device_distinct_emails_8w: int


class Driver(BaseModel):
    feature: str
    contribution: float


class ScoreResponse(BaseModel):
    fraud_probability: float
    decision: Literal["APPROVE", "REVIEW"]
    threshold_version: str
    latency_ms: float
    top_drivers: list[Driver]
