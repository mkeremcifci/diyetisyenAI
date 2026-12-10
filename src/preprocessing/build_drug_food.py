import json
import re
import pandas as pd
from src.config import DRUG_FOOD_JSON, PROCESSED_DIR
from src.preprocessing.text_utils import normalize_search_text, clean_whitespace

INTERACTION_RULES = {
    "avoid_alcohol": (
        r"\balcohol\b",
        "Alkol tüketiminden kaçınılmalıdır.",
    ),
    "avoid_grapefruit": (
        r"\bgrapefruit\b",
        "Greyfurt ve greyfurt suyundan kaçınılmalıdır.",
    ),
    "monitor_vitamin_k": (
        r"\bvitamin k\b|\bgreen leafy\b|\bspinach\b|\bbroccoli\b",
        "K vitamini içeren koyu yeşil yapraklı sebzeler sabit/kontrollü tüketilmelidir.",
    ),
    "separate_dairy_calcium": (
        r"\bdairy\b|\bcalcium\b|\bmilk\b|\byogurt\b|\bcheese\b",
        "Süt, yoğurt, peynir ve kalsiyum zengini besinlerle ilaç arasında zaman bırakılmalıdır.",
    ),
    "separate_iron": (
        r"\biron\b",
        "Demir içeren besin/takviyelerle eş zamanlı alıma dikkat edilmelidir.",
    ),
    "monitor_potassium": (
        r"\bpotassium\b|\bsalt substitute\b",
        "Yüksek potasyumlu besinler ve potasyum tuzları kontrollü tüketilmelidir.",
    ),
    "avoid_caffeine": (
        r"\bcaffeine\b|\bcoffee\b|\btea\b",
        "Kafein (kahve, koyu çay, enerji içeceği) sınırlandırılmalıdır.",
    ),
    "avoid_tyramine": (
        r"\btyramine\b|\baged cheese\b|\bfermented\b",
        "Tiramin zengini (eski peynir, fermente/işlenmiş et, turşu) besinlerden kaçınılmalıdır.",
    ),
    "avoid_anticoagulant_herbs": (
        r"\bgarlic\b|\bginger\b|\bginkgo\b|\bginseng\b|\bst\.?\s*john|\bchamomile\b|\bherbs?\b",
        "Kan sulandırıcı/etkileşimli bitkisel ürünler (sarımsak/zencefil takviyesi, sarı kantaron, ginkgo vb.) kullanılmamalıdır.",
    ),
    "avoid_licorice": (
        r"\blicorice\b",
        "Meyan kökü tüketiminden kaçınılmalıdır.",
    ),
    "avoid_high_fat": (
        r"\bhigh[- ]fat\b|\bfatty meal\b",
        "Aşırı yağlı öğünlerle birlikte alınmamalıdır.",
    ),
    "take_with_food": (
        r"\btake with food\b|\bwith a meal\b|\bwith meals\b|\bafter a meal\b",
        "İlaç yemekle birlikte / tok karnına alınmalıdır.",
    ),
    "take_empty_stomach": (
        r"\bempty stomach\b|\bbefore a meal\b|\bbefore meals\b|\bwithout food\b",
        "İlaç aç karnına alınmalıdır.",
    ),
}


def build_drug_food() -> pd.DataFrame:
    with open(DRUG_FOOD_JSON, "r", encoding="utf-8") as f:
        raw = json.load(f)

    records = []
    for idx, item in enumerate(raw, start=1):
        name = clean_whitespace(item.get("name"))
        if not name:
            continue
        interactions = [clean_whitespace(x) for x in (item.get("food_interactions") or []) if x and x.strip()]
        full_text = " ".join(interactions)
        full_lower = full_text.lower()

        tags = []
        tr_warnings = []
        for tag, (pattern, tr_msg) in INTERACTION_RULES.items():
            if re.search(pattern, full_lower):
                tags.append(tag)
                tr_warnings.append(tr_msg)

        records.append(
            {
                "drug_id": idx,
                "drug_name": name,
                "drug_name_norm": normalize_search_text(name),
                "interaction_count": len(interactions),
                "interactions_json": json.dumps(interactions, ensure_ascii=False),
                "interactions_text": full_text,
                "tags": ", ".join(tags),
                "tr_warnings_json": json.dumps(tr_warnings, ensure_ascii=False),
                "reference": clean_whitespace(item.get("reference")),
            }
        )

    df = pd.DataFrame(records).drop_duplicates(subset=["drug_name_norm"]).reset_index(drop=True)
    out_path = PROCESSED_DIR / "drug_food_interactions.parquet"
    df.to_parquet(out_path, index=False)
    return df


if __name__ == "__main__":
    df = build_drug_food()
    print(f"Drug-Food interactions: {len(df)} drugs")
