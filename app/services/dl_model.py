import json
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def load_recipes():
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


def get_similar_recipes(user_ingredients):
    recipes = load_recipes()

    corpus = [ingredients_to_text(recipe.get("ingredients", [])) for recipe in recipes]

    vectorizer = TfidfVectorizer(stop_words="english")
    recipe_vectors = vectorizer.fit_transform(corpus)

    query = " ".join(user_ingredients)
    query_vector = vectorizer.transform([query])

    similarities = cosine_similarity(query_vector, recipe_vectors).flatten()

    results = []
    for i, score in enumerate(similarities):
        if score > 0:
            recipe = recipes[i]
            results.append({
                "id": int(i),
                "name": recipe.get("name", ""),
                "cuisine": recipe.get("cuisine", ""),
                "ingredients": recipe.get("ingredients", []),
                "score": float(score)
            })

    results.sort(key=lambda x: x["score"], reverse=True)
    return results