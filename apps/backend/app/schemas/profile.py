from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator


Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
Allergen = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class Profile(BaseModel):
    """Public fields returned by GET, including city-only evaluation profiles."""

    address: str | None
    city: str
    diet: Diet
    allergens: list[str]
    budget: int
    lat: float | None
    lng: float | None


class EvaluationProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)

    city: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    diet: Diet
    allergens: list[Allergen] = Field(max_length=50)
    budget: int = Field(gt=0, le=2_147_483_647)

    @field_validator("budget", mode="before")
    @classmethod
    def integer_json_number(cls, value: object) -> object:
        # JSON numbers like 500.0 pass Zod's integer check in Express.
        return int(value) if isinstance(value, float) and value.is_integer() else value

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(value.lower() for value in values))


class ProfileUpdate(EvaluationProfile):
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def paired_coordinates(self) -> Self:
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Both coordinates are required together")
        return self
