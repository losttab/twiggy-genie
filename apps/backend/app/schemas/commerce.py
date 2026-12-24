from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter, field_validator

from .profile import Diet

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Spice = Annotated[int, Field(ge=0, le=5)]
RestaurantId = TypeAdapter(Annotated[str, Field(pattern=r"^R[0-9]{3}$")])


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    city: Text | None = None
    cuisine: Text | None = None
    diet: Diet | None = None
    allergens: Text | list[Text] = []
    minSpice: Spice = 0
    maxSpice: Spice = 5
    minPrice: float = Field(default=0, ge=0)
    maxPrice: float = Field(default=2147483647, gt=0)
    minRating: float = Field(default=0, ge=0, le=5)
    maxEta: float = Field(default=1440, gt=0)
    availability: Literal["open", "closed", "all"] = "open"
    sort: Literal["rating", "price", "eta"] = "rating"


    @field_validator("minSpice", "maxSpice", "minPrice", "maxPrice", "minRating", "maxEta", mode="before")
    @classmethod
    def query_number(cls, value):
        # Zod uses Number(), including empty strings and exponential notation.
        if isinstance(value, str):
            value = value.strip()
            if "_" in value:
                raise ValueError("Invalid number")
            if value.lower().startswith(("0x", "0b", "0o")):
                return int(value, 0)
            return float(value or "0")
        return value


DishId = Annotated[str, Field(pattern=r"^D[0-9]{4}$")]
Quantity = Annotated[int, Field(ge=1, le=100)]
Limit = Annotated[int, Field(ge=1, le=2147483647)]


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    @field_validator("quantity", "spendingLimit", mode="before", check_fields=False)
    @classmethod
    def integer(cls, value):
        # Omitted fields use their defaults. Explicit null is invalid.
        if value is None:
            raise ValueError("Expected integer")
        return int(value) if isinstance(value, float) and value.is_integer() else value


class Add(Action):
    action: Literal["add"]
    dishId: DishId
    quantity: Quantity = 1
    spendingLimit: Limit | None = None


class Remove(Action):
    action: Literal["remove"]
    dishId: DishId


class Update(Action):
    action: Literal["update"]
    dishId: DishId
    quantity: Quantity


class Replace(Action):
    action: Literal["replace"]
    dishId: DishId
    replacementId: DishId
    quantity: Quantity | None = None


class Clear(Action):
    action: Literal["clear"]


Mutation = TypeAdapter(Annotated[Add | Remove | Update | Replace | Clear, Field(discriminator="action")])
