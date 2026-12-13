from pydantic import BaseModel, Field

class NutrientSchema(BaseModel):
    name: str = Field(description="Nutrient name, e.g. Valor Energético, Proteínas, Sódio")
    amount: float = Field(description="Amount per serving")
    unit: str = Field(description="kcal, g or mg")
    daily_value: float | None = Field(default=None, description="% Daily Value; null when there is no reference")

class NutritionAnalysisSchema(BaseModel):
    servings: int | None = None
    nutrients: list[NutrientSchema]
