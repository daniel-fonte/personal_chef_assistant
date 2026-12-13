from pydantic import BaseModel, Field

class IngredientSchema(BaseModel):
    name: str
    quantity: str = Field(description="Quantity with unit, e.g. 250 g, 2 xícaras, a gosto")

class RecipeSchema(BaseModel):
    name: str
    summary: str
    servings: int | None = None

    preparation_time: str | None = None
    cooking_time: str | None = None
    total_time: str | None = None

    difficulty: str | None = None

    ingredients: list[IngredientSchema]
    instructions: list[str] = Field(description="Preparation steps in order, one step per item")

    suggestions: list[str] = Field(default_factory=list)
