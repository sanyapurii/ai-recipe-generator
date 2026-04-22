import json
import os
import re
import hashlib
from difflib import SequenceMatcher
from urllib.parse import quote_plus
from app.services.dl_model import get_similar_recipes


def load_dataset():
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    file_path = os.path.join(base_dir, "data", "recipes.json")

    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def ingredients_to_text(ingredients):
    if isinstance(ingredients, list):
        return " ".join(str(item) for item in ingredients)
    if isinstance(ingredients, str):
        return ingredients
    return ""


def has_real_name(recipe):
    name = recipe.get("name", "").strip()
    return not re.fullmatch(r"Recipe \d+", name, flags=re.IGNORECASE)


def clean_name(recipe):
    name = recipe.get("name", "").strip()

    if has_real_name(recipe):
        return name

    ingredients = recipe.get("ingredients", [])
    cuisine = recipe.get("cuisine", "").title()

    important = []
    skip_words = {"salt", "water", "oil", "pepper", "sugar", "butter", "flour", "milk", "eggs"}

    for word in ingredients:
        word = str(word).strip()
        w = word.lower()
        if w not in skip_words and len(w) > 2:
            important.append(word.title())
        if len(important) == 2:
            break

    if important:
        return f"{' '.join(important)} {cuisine}"

    return f"{cuisine} Recipe"


def infer_flavour(text):
    text = text.lower()
    if any(x in text for x in ["chilli", "chili", "pepper", "hot sauce", "curry"]):
        return "spicy"
    if any(x in text for x in ["sugar", "honey", "chocolate", "banana"]):
        return "sweet"
    if any(x in text for x in ["lemon", "lime", "vinegar", "tomato"]):
        return "tangy"
    return "savory"


def infer_dietary(text):
    text = text.lower()

    meat_words = [
        "chicken", "beef", "pork", "fish", "shrimp", "bacon",
        "sausage", "salmon", "ham", "turkey", "lamb", "steak"
    ]

    if any(x in text for x in meat_words):
        return "non-vegetarian"

    return "vegetarian"


def infer_meal_type(name, text):
    text = (name + " " + text).lower()

    if any(x in text for x in ["pancake", "toast"]):
        return "breakfast"
    if any(x in text for x in ["burger", "sandwich", "wrap", "dip"]):
        return "snack"
    if any(x in text for x in ["cake", "cookie", "dessert"]):
        return "dessert"
    if any(x in text for x in ["salad", "pasta", "rice"]):
        return "lunch"

    return "dinner"


def ingredient_overlap_score(user_ingredients, recipe_ingredients):
    recipe_words = set(str(i).lower() for i in recipe_ingredients)
    score = 0

    for ing in user_ingredients:
        if ing.lower() in recipe_words:
            score += 3

    return score


def estimate_nutrition(ingredients, servings=2):
    text = ingredients_to_text(ingredients).lower()
    servings = max(int(servings or 1), 1)

    calories = 120
    protein = 4
    carbs = 12

    nutrition_rules = [
        (["chicken breast", "chicken"], 180, 28, 0),
        (["beef", "steak", "lamb"], 240, 25, 0),
        (["pork", "bacon", "ham"], 220, 18, 1),
        (["fish", "salmon", "halibut", "shrimp"], 170, 24, 0),
        (["egg", "eggs"], 75, 6, 1),
        (["paneer", "cheese", "mozzarella", "cheddar"], 160, 10, 3),
        (["tofu"], 120, 12, 3),
        (["beans", "chickpea", "lentil", "dal", "peas"], 160, 10, 24),
        (["rice", "pasta", "noodles", "macaroni"], 210, 6, 42),
        (["bread", "tortilla", "flour", "crust"], 150, 5, 28),
        (["potato", "sweet potato"], 140, 3, 32),
        (["banana", "apple", "mango"], 100, 1, 26),
        (["sugar", "honey", "jam", "maple", "chocolate", "caramel"], 120, 1, 28),
        (["milk", "yogurt", "curd"], 100, 7, 10),
        (["cream", "butter", "oil", "dressing"], 180, 1, 1),
        (["avocado", "nuts", "seeds", "peanut butter"], 170, 5, 8),
        (["lettuce", "spinach", "cabbage", "tomato", "pepper", "cauliflower", "onion"], 35, 2, 7),
    ]

    for keywords, cal, prot, carb in nutrition_rules:
        if any(keyword in text for keyword in keywords):
            calories += cal
            protein += prot
            carbs += carb

    return {
        "calories": round(calories / servings),
        "protein_g": round(protein / servings),
        "carbs_g": round(carbs / servings),
        "note": "Estimated per serving"
    }


def passes_strict_filters(recipe, preferences, servings=2):

    ingredients_text = " ".join(recipe.get("ingredients", []))
    name = recipe.get("name", "")

    meal = infer_meal_type(name, ingredients_text)
    dietary = infer_dietary(name + " " + ingredients_text)
    dietary_preference = preferences.get("dietary", "")
    nutrition = estimate_nutrition(recipe.get("ingredients", []), servings)

    # Cuisine (strict)
    if preferences.get("cuisine"):
        if recipe.get("cuisine", "").lower() != preferences["cuisine"].lower():
            return False

    # Meal (semi-strict)
    if preferences.get("meal"):
        if meal != preferences["meal"].lower():
            return False

    if dietary_preference == "vegetarian":
        if dietary == "non-vegetarian":
            return False

    if dietary_preference == "high-protein" and nutrition["protein_g"] < 18:
        return False

    if dietary_preference == "low-calorie" and nutrition["calories"] > 550:
        return False

    if dietary_preference == "low-carb" and nutrition["carbs_g"] > 35:
        return False

    if dietary_preference == "street-food":
        street_food_words = ["taco", "burrito", "wrap", "sandwich", "burger", "dip", "fries", "salsa", "chaat"]
        if not any(word in (name + " " + ingredients_text).lower() for word in street_food_words):
            return False

    return True


def normalize_search_text(value):
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


def dish_name_score(query, recipe_name):
    query = normalize_search_text(query)
    recipe_name = normalize_search_text(recipe_name)

    if not query or not recipe_name:
        return 0

    if query == recipe_name:
        return 100
    if query in recipe_name:
        return 85
    if recipe_name in query:
        return 75

    query_words = set(query.split())
    recipe_words = set(recipe_name.split())
    overlap = len(query_words & recipe_words)
    overlap_score = (overlap / max(len(query_words), 1)) * 70
    similarity_score = SequenceMatcher(None, query, recipe_name).ratio() * 55

    return max(overlap_score, similarity_score)


def build_placeholder_image_url(recipe_name):
    label = quote_plus(recipe_name[:40] or "Recipe")
    return f"https://placehold.co/800x600/1f1a10/d6b24a?text={label}"


def build_smart_image_urls(recipe):
    name = clean_name(recipe)
    text = f"{name} {recipe.get('cuisine', '')} {recipe.get('meal', '')}".lower()
    query = quote_plus(f"{name} {recipe.get('cuisine', '')} food recipe")
    thumbnail_query = quote_plus(f"{name} food dish")

    smart_images = [
        (["biryani"], "https://images.unsplash.com/photo-1563379091339-03246963d96c?auto=format&fit=crop&w=900&q=80"),
        (["butter chicken", "tikka masala", "curry"], "https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=900&q=80"),
        (["gulab jamun", "rasmalai", "kheer", "halwa", "jalebi"], "https://images.unsplash.com/photo-1605197183305-6b95c5f7e2aa?auto=format&fit=crop&w=900&q=80"),
        (["tiramisu"], "https://images.unsplash.com/photo-1571877227200-a0d98ea607e9?auto=format&fit=crop&w=900&q=80"),
        (["creme", "crème", "panna cotta", "mousse"], "https://images.unsplash.com/photo-1488477181946-6428a0291777?auto=format&fit=crop&w=900&q=80"),
        (["pizza"], "https://images.unsplash.com/photo-1513104890138-7c749659a591?auto=format&fit=crop&w=900&q=80"),
        (["burger", "sandwich"], "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=900&q=80"),
        (["pasta", "spaghetti", "noodles"], "https://images.unsplash.com/photo-1551183053-bf91a1d81141?auto=format&fit=crop&w=900&q=80"),
        (["salad"], "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=900&q=80"),
        (["pancake", "breakfast"], "https://images.unsplash.com/photo-1528207776546-365bb710ee93?auto=format&fit=crop&w=900&q=80"),
        (["cake", "dessert", "cookie", "brownie"], "https://images.unsplash.com/photo-1488477181946-6428a0291777?auto=format&fit=crop&w=900&q=80"),
        (["rice", "biryani", "fried rice"], "https://images.unsplash.com/photo-1603133872878-684f208fb84b?auto=format&fit=crop&w=900&q=80"),
        (["curry", "indian", "aloo", "gobi", "paneer"], "https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=900&q=80"),
        (["chicken"], "https://images.unsplash.com/photo-1532550907401-a500c9a57435?auto=format&fit=crop&w=900&q=80"),
        (["mexican", "taco", "burrito"], "https://images.unsplash.com/photo-1565299585323-38d6b0865b47?auto=format&fit=crop&w=900&q=80"),
        (["soup"], "https://images.unsplash.com/photo-1547592166-23ac45744acd?auto=format&fit=crop&w=900&q=80"),
    ]

    urls = [
        f"https://tse1.mm.bing.net/th?q={thumbnail_query}&w=900&h=600&c=7&rs=1&p=0&o=5&pid=1.7",
    ]

    for keywords, url in smart_images:
        if any(keyword in text for keyword in keywords):
            urls.append(url)
            break

    urls.extend([
        f"https://source.unsplash.com/800x600/?{query}",
        "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=900&q=80",
        build_placeholder_image_url(name),
    ])

    unique_urls = []
    for url in urls:
        if url and url not in unique_urls:
            unique_urls.append(url)

    return unique_urls


def recipe_summary(recipe_id, recipe, score=0, servings=2):
    ingredients_list = recipe.get("ingredients", [])
    ingredients_text = ingredients_to_text(ingredients_list)
    image_urls = build_smart_image_urls(recipe)
    nutrition = estimate_nutrition(ingredients_list, servings)

    return {
        "id": int(recipe_id),
        "name": clean_name(recipe),
        "cuisine": recipe.get("cuisine", ""),
        "flavour": infer_flavour(ingredients_text).title(),
        "dietary": infer_dietary(recipe.get("name", "") + " " + ingredients_text).title(),
        "meal": infer_meal_type(recipe.get("name", ""), ingredients_text).title(),
        "image_url": image_urls[0],
        "image_urls": image_urls,
        "image_alt": recipe.get("image_alt", f"Photo of {clean_name(recipe)}"),
        "nutrition": nutrition,
        "score": round(float(score), 3)
    }


def search_recipes_by_dish_name(dish_name, preferences=None, top_k=8, servings=2):
    dataset = load_dataset()
    preferences = preferences or {}
    results = []

    for idx, recipe in enumerate(dataset):
        score = dish_name_score(dish_name, clean_name(recipe))

        if score < 35:
            continue

        if not passes_strict_filters(recipe, preferences, servings):
            continue

        ingredients_text = ingredients_to_text(recipe.get("ingredients", []))
        flavour = infer_flavour(ingredients_text)
        dietary = infer_dietary(recipe.get("name", "") + " " + ingredients_text)
        meal = infer_meal_type(recipe.get("name", ""), ingredients_text)

        if preferences.get("cuisine") and recipe.get("cuisine", "").lower() == preferences["cuisine"].lower():
            score += 8
        if preferences.get("flavour") and preferences["flavour"] == flavour:
            score += 4
        if preferences.get("dietary") and preferences["dietary"] in dietary:
            score += 4
        if preferences.get("meal") and preferences["meal"] == meal:
            score += 4

        results.append(recipe_summary(idx, recipe, score, servings))

    results.sort(key=lambda item: item["score"], reverse=True)
    return results[:top_k]


def recommend_recipes(user_ingredients, preferences, servings=2):
    dataset = load_dataset()
    similar = get_similar_recipes(user_ingredients)

    results = []

    for item in similar:
        recipe = dataset[item["id"]]

        if not passes_strict_filters(recipe, preferences, servings):
            continue

        ingredients_list = recipe.get("ingredients", [])
        ingredients_text = ingredients_to_text(ingredients_list)

        flavour = infer_flavour(ingredients_text)
        dietary = infer_dietary(recipe.get("name", "") + " " + ingredients_text)
        meal = infer_meal_type(recipe.get("name", ""), ingredients_text)

        score = float(item["score"])
        score += ingredient_overlap_score(user_ingredients, ingredients_list)

        if preferences.get("flavour") == flavour:
            score += 2

        if preferences.get("cuisine"):
            score += 5

        if preferences.get("meal"):
            score += 4

        results.append(recipe_summary(item["id"], recipe, score, servings))

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:8]


def get_recipe_by_id(recipe_id, servings=2):
    dataset = load_dataset()
    recipe = dataset[int(recipe_id)]

    ingredients_list = recipe.get("ingredients", [])
    ingredients_text = ingredients_to_text(ingredients_list)
    image_urls = build_smart_image_urls(recipe)
    nutrition = estimate_nutrition(ingredients_list, servings)

    return {
        "id": int(recipe_id),
        "name": clean_name(recipe),
        "cuisine": recipe.get("cuisine", ""),
        "flavour": infer_flavour(ingredients_text).title(),
        "dietary": infer_dietary(recipe.get("name", "") + " " + ingredients_text).title(),
        "meal": infer_meal_type(recipe.get("name", ""), ingredients_text).title(),
        "image_url": image_urls[0],
        "image_urls": image_urls,
        "image_alt": recipe.get("image_alt", f"Photo of {clean_name(recipe)}"),
        "nutrition": nutrition,
        "ingredients": ingredients_list,
        "instructions": recipe.get("instructions", [])
    }
