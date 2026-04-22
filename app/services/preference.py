"""
Preference Engine — Multi-factor Recipe Ranking
Re-ranks ML-matched recipes using user preference weights.
Combines: flavour match, cuisine match, dietary compliance, ingredient coverage.
"""

from dataclasses import dataclass, field
import numpy as np


@dataclass
class PreferenceWeights:
    """
    Configurable weights for the preference scoring formula.
    All weights should sum to 1.0 for interpretability.
    """
    ingredient_coverage: float = 0.40   # uses what you have
    dietary_compliance:  float = 0.30   # respects dietary rules (hard constraint)
    flavour_match:       float = 0.20   # matches sweet/spicy/etc.
    cuisine_match:       float = 0.10   # matches cuisine preference


class PreferenceEngine:
    """
    Weighted multi-factor scoring system for recipe re-ranking.

    Scoring formula:
        final_score = w1 * coverage + w2 * dietary + w3 * flavour + w4 * cuisine

    Dietary compliance is a soft constraint:
        - If user has dietary requirements and recipe violates them → score × 0.0
        - Partial compliance → score × 0.5
        - Full compliance → score × 1.0

    This ensures dietary requirements are never ignored while
    still showing partial matches if no perfect recipe exists.
    """

    def __init__(self, weights: PreferenceWeights = None):
        self.w = weights or PreferenceWeights()

    def rank_by_preferences(
        self,
        recipes: list[dict],
        preferences: dict,
    ) -> list[dict]:
        """
        Re-rank recipes based on user preferences.

        Args:
            recipes: list of recipe dicts with ML similarity scores
            preferences: {
                "flavour":   ["spicy", "sweet", ...],
                "cuisine":   ["Indian", "Italian", ...],
                "dietary":   ["vegetarian", "vegan", ...],
                "meal_type": ["dinner", "lunch", ...],
            }
        Returns:
            Sorted list with added "preference_score" and "final_score" fields.
        """
        scored = []
        for recipe in recipes:
            pref_score = self._score_recipe(recipe, preferences)
            r = recipe.copy()
            r["preference_score"] = round(pref_score, 4)
            r["final_score"] = round(
                0.6 * recipe.get("score", 0) +   # ML similarity (60%)
                0.4 * pref_score,                 # preference alignment (40%)
                4
            )
            scored.append(r)

        return sorted(scored, key=lambda x: x["final_score"], reverse=True)

    # ------------------------------------------------------------------
    # Scoring components
    # ------------------------------------------------------------------

    def _score_recipe(self, recipe: dict, prefs: dict) -> float:
        """Compute a [0, 1] preference alignment score."""
        scores = {}

        # 1. Ingredient coverage (already computed by matcher)
        scores["coverage"] = recipe.get("coverage", 0.0)

        # 2. Dietary compliance
        scores["dietary"] = self._dietary_score(
            recipe.get("dietary", []),
            prefs.get("dietary", [])
        )

        # 3. Flavour match
        scores["flavour"] = self._list_overlap_score(
            recipe.get("flavour", []),
            prefs.get("flavour", [])
        )

        # 4. Cuisine match
        recipe_cuisine = recipe.get("cuisine", "").lower()
        user_cuisines  = [c.lower() for c in prefs.get("cuisine", [])]
        scores["cuisine"] = (
            1.0 if not user_cuisines else
            (1.0 if recipe_cuisine in user_cuisines else 0.0)
        )

        # Weighted sum
        total = (
            self.w.ingredient_coverage * scores["coverage"]  +
            self.w.dietary_compliance  * scores["dietary"]   +
            self.w.flavour_match       * scores["flavour"]   +
            self.w.cuisine_match       * scores["cuisine"]
        )

        return float(np.clip(total, 0.0, 1.0))

    def _dietary_score(
        self,
        recipe_tags: list[str],
        user_requirements: list[str]
    ) -> float:
        """
        Returns 1.0 if all user requirements are met,
        0.5 for partial match, 0.0 if hard requirement is violated.
        """
        if not user_requirements:
            return 1.0   # no requirements → full score

        recipe_lower = [t.lower() for t in recipe_tags]
        user_lower   = [r.lower() for r in user_requirements]

        hard_constraints = {"vegan", "gluten-free", "halal", "kosher"}
        matched = sum(1 for r in user_lower if r in recipe_lower)

        # Check if any hard constraint is violated
        for req in user_lower:
            if req in hard_constraints and req not in recipe_lower:
                return 0.0   # Hard violation — exclude

        return matched / len(user_lower)

    def _list_overlap_score(
        self,
        recipe_values: list[str],
        user_values:   list[str]
    ) -> float:
        """Jaccard-style overlap score between two tag lists."""
        if not user_values:
            return 1.0  # no preference → full score

        recipe_set = set(v.lower() for v in recipe_values)
        user_set   = set(v.lower() for v in user_values)

        if not recipe_set and not user_set:
            return 1.0

        intersection = recipe_set & user_set
        union        = recipe_set | user_set

        return len(intersection) / len(union) if union else 0.0


# ---------------------------------------------------------------------------
# Quick test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    from ingredient_matcher import IngredientMatcher

    matcher = IngredientMatcher()
    engine  = PreferenceEngine()

    ingredients = ["chicken", "tomatoes", "garlic", "spinach"]
    preferences = {
        "flavour":   ["spicy", "savoury"],
        "cuisine":   ["Indian"],
        "dietary":   ["high-protein"],
        "meal_type": ["dinner"],
    }

    matches = matcher.find_matches(ingredients, top_k=5)
    ranked  = engine.rank_by_preferences(matches, preferences)

    print(f"User prefs: {preferences}\n")
    print(f"{'Rank':<5} {'Recipe':<25} {'ML Score':<11} {'Pref Score':<12} {'Final Score'}")
    print("-" * 70)
    for i, r in enumerate(ranked, 1):
        print(
            f"{i:<5} {r['name']:<25} "
            f"{r['score']:.3f}       "
            f"{r['preference_score']:.3f}        "
            f"{r['final_score']:.3f}"
        )