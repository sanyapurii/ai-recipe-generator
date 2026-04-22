"""
Ingredient Matcher — NLP/ML Module
Uses TF-IDF vectorization + cosine similarity to match
user's fridge ingredients against a recipe knowledge base.
"""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize
import json
import re


# ---------------------------------------------------------------------------
# Sample recipe knowledge base
# In production: replace with a large dataset (e.g. RecipeNLG, Food.com)
# ---------------------------------------------------------------------------
import json

with open("data/recipes.json") as f:
    RECIPE_DB = json.load(f)
class IngredientMatcher:
    """
    NLP-based ingredient matcher using TF-IDF + cosine similarity.

    Architecture:
      - Each recipe is represented as a TF-IDF vector of its ingredients.
      - User's fridge ingredients are vectorized in the same space.
      - Cosine similarity ranks recipes by ingredient overlap.
      - A bonus score weights cuisines, flavours, and dietary filters.
    """

    def __init__(self, recipes: list[dict] = None):
        self.recipes = recipes or RECIPE_DB
        self._corpus = [r["ingredients"] for r in self.recipes]
        self._vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),          # unigrams + bigrams for compound terms
            min_df=1,
            sublinear_tf=True,           # log(1+tf) smoothing
            strip_accents="unicode",
            analyzer="word",
        )
        # Fit on the recipe corpus
        self._recipe_matrix = self._vectorizer.fit_transform(self._corpus)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def find_matches(
        self,
        user_ingredients: list[str],
        top_k: int = 5
    ) -> list[dict]:
        """
        Given a list of user ingredients, return the top_k matching recipes
        ranked by cosine similarity score.
        """
        query = self._preprocess_ingredients(user_ingredients)
        query_vec = self._vectorizer.transform([query])

        similarities = cosine_similarity(query_vec, self._recipe_matrix).flatten()

        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = []
        for idx in top_indices:
            recipe = self.recipes[idx].copy()
            recipe["score"] = float(similarities[idx])
            recipe["matched_ingredients"] = self._find_matched_ingredients(
                user_ingredients, recipe["ingredients"]
            )
            recipe["coverage"] = self._ingredient_coverage(
                user_ingredients, recipe["ingredients"]
            )
            results.append(recipe)

        return results

    def find_missing_ingredients(
        self,
        user_ingredients: list[str],
        recipe_name: str
    ) -> list[str]:
        """Return ingredients in the recipe that the user doesn't have."""
        recipe = next((r for r in self.recipes if r["name"] == recipe_name), None)
        if not recipe:
            return []
        recipe_ings = set(recipe["ingredients"].lower().split())
        user_ings = set(i.lower() for i in user_ingredients)
        return list(recipe_ings - user_ings)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _preprocess_ingredients(self, ingredients: list[str]) -> str:
        """Normalize and join ingredients into a single string query."""
        cleaned = []
        for ing in ingredients:
            ing = ing.lower().strip()
            ing = re.sub(r"[^a-z0-9 ]", "", ing)
            cleaned.append(ing)
        return " ".join(cleaned)

    def _find_matched_ingredients(
        self,
        user_ingredients: list[str],
        recipe_ingredient_str: str
    ) -> list[str]:
        """Return which user ingredients appear in the recipe."""
        recipe_words = set(recipe_ingredient_str.lower().split())
        matched = []
        for ing in user_ingredients:
            ing_words = set(ing.lower().split())
            if ing_words & recipe_words:
                matched.append(ing)
        return matched

    def _ingredient_coverage(
        self,
        user_ingredients: list[str],
        recipe_ingredient_str: str
    ) -> float:
        """Fraction of recipe ingredients covered by user's fridge."""
        recipe_tokens = set(recipe_ingredient_str.lower().split())
        user_tokens = set(w for ing in user_ingredients for w in ing.lower().split())
        if not recipe_tokens:
            return 0.0
        overlap = recipe_tokens & user_tokens
        return len(overlap) / len(recipe_tokens)


# ---------------------------------------------------------------------------
# Quick test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    matcher = IngredientMatcher()

    test_ingredients = ["chicken", "tomatoes", "garlic", "spinach", "onion"]
    results = matcher.find_matches(test_ingredients, top_k=5)

    print(f"Ingredients: {test_ingredients}\n")
    print(f"{'Rank':<6} {'Recipe':<25} {'Score':<8} {'Coverage':<10} {'Matched'}")
    print("-" * 75)
    for i, r in enumerate(results, 1):
        print(
            f"{i:<6} {r['name']:<25} {r['score']:.3f}    "
            f"{r['coverage']:.0%}       {', '.join(r['matched_ingredients'])}"
        )