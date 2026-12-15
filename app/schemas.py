from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from .domain import decimal_value


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChallengeIn(StrictModel):
    wallet: str = Field(min_length=32, max_length=44)


class VerifyIn(StrictModel):
    challenge_id: str = Field(min_length=36, max_length=36)
    signature: str = Field(min_length=80, max_length=90)


class AlertIn(StrictModel):
    asset_id: str = Field(min_length=36, max_length=36)
    direction: Literal["premium", "discount", "absolute"] = "absolute"
    threshold_pct: str = "1.0"
    hysteresis_pct: str = "0.1"
    cooldown_seconds: int = Field(300, ge=60, le=86400)

    @field_validator("threshold_pct", "hysteresis_pct")
    @classmethod
    def decimals(cls, value):
        d = decimal_value(value)
        if d < 0 or d > 100 or d.as_tuple().exponent < -6:
            raise ValueError("Expected decimal from 0 to 100 with at most 6 fractional digits")
        return format(d, "f")

    @model_validator(mode="after")
    def valid_band(self):
        if Decimal(self.threshold_pct) <= 0 or Decimal(self.hysteresis_pct) >= Decimal(self.threshold_pct):
            raise ValueError("0 <= hysteresis < threshold <= 100")
        return self


class AssetIn(StrictModel):
    symbol: str = Field(pattern=r"^[A-Za-z0-9.-]{1,32}$")
    name: str = Field(min_length=1, max_length=160)
    mint: str = Field(min_length=32, max_length=44)
    rwa_id: str = Field(pattern=r"^[a-z0-9-]{1,100}$")
    reference_symbol: str = Field(pattern=r"^[A-Z][A-Z0-9.-]{0,14}$")
    units_per_token: str
    ratio_review_url: str = Field(pattern=r"^https://[^\s]{1,490}$")

    @field_validator("units_per_token")
    @classmethod
    def ratio(cls, value):
        d = decimal_value(value, positive=True)
        if d < Decimal("0.000000000001") or d > Decimal("1000000"):
            raise ValueError("Unsupported units ratio")
        return format(d, "f")
