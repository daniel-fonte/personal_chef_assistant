from dataclasses import dataclass, field

@dataclass
class UserContext:
    user_name: str
    user_id: int
    # food_allergies: list[str]