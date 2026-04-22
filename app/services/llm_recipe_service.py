import json
import os
from typing import Dict, List, Optional
from urllib import error, request


OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"
DEFAULT_MODEL = "gpt-4o"


def _build_prompt(
    ingredients: List[str],
    preferences: Dict[str, str],
    servings: int,
    dish_name: str = "",
    context_recipes: Optional[List[Dict]] = None,
) -> str:
    active_preferences = {key: value for key, value in preferences.items() if value}
    context_names = [recipe.get("name", "") for recipe in (context_recipes or [])[:5]]
    target = (
        f'Create a specific recipe for "{dish_name}".'
        if dish_name
        else "Create one practical recipe using the provided ingredients and preferences."
    )

    return (
        f"{target}\n"
        "Return valid JSON only with this exact shape:\n"
        "{"
        '"name": string, '
        '"cuisine": string, '
        '"flavour": string, '
        '"dietary": string, '
        '"meal": string, '
        '"description": string, '
        '"prep_time": string, '
        '"cook_time": string, '
        '"servings": number, '
        '"ingredients": string[], '
        '"instructions": string[]'
        "}\n"
        "Keep the recipe realistic, easy to cook, and aligned with the user request. "
        "Prefer Indian recipes when the user asks for Indian food, and support Indian, French, and Italian desserts.\n"
        f"Ingredients: {', '.join(ingredients)}\n"
        f"Preferences: {json.dumps(active_preferences, ensure_ascii=True)}\n"
        f"Servings: {servings}\n"
        f"Related dataset recipes: {json.dumps(context_names, ensure_ascii=True)}"
    )


def generate_recipe_with_llm(
    ingredients: List[str],
    preferences: Dict[str, str],
    servings: int,
    dish_name: str = "",
    context_recipes: Optional[List[Dict]] = None,
) -> Dict:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set.")

    model = os.getenv("OPENAI_MODEL", DEFAULT_MODEL)
    payload = {
        "model": model,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a helpful chef AI. "
                    "Generate recipes that are coherent, safe, and easy to follow."
                ),
            },
            {
                "role": "user",
                "content": _build_prompt(ingredients, preferences, servings, dish_name, context_recipes),
            },
        ],
    }

    req = request.Request(
        OPENAI_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=60) as response:
            raw_response = response.read().decode("utf-8")
    except error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenAI request failed: {exc.code} {details}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"OpenAI connection failed: {exc.reason}") from exc

    parsed_response = json.loads(raw_response)
    message = parsed_response["choices"][0]["message"]["content"]
    recipe = json.loads(message)

    return {
        "name": recipe.get("name", "AI Generated Recipe"),
        "cuisine": recipe.get("cuisine", preferences.get("cuisine", "") or "Custom"),
        "flavour": recipe.get("flavour", preferences.get("flavour", "") or "Balanced"),
        "dietary": recipe.get("dietary", preferences.get("dietary", "") or "Custom"),
        "meal": recipe.get("meal", preferences.get("meal", "") or "Meal"),
        "description": recipe.get("description", "A recipe tailored to your ingredients."),
        "prep_time": recipe.get("prep_time", "15 minutes"),
        "cook_time": recipe.get("cook_time", "20 minutes"),
        "servings": recipe.get("servings", servings),
        "ingredients": recipe.get("ingredients", ingredients),
        "instructions": recipe.get("instructions", []),
        "model": model,
    }
