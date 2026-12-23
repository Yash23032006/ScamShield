from decimal import Decimal
from pydantic import BaseModel, Field, field_validator

class TransactionAnalysisRequest(BaseModel):

    recipient_upi_id: str = Field(
        min_length=1,
        max_length=320
    )

    recipient_name: str = Field(
        default="",
        max_length=100
    )

    amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2
    )

    purpose: str = Field(
        default="",
        max_length=200
    )

    payment_message: str = Field(
        default="",
        max_length=1000
    )

    @field_validator(
        "recipient_upi_id",
        "recipient_name",
        "purpose",
        "payment_message"
    )
    @classmethod
    def strip_text(cls, value):
        return value.strip()