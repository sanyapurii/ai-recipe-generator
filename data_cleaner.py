import pandas as pd
import json
import ast
from urllib.parse import quote_plus


def safe_eval(x):
    try:
        if pd.isna(x):
            return []
        return ast.literal_eval(str(x))
    except:
        return []


def detect_cuisine(name, ingredients):
    text = (str(name) + " " + " ".join(ingredients)).lower()

    indian_hits = ["tikka", "masala", "dal", "paneer", "naan", "garam masala", "gobi", "aloo", "biryani", "curry"]
    chinese_hits = ["soy sauce", "fried rice", "noodles", "manchurian", "hoisin", "sesame oil", "spring roll"]
    thai_hits = ["thai", "lemongrass", "fish sauce", "coconut milk", "red curry", "green curry", "pad thai"]
    american_hits = ["burger", "bbq", "brownies", "mac and cheese", "apple pie", "ranch", "casserole"]
    french_hits = ["quiche", "crepe", "ratatouille", "gratin", "croissant"]
    italian_hits = ["pasta", "pizza", "risotto", "lasagna", "parmesan", "gnocchi", "artichoke dip", "mozzarella"]
    mexican_hits = ["taco", "burrito", "quesadilla", "enchilada", "salsa", "guacamole", "tortilla"]

    scores = {
        "Indian": sum(1 for x in indian_hits if x in text),
        "Chinese": sum(1 for x in chinese_hits if x in text),
        "Thai": sum(1 for x in thai_hits if x in text),
        "American": sum(1 for x in american_hits if x in text),
        "French": sum(1 for x in french_hits if x in text),
        "Italian": sum(1 for x in italian_hits if x in text),
        "Mexican": sum(1 for x in mexican_hits if x in text),
    }

    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "Other"


def detect_flavour(name, ingredients):
    text = (str(name) + " " + " ".join(ingredients)).lower()

    spicy_hits = ["chili", "chilli", "jalapeno", "hot sauce", "curry paste", "garam masala", "curry", "pepper sauce"]
    sweet_hits = ["sugar", "honey", "maple", "vanilla", "chocolate", "caramel", "banana", "jam"]
    tangy_hits = ["lemon", "lime", "vinegar", "tomato", "yogurt", "orange", "curd"]
    smoky_hits = ["smoked", "bbq", "grilled"]

    if any(x in text for x in spicy_hits):
        return "Spicy"
    if any(x in text for x in sweet_hits):
        return "Sweet"
    if any(x in text for x in tangy_hits):
        return "Tangy"
    if any(x in text for x in smoky_hits):
        return "Smoky"

    return "Savory"


def detect_dietary(ingredients):
    text = " ".join(ingredients).lower()

    meat_words = [
        "chicken", "beef", "pork", "fish", "shrimp", "bacon",
        "sausage", "salmon", "ham", "turkey", "lamb", "steak"
    ]
    egg_words = ["egg", "eggs"]

    if any(x in text for x in meat_words):
        return "Non-Vegetarian"

    if any(x in text for x in egg_words):
        return "Vegetarian"

    return "Vegetarian"


def detect_meal_type(name, ingredients):
    text = (str(name) + " " + " ".join(ingredients)).lower()

    if any(x in text for x in ["pancake", "toast", "omelette", "waffle", "breakfast"]):
        return "Breakfast"
    if any(x in text for x in ["sandwich", "burger", "wrap", "snack", "dip", "fries", "burrito"]):
        return "Snack"
    if any(x in text for x in ["cake", "cookie", "brownie", "dessert", "ice cream", "custard", "pie", "caramel"]):
        return "Dessert"
    if any(x in text for x in ["salad", "pasta", "rice", "lunch", "noodles", "crepe"]):
        return "Lunch"

    return "Dinner"


def build_image_url(name, cuisine):
    query = quote_plus(f"{name} food dish")
    return f"https://tse1.mm.bing.net/th?q={query}&w=900&h=600&c=7&rs=1&p=0&o=5&pid=1.7"


def build_image_urls(name, cuisine):
    query = quote_plus(f"{name} {cuisine} food recipe")
    label = quote_plus(name[:40] or "Recipe")

    return [
        build_image_url(name, cuisine),
        f"https://source.unsplash.com/800x600/?{query}",
        "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=900&q=80",
        f"https://placehold.co/800x600/1f1a10/d6b24a?text={label}",
    ]


def clean_csv(path):
    try:
        df = pd.read_csv(path, encoding="utf-8", engine="python")
        print(f"Loaded {path}: {len(df)} rows")
        print("Columns:", list(df.columns))
    except Exception as e:
        print(f"Failed to load {path}: {e}")
        return []

    cleaned = []

    for _, row in df.iterrows():
        try:
            name = str(row.get("name", "")).strip()
            ingredients = safe_eval(row.get("ingredients_raw", "[]"))
            steps = safe_eval(row.get("steps", "[]"))

            if not name or not ingredients or not steps:
                continue

            if len(ingredients) < 3 or len(steps) < 2:
                continue

            cuisine = detect_cuisine(name, ingredients)

            if cuisine == "Other":
                continue

            cleaned.append({
                "id": int(row.get("id", 0)),
                "name": name,
                "cuisine": cuisine,
                "ingredients": ingredients,
                "instructions": steps,
                "flavour": detect_flavour(name, ingredients),
                "dietary": detect_dietary(ingredients),
                "meal": detect_meal_type(name, ingredients),
                "image_url": build_image_url(name, cuisine),
                "image_urls": build_image_urls(name, cuisine),
                "image_alt": f"Photo of {name}"
            })

        except:
            continue

    return cleaned


if __name__ == "__main__":
    all_data = []

    for file in ["data/raw1.csv", "data/raw2.csv", "data/raw3.csv"]:
        print(f"\nProcessing {file} ...")
        all_data.extend(clean_csv(file))

    unique = {}
    for recipe in all_data:
        unique[recipe["name"].strip().lower()] = recipe

    final_data = list(unique.values())

    allowed = {"Indian", "Chinese", "Thai", "American", "French", "Italian", "Mexican"}
    final_data = [r for r in final_data if r["cuisine"] in allowed]

    if len(final_data) > 5000:
        final_data = final_data[:5000]

    with open("data/recipes.json", "w", encoding="utf-8") as f:
        json.dump(final_data, f, indent=2, ensure_ascii=False)

    print(f"\nDONE - {len(final_data)} recipes saved to data/recipes.json")
