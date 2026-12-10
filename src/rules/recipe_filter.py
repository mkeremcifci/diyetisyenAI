import sqlite3
from src.config import DB_PATH
from src.rules.models import PatientProfile, FilterConstraints
from src.preprocessing.text_utils import normalize_search_text


def filter_safe_recipes(
    patient: PatientProfile,
    constraints: FilterConstraints,
    per_category_limit: int = 8,
) -> dict[str, list[dict]]:
    where_clauses = ["1=1"]

    if constraints.exclude_gluten:
        where_clauses.append("has_gluten = 0")
    if constraints.exclude_dairy:
        where_clauses.append("has_dairy = 0")
    if constraints.exclude_nuts:
        where_clauses.append("has_nuts = 0")
    if constraints.exclude_egg:
        where_clauses.append("has_egg = 0")
    if constraints.exclude_seafood:
        where_clauses.append("has_seafood = 0")
    if constraints.exclude_added_sugar:
        where_clauses.append("has_added_sugar = 0")
    if constraints.exclude_high_potassium:
        where_clauses.append("high_potassium_risk = 0")
    if constraints.exclude_high_purine:
        where_clauses.append("high_purine_risk = 0")
    if constraints.limit_vitamin_k:
        where_clauses.append("high_vitamin_k_risk = 0")
    if constraints.vegan_only:
        where_clauses.append("is_vegan = 1")
    elif constraints.vegetarian_only:
        where_clauses.append("is_vegetarian = 1")

    # Sevmediği yemekler + klinik yasaklı anahtar kelimeler
    disliked = [normalize_search_text(x) for x in patient.sevmedigi_yemekler if x and x.strip()]
    forbidden = list(set(disliked + [normalize_search_text(x) for x in constraints.forbidden_keywords if x]))
    liked = [normalize_search_text(x) for x in patient.sevdigi_yemekler if x and x.strip()]

    params = []
    for kw in forbidden:
        if kw:
            where_clauses.append("search_text NOT LIKE ?")
            params.append(f"%{kw}%")

    sql = f"""
        SELECT recipe_id, title, category, difficulty, cook_min, cooking_methods,
               ingredient_names, search_text
        FROM turkish_recipes
        WHERE {' AND '.join(where_clauses)}
    """

    target_categories = ["kahvaltı", "çorba", "ana yemek", "salata", "atıştırmalık"]
    grouped: dict[str, list[dict]] = {c: [] for c in target_categories}

    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(sql, params).fetchall()

    for r in rows:
        recipe_id, title, cat, diff, cook_min, methods, ings, search_text = r
        if cat not in grouped:
            continue

        # Sevdiği yemek/malzeme varsa puanını yükselt
        like_score = sum(1 for kw in liked if kw and kw in search_text)
        # Sağlıklı pişirme yöntemlerine ufak bonus (fırın, haşlama, ızgara, buhar)
        healthy_bonus = 1 if any(m in (methods or "") for m in ("fırın", "haşlama", "ızgara", "buhar")) else 0

        grouped[cat].append(
            {
                "recipe_id": recipe_id,
                "tarif_adi": title,
                "kategori": cat,
                "pisirme_yontemi": methods,
                "malzemeler": ings,
                "tercih_puani": like_score * 3 + healthy_bonus,
                "sevdigi_eslesti": like_score > 0,
            }
        )

    for cat in grouped:
        grouped[cat].sort(key=lambda x: (-x["tercih_puani"], x["tarif_adi"]))
        grouped[cat] = grouped[cat][:per_category_limit]

    return grouped
