from fastapi import FastAPI
from pydantic import BaseModel, Field
from typing import List, Dict, Any
from fastapi.middleware.cors import CORSMiddleware

from app.services.recipe_service import (
    get_recipe_by_id,
    recommend_recipes,
    search_recipes_by_dish_name,
)

app = FastAPI()

# CORS FIX
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

class RequestData(BaseModel):
    ingredients: List[str] = Field(default_factory=list)
    dish_name: str = ""
    preferences: Dict[str, Any] = Field(default_factory=dict)
    servings: int = 2


@app.get("/")
def home():
    return {"message": "AI Recipe Generator backend is running"}


@app.post("/generate")
def generate(data: RequestData):
    if data.dish_name.strip():
        recipes = search_recipes_by_dish_name(
            dish_name=data.dish_name,
            preferences=data.preferences,
            top_k=8,
            servings=data.servings
        )
        recipe = get_recipe_by_id(recipes[0]["id"], data.servings) if recipes else None
        return {
            "recipes": recipes,
            "recipe": recipe,
            "search_type": "dish_name"
        }

    recipes = recommend_recipes(
        user_ingredients=data.ingredients,
        preferences=data.preferences,
        servings=data.servings
    )
    return {"recipes": recipes}


@app.get("/recipe/{recipe_id}")
def get_recipe(recipe_id: int, servings: int = 2):
    return get_recipe_by_id(recipe_id, servings)
