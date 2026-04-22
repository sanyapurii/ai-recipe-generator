from fastapi import FastAPI
from pydantic import BaseModel, Field
from typing import List, Dict, Any
from fastapi.middleware.cors import CORSMiddleware

from app.services.recipe_service import (
    build_smart_image_urls,
    estimate_nutrition,
    get_recipe_by_id,
    recommend_recipes,
    search_recipes_by_dish_name,
)
from app.services.llm_recipe_service import generate_recipe_with_llm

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


def enrich_ai_recipe(recipe: Dict[str, Any], servings: int) -> Dict[str, Any]:
    recipe["id"] = "ai-generated"
    recipe["image_urls"] = build_smart_image_urls(recipe)
    recipe["image_url"] = recipe["image_urls"][0]
    recipe["image_alt"] = f"Photo of {recipe.get('name', 'AI generated recipe')}"
    recipe["nutrition"] = estimate_nutrition(recipe.get("ingredients", []), servings)
    return recipe


def maybe_generate_ai_recipe(data: RequestData, context_recipes: List[Dict[str, Any]]) -> tuple[Any, str]:
    try:
        recipe = generate_recipe_with_llm(
            ingredients=data.ingredients,
            preferences=data.preferences,
            servings=data.servings,
            dish_name=data.dish_name.strip(),
            context_recipes=context_recipes,
        )
        return enrich_ai_recipe(recipe, data.servings), ""
    except RuntimeError as exc:
        return None, str(exc)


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
        ai_recipe, llm_error = maybe_generate_ai_recipe(data, recipes)
        return {
            "recipes": recipes,
            "recipe": recipe,
            "ai_recipe": ai_recipe,
            "llm_error": llm_error,
            "search_type": "dish_name"
        }

    recipes = recommend_recipes(
        user_ingredients=data.ingredients,
        preferences=data.preferences,
        servings=data.servings
    )
    ai_recipe, llm_error = maybe_generate_ai_recipe(data, recipes)
    return {"recipes": recipes, "ai_recipe": ai_recipe, "llm_error": llm_error}


@app.get("/recipe/{recipe_id}")
def get_recipe(recipe_id: int, servings: int = 2):
    return get_recipe_by_id(recipe_id, servings)
