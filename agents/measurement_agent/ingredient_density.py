"""Ingredient-specific bulk densities (g/ml) and traditional volume ranges (ml)."""

from __future__ import annotations

from typing import Dict, Tuple

# Bulk density in grams per milliliter (g/ml)
INGREDIENT_DENSITY_G_PER_ML: Dict[str, float] = {
    "salt": 1.20,
    "namak": 1.20,
    "mithu": 1.20,
    "turmeric": 0.62,
    "haldi": 0.62,
    "haldar": 0.62,
    "coriander": 0.20,       # Fresh chopped coriander leaves (loose bulk)
    "dhania": 0.20,
    "kothmir": 0.20,
    "milk": 1.03,
    "doodh": 1.03,
    "pepper": 0.56,          # Ground black pepper
    "kali mirch": 0.56,
    "cooking oil": 0.92,
    "oil": 0.92,
    "tel": 0.92,
    "ghee": 0.91,
    "water": 1.00,
    "pani": 1.00,
    "wheat flour": 0.55,
    "atta": 0.55,
    "lot": 0.55,
    "besan": 0.52,
    "gram flour": 0.52,
    "toor dal": 0.85,
    "dal": 0.85,
    "rice": 0.82,
    "chawal": 0.82,
    "sugar": 0.85,
    "cheeni": 0.85,
    "cumin": 0.45,
    "jeera": 0.45,
    "chili powder": 0.50,
    "mirch": 0.50,
}

# Volume ranges in milliliters (ml) for spoken containers and vague quantities.
# Note: "spoon" spans 5-15 ml because home spoons vary between tea and table spoons.
SPOKEN_VOLUME_RANGES_ML: Dict[str, Tuple[float, float, str]] = {
    "pinch": (0.25, 0.5, "A pinch typically holds ~0.25-0.5 ml depending on finger grasp."),
    "chutki": (0.25, 0.5, "One chutki (pinch) typically holds ~0.25-0.5 ml."),
    "little": (1.25, 5.0, "'A little' / 'thoda sa' usually spans 1/4 to 1 teaspoon (1.25-5 ml)."),
    "thoda": (1.25, 5.0, "'Thoda sa' is unmeasured; conservatively spans 1.25-5 ml."),
    "thodu": (1.25, 5.0, "'Thodu' is unmeasured; conservatively spans 1.25-5 ml."),
    "splash": (10.0, 25.0, "A splash of liquid typically spans 10-25 ml."),
    "handful": (30.0, 60.0, "One adult handful loosely holds ~30-60 ml depending on hand size."),
    "mutthi": (30.0, 60.0, "One mutthi (handful) loosely holds ~30-60 ml."),
    "teaspoon": (4.5, 5.5, "Standard teaspoon is ~5 ml."),
    "tsp": (4.5, 5.5, "Standard teaspoon is ~5 ml."),
    "chamchi": (4.5, 6.0, "Indian chamchi (small spoon) is typically ~5 ml."),
    "tablespoon": (14.0, 16.0, "Standard tablespoon is ~15 ml."),
    "tbsp": (14.0, 16.0, "Standard tablespoon is ~15 ml."),
    "spoon": (5.0, 15.0, "Unspecified 'spoon' may be a 5 ml teaspoon or 15 ml tablespoon."),
    "chamach": (5.0, 15.0, "Indian 'chamach' varies from 5 ml (tea) to 15 ml (table/serving)."),
    "katori": (120.0, 180.0, "Indian katori sizes vary from 120-180 ml across households."),
    "cup": (235.0, 250.0, "Standard measuring cup is ~240 ml (metric 250 ml)."),
    "cups": (235.0, 250.0, "Standard measuring cup is ~240 ml (metric 250 ml)."),
}


def get_density_for_ingredient(ingredient_name: str) -> Tuple[float, str]:
    """Return (density_g_per_ml, assumption_note) for an ingredient name."""
    lower = (ingredient_name or "").strip().lower()
    for key, density in INGREDIENT_DENSITY_G_PER_ML.items():
        if key in lower:
            return density, f"Matched ingredient density for '{key}' ({density:.2f} g/ml)."
    return 0.75, "Exact ingredient density not catalogued; used conservative culinary average (0.75 g/ml)."
