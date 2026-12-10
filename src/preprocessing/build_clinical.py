import json
import zipfile
import pandas as pd
from src.config import (
    PERSONALIZED_DIET_CSV,
    DIET_REC_CSV,
    REASONING_DIET_CSV,
    ISSAI_CASES_DIR,
    MEAL_PLAN_PARQUET_DIR,
    PROCESSED_DIR,
)
from src.preprocessing.text_utils import clean_whitespace


def build_clinical_patients() -> pd.DataFrame:
    # Dataset 1: Personalized_Diet_Recommendations (5000 rows)
    p1 = pd.read_csv(PERSONALIZED_DIET_CSV)
    df1 = pd.DataFrame(
        {
            "source": "ziya_personalized",
            "patient_id": "ZP_" + p1["Patient_ID"].astype(str),
            "age": pd.to_numeric(p1["Age"], errors="coerce"),
            "gender": p1["Gender"].fillna("Unknown"),
            "height_cm": pd.to_numeric(p1["Height_cm"], errors="coerce"),
            "weight_kg": pd.to_numeric(p1["Weight_kg"], errors="coerce"),
            "bmi": pd.to_numeric(p1["BMI"], errors="coerce"),
            "chronic_disease": p1["Chronic_Disease"].fillna("None"),
            "bp_systolic": pd.to_numeric(p1["Blood_Pressure_Systolic"], errors="coerce"),
            "bp_diastolic": pd.to_numeric(p1["Blood_Pressure_Diastolic"], errors="coerce"),
            "cholesterol_mg_dl": pd.to_numeric(p1["Cholesterol_Level"], errors="coerce"),
            "glucose_mg_dl": pd.to_numeric(p1["Blood_Sugar_Level"], errors="coerce"),
            "allergies": p1["Allergies"].fillna("None"),
            "food_aversions": p1["Food_Aversions"].fillna("None"),
            "preferred_cuisine": p1["Preferred_Cuisine"].fillna("Any"),
            "current_calories": pd.to_numeric(p1["Caloric_Intake"], errors="coerce"),
            "recommended_calories": pd.to_numeric(p1["Recommended_Calories"], errors="coerce"),
            "recommended_protein_g": pd.to_numeric(p1["Recommended_Protein"], errors="coerce"),
            "recommended_carbs_g": pd.to_numeric(p1["Recommended_Carbs"], errors="coerce"),
            "recommended_fat_g": pd.to_numeric(p1["Recommended_Fats"], errors="coerce"),
            "diet_recommendation": p1["Recommended_Meal_Plan"].fillna("Balanced Diet"),
        }
    )

    # Dataset 2: diet_recommendations_dataset (1000 rows)
    p2 = pd.read_csv(DIET_REC_CSV)
    df2 = pd.DataFrame(
        {
            "source": "ziya_diet_rec",
            "patient_id": "ZD_" + p2["Patient_ID"].astype(str),
            "age": pd.to_numeric(p2["Age"], errors="coerce"),
            "gender": p2["Gender"].fillna("Unknown"),
            "height_cm": pd.to_numeric(p2["Height_cm"], errors="coerce"),
            "weight_kg": pd.to_numeric(p2["Weight_kg"], errors="coerce"),
            "bmi": pd.to_numeric(p2["BMI"], errors="coerce"),
            "chronic_disease": p2["Disease_Type"].fillna("None"),
            "bp_systolic": pd.to_numeric(p2["Blood_Pressure_mmHg"], errors="coerce"),
            "bp_diastolic": pd.NA,
            "cholesterol_mg_dl": pd.to_numeric(p2["Cholesterol_mg/dL"], errors="coerce"),
            "glucose_mg_dl": pd.to_numeric(p2["Glucose_mg/dL"], errors="coerce"),
            "allergies": p2["Allergies"].fillna("None"),
            "food_aversions": p2["Dietary_Restrictions"].fillna("None"),
            "preferred_cuisine": p2["Preferred_Cuisine"].fillna("Any"),
            "current_calories": pd.to_numeric(p2["Daily_Caloric_Intake"], errors="coerce"),
            "recommended_calories": pd.NA,
            "recommended_protein_g": pd.NA,
            "recommended_carbs_g": pd.NA,
            "recommended_fat_g": pd.NA,
            "diet_recommendation": p2["Diet_Recommendation"].fillna("Balanced"),
        }
    )

    combined = pd.concat([df1, df2], ignore_index=True)

    # Derived clinical flags (useful for ML & rule validation)
    combined["high_glucose_flag"] = combined["glucose_mg_dl"] >= 126
    combined["high_cholesterol_flag"] = combined["cholesterol_mg_dl"] >= 200
    combined["high_bp_flag"] = combined["bp_systolic"] >= 140

    out_path = PROCESSED_DIR / "clinical_patients.parquet"
    combined.to_parquet(out_path, index=False)
    return combined


def build_issai_cases() -> int:
    # Only English zips (skip *_tr.zip which are Russian translations)
    en_zips = ["cases_results.zip", "cases_results_1.zip", "cases_results_2.zip"]
    records = []

    for zname in en_zips:
        zpath = ISSAI_CASES_DIR / zname
        if not zpath.exists():
            continue
        with zipfile.ZipFile(zpath, "r") as zf:
            for member in sorted(zf.namelist()):
                if member.endswith("/") or "__MACOSX" in member or not member.endswith(".txt"):
                    continue
                text = zf.read(member).decode("utf-8", errors="replace").strip()
                if not text:
                    continue
                records.append(
                    {
                        "source_zip": zname,
                        "file_name": member.split("/")[-1],
                        "content": text,
                    }
                )

    out_path = PROCESSED_DIR / "clinical_cases.jsonl"
    with open(out_path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return len(records)


def build_diet_constraints() -> pd.DataFrame:
    df = pd.read_csv(REASONING_DIET_CSV)
    df.columns = [
        c.strip().lower().replace(" ", "_").replace("(", "").replace(")", "").replace(",", "").replace("-", "_")
        for c in df.columns
    ]
    out_path = PROCESSED_DIR / "diet_constraints.parquet"
    df.to_parquet(out_path, index=False)
    return df


def build_meal_plan_examples() -> int:
    frames = []
    for split, fname in [("train", "train-00000-of-00001.parquet"), ("validation", "validation-00000-of-00001.parquet")]:
        p = MEAL_PLAN_PARQUET_DIR / fname
        if p.exists():
            d = pd.read_parquet(p)
            d["split"] = split
            frames.append(d)

    if not frames:
        return 0

    df = pd.concat(frames, ignore_index=True)
    out_path = PROCESSED_DIR / "meal_plan_examples.jsonl"
    count = 0
    with open(out_path, "w", encoding="utf-8") as f:
        for _, row in df.iterrows():
            rec = {
                "id": str(row.get("id", "")),
                "split": row["split"],
                "prompt": clean_whitespace(str(row.get("prompt", ""))),
                "completion": str(row.get("completion", "")),
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            count += 1
    return count


if __name__ == "__main__":
    p = build_clinical_patients()
    c = build_issai_cases()
    dc = build_diet_constraints()
    mp = build_meal_plan_examples()
    print(f"Patients: {len(p)} | ISSAI cases: {c} | Constraints: {len(dc)} | Meal examples: {mp}")
