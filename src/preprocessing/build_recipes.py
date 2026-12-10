import json
import pandas as pd
from src.config import RECIPES_JSON, PROCESSED_DIR
from src.preprocessing.text_utils import tr_lower, normalize_search_text, clean_whitespace

# Turkish ingredient keyword sets for clinical & allergen tagging
TAG_KEYWORDS = {
    "has_gluten": [
        "un", "bugday", "cavdar", "makarna", "ekmek", "bulgur", "irmik", "galeta", "yufka",
        "sehriye", "eriste", "kuskus", "arpa", "yulaf", "tarhana", "soya sosu",
        "biskuvi", "milfoy", "lavas", "pide", "hamur", "manti", "borek",
    ],
    "has_dairy": [
        "sut", "yogurt", "peynir", "tereyag", "krema", "kaymak", "kefir", "ayran",
        "lor", "kasar", "labne", "parmesan", "mozzarella", "tulum", "beyaz peynir",
    ],
    "has_nuts": [
        "ceviz", "findik", "badem", "fistik", "kaju", "susam", "tahin", "antep fistigi", "yer fistigi",
    ],
    "has_egg": ["yumurta"],
    "has_meat_poultry": [
        "kiyma", "kusbasi", "dana", "kuzu", "tavuk", "hindi", "sucuk", "pastirma",
        "salam", "sosis", "ciger", "biftek", "antrikot", "pirzola", "bonfile", "et suyu",
    ],
    "has_seafood": [
        "balik", "somon", "hamsi", "ton baligi", "levrek", "cupra", "uskumru",
        "palamut", "istavrit", "karides", "midye", "kalamar", "sardalya",
    ],
    "has_added_sugar": [
        "seker", "pudra sekeri", "serbet", "bal", "pekmez", "recel", "cikolata",
        "krem santi", "vanilin", "marmelat", "nutella", "karamel",
    ],
    "high_vitamin_k_risk": [
        "ispanak", "pazi", "karalahana", "brokoli", "maydanoz", "roka", "dereotu",
        "marul", "bruksel lahanasi", "semizotu", "lahana", "taze sogan",
    ],
    "high_potassium_risk": [
        "patates", "muz", "avokado", "domates salcasi", "biber salcasi", "salca",
        "kuru fasulye", "mercimek", "nohut", "borulce", "barbunya",
        "ispanak", "pazi", "kuru kayisi", "kuru incir", "kuru uzum", "kuru erik",
        "hurma", "bal kabagi", "kivi",
    ],
    "high_purine_risk": [
        "ciger", "sakatat", "hamsi", "sardalya", "uskumru", "kirmizi et", "kiyma",
        "dana", "kuzu", "mercimek", "nohut", "kuru fasulye", "mantar",
    ],
}

GLUTEN_FREE_PHRASES = (
    "glutensiz", "misir unu", "pirinc unu", "karabugday", "nohut unu",
    "badem unu", "hindistan cevizi unu", "patates unu", "kestane unu",
)


def _match_tag(ingredient_norm_list: list[str], keywords: list[str], tag: str = "") -> bool:
    for ing in ingredient_norm_list:
        if tag == "has_gluten" and any(gf in ing for gf in GLUTEN_FREE_PHRASES):
            continue
        tokens = set(ing.split())
        for kw in keywords:
            if " " in kw:
                if kw in ing:
                    return True
            else:
                if kw in tokens or (len(kw) >= 4 and kw in ing):
                    return True
    return False


def build_recipes() -> pd.DataFrame:
    with open(RECIPES_JSON, "r", encoding="utf-8") as f:
        raw_recipes = json.load(f)

    records = []
    seen_titles = set()

    for idx, r in enumerate(raw_recipes, start=1):
        title = clean_whitespace(r.get("tarif_adi"))
        if not title:
            continue

        title_norm = normalize_search_text(title)
        if title_norm in seen_titles:
            continue
        seen_titles.add(title_norm)

        category = tr_lower(r.get("kategori") or "diger")
        raw_ings = r.get("malzemeler") or []
        clean_ings = []
        ing_names = []
        ing_norms = []

        for item in raw_ings:
            if isinstance(item, dict):
                name = clean_whitespace(item.get("isim"))
                if not name:
                    continue
                clean_ings.append(
                    {
                        "isim": tr_lower(name),
                        "miktar": item.get("miktar"),
                        "birim": tr_lower(item.get("birim")) if item.get("birim") else None,
                    }
                )
                ing_names.append(tr_lower(name))
                ing_norms.append(normalize_search_text(name))
            elif isinstance(item, str) and item.strip():
                name = clean_whitespace(item)
                clean_ings.append({"isim": tr_lower(name), "miktar": None, "birim": None})
                ing_names.append(tr_lower(name))
                ing_norms.append(normalize_search_text(name))

        cooking_methods = [tr_lower(m) for m in (r.get("pisirme_yontemi") or []) if m]
        steps = [clean_whitespace(s) for s in (r.get("yapilis_adimlari") or []) if s]

        rec = {
            "recipe_id": idx,
            "title": title,
            "title_norm": title_norm,
            "category": category,
            "servings": clean_whitespace(str(r.get("porsiyon"))) if r.get("porsiyon") is not None else None,
            "prep_min": pd.to_numeric(r.get("hazirlik_suresi_dk"), errors="coerce"),
            "cook_min": pd.to_numeric(r.get("pisirme_suresi_dk"), errors="coerce"),
            "difficulty": tr_lower(r.get("zorluk")) if r.get("zorluk") else None,
            "cooking_methods": ", ".join(cooking_methods),
            "ingredient_count": len(clean_ings),
            "ingredient_names": ", ".join(ing_names),
            "ingredients_json": json.dumps(clean_ings, ensure_ascii=False),
            "steps_json": json.dumps(steps, ensure_ascii=False),
            "search_text": normalize_search_text(f"{title} {category} {' '.join(ing_names)}"),
        }

        for tag, keywords in TAG_KEYWORDS.items():
            haystack = ing_norms + ([title_norm] if tag == "has_gluten" else [])
            rec[tag] = _match_tag(haystack, keywords, tag=tag)

        rec["is_vegetarian"] = not (rec["has_meat_poultry"] or rec["has_seafood"])
        rec["is_vegan"] = rec["is_vegetarian"] and not (rec["has_dairy"] or rec["has_egg"])
        records.append(rec)

    df = pd.DataFrame(records)
    out_path = PROCESSED_DIR / "turkish_recipes.parquet"
    df.to_parquet(out_path, index=False)
    return df


if __name__ == "__main__":
    df = build_recipes()
    print(f"Turkish recipes: {len(df)} rows")
