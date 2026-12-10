import json
import sqlite3
from pathlib import Path
import joblib
import pandas as pd
from scipy import sparse
from sklearn.metrics.pairwise import cosine_similarity

from src.config import BASE_DIR, DB_PATH
from src.preprocessing.text_utils import normalize_search_text
from src.rules.clinical_rules import generate_pes_diagnoses
from src.rules.engine import analyze_patient
from src.rules.models import PatientProfile, BloodValues, FilterConstraints
from src.ai.meal_optimizer import optimize_weekly_menu

MODELS_DIR = BASE_DIR / "models"

DIET_LABEL_TR = {
    "Balanced": "Dengeli Beslenme (Balanced)",
    "Low_Carb": "Düşük Karbonhidratlı Diyet (Low-Carb)",
    "Low_Fat": "Düşük Yağlı / Kolesterol Kontrollü Diyet (Low-Fat)",
    "Low_Sodium": "Düşük Sodyumlu / DASH Diyeti (Low-Sodium)",
    "High_Protein": "Yüksek Proteinli Diyet (High-Protein)",
}


def _map_disease_to_en(hastaliklar: list[str]) -> tuple[str, list[str]]:
    """ML modelinin tanıdığı kronik hastalığı eşler; model kapsamı dışındaki hastalıkları ayrıca döndürür."""
    matched: list[str] = []
    unmapped: list[str] = []

    for h in hastaliklar:
        n = normalize_search_text(h)
        if not n:
            continue
        if "diyabet" in n or "insulin" in n:
            if "Diabetes" not in matched:
                matched.append("Diabetes")
        elif "hipertansiyon" in n or "tansiyon" in n:
            if "Hypertension" not in matched:
                matched.append("Hypertension")
        elif "kalp" in n or "kolesterol" in n or "hiperlipidemi" in n:
            if "Heart Disease" not in matched:
                matched.append("Heart Disease")
        elif "obez" in n:
            if "Obesity" not in matched:
                matched.append("Obesity")
        else:
            unmapped.append(h)

    primary = matched[0] if matched else "None"
    return primary, unmapped


def _map_allergy_to_en(alerjiler: list[str]) -> str:
    joined = normalize_search_text(" ".join(alerjiler))
    if "gluten" in joined or "colyak" in joined:
        return "Gluten Intolerance"
    if "laktoz" in joined or "sut" in joined:
        return "Lactose Intolerance"
    if "kuruyemis" in joined or "fistik" in joined or "ceviz" in joined:
        return "Nut Allergy"
    return "None"


def _map_food_aversion_to_en(sevmedigi_yemekler: list[str]) -> str:
    joined = normalize_search_text(" ".join(sevmedigi_yemekler))
    if any(k in joined for k in ("acili", "aci", "baharat", "pul biber")):
        return "Spicy"
    if any(k in joined for k in ("tatli", "seker", "serbet")):
        return "Sweet"
    if any(k in joined for k in ("tuzlu", "tursu", "salamura")):
        return "Salty"
    return "None"


def _compute_clinical_dash_targets(
    patient: PatientProfile,
    enerji_ozet: dict,
    constraints: dict | None = None,
) -> dict:
    """DASH / TÜBER / AHA klinik kılavuzlarına göre günlük referans hedefleri hesaplar."""
    c = constraints or {}
    kcal = float(enerji_ozet["hedef_kalori_kcal"])
    diseases_norm = normalize_search_text(" ".join(patient.hastaliklar))
    bv = patient.kan_degerleri

    has_cardiometabolic = (
        any(k in diseases_norm for k in ("diyabet", "hipertansiyon", "kolesterol", "hiperlipidemi", "kalp", "karaciger", "nafld"))
        or (bv.ldl is not None and bv.ldl >= 130)
        or (bv.total_kolesterol is not None and bv.total_kolesterol >= 200)
        or (bv.tansiyon_sistolik is not None and bv.tansiyon_sistolik >= 130)
        or (bv.hba1c is not None and bv.hba1c >= 6.5)
    )
    has_glycemic = (
        any(k in diseases_norm for k in ("diyabet", "insulin", "pkos", "pcos"))
        or (bv.aclik_glukoz is not None and bv.aclik_glukoz >= 100)
        or (bv.hba1c is not None and bv.hba1c >= 5.7)
        or (bv.trigliserid is not None and bv.trigliserid >= 150)
    )
    restrict_k = bool(c.get("exclude_high_potassium"))

    sat_fat_pct = 0.07 if has_cardiometabolic else 0.10
    max_sat_fat_g = round((kcal * sat_fat_pct) / 9.0, 1)

    min_fiber_g = round(max(float(c.get("min_fiber_g") or 25), (kcal / 1000.0) * 14.0), 1)

    if restrict_k:
        veg_servings = 3.0
    elif kcal < 1600:
        veg_servings = 3.0
    elif kcal <= 2100:
        veg_servings = 4.0
    else:
        veg_servings = 5.0

    if has_glycemic or restrict_k:
        fruit_servings = 2.0
    elif kcal < 1600:
        fruit_servings = 2.0
    elif kcal <= 2200:
        fruit_servings = 3.0
    else:
        fruit_servings = 4.0

    return {
        "max_daily_saturated_fat_g": max_sat_fat_g,
        "min_daily_fiber_g": min_fiber_g,
        "min_daily_servings_of_vegetables": veg_servings,
        "min_daily_servings_of_fruit": fruit_servings,
    }


class DietAI:
    def __init__(self, models_dir: Path = MODELS_DIR) -> None:
        self.clf_bundle = joblib.load(models_dir / "diet_classifier.joblib")
        self.vec_bundle = joblib.load(models_dir / "recipe_vectorizer.joblib")
        self.tfidf_matrix = sparse.load_npz(models_dir / "recipe_tfidf_matrix.npz")
        self.case_bundle = joblib.load(models_dir / "case_retriever.joblib")
        self.case_matrix = sparse.load_npz(models_dir / "case_tfidf_matrix.npz")

    def _build_patient_features(self, patient: PatientProfile, bmi: float) -> tuple[pd.DataFrame, dict]:
        bv = patient.kan_degerleri
        diseases_norm = normalize_search_text(" ".join(patient.hastaliklar))
        gender_en = "Male" if normalize_search_text(patient.cinsiyet) in ("erkek", "e", "male", "m") else "Female"

        missing_biochem: list[str] = []
        derived_notes: list[str] = []

        # Tansiyon sistolik
        if bv.tansiyon_sistolik is not None:
            bp_sis = float(bv.tansiyon_sistolik)
        else:
            bp_sis = 120.0
            missing_biochem.append("Tansiyon (Sistolik)")

        # Total kolesterol (yoksa LDL'den Friedewald yaklaşımı, o da yoksa referans)
        if bv.total_kolesterol is not None:
            chol = float(bv.total_kolesterol)
        elif bv.ldl is not None:
            hdl_est = float(bv.hdl) if bv.hdl is not None else 50.0
            tg_part = min(float(bv.trigliserid), 400.0) / 5.0 if bv.trigliserid is not None else 25.0
            chol = round(float(bv.ldl) + hdl_est + tg_part, 1)
            derived_notes.append(f"Total Kolesterol girilmediği için LDL'den yaklaşık değer (~{chol} mg/dL) türetildi")
        else:
            chol = 185.0
            missing_biochem.append("Total Kolesterol")

        # Açlık glukoz (yoksa HbA1c'den ADA eAG yaklaşımı, o da yoksa referans)
        if bv.aclik_glukoz is not None:
            gluc = float(bv.aclik_glukoz)
        elif bv.hba1c is not None:
            gluc = round(max(70.0, 28.7 * float(bv.hba1c) - 46.7), 1)
            derived_notes.append(f"Açlık Glukoz girilmediği için HbA1c'den ortalama glukoz (~{gluc} mg/dL) türetildi")
        else:
            gluc = 95.0
            missing_biochem.append("Açlık Glukoz")

        # Metabolik risk sayacı: ölçüm varsa ölçümden, yoksa tanı/diğer ölçümlerden beslenir
        has_gluc_risk = (
            gluc >= 126
            or (bv.hba1c is not None and bv.hba1c >= 6.5)
            or "diyabet" in diseases_norm
        )
        has_bp_risk = (
            bp_sis >= 140
            or (bv.tansiyon_diyastolik is not None and bv.tansiyon_diyastolik >= 90)
            or "hipertansiyon" in diseases_norm
        )
        has_chol_risk = (
            chol >= 200
            or (bv.ldl is not None and bv.ldl >= 160)
            or "kolesterol" in diseases_norm
            or "hiperlipidemi" in diseases_norm
        )
        metabolic_risk = int(bmi >= 30) + int(has_gluc_risk) + int(has_bp_risk) + int(has_chol_risk)

        primary_disease, unmapped_diseases = _map_disease_to_en(patient.hastaliklar)

        df = pd.DataFrame(
            [
                {
                    "age": patient.yas,
                    "height_cm": patient.boy_cm,
                    "weight_kg": patient.kilo_kg,
                    "bmi": bmi,
                    "bp_systolic": bp_sis,
                    "cholesterol_mg_dl": chol,
                    "glucose_mg_dl": gluc,
                    "bmi_x_glucose": bmi * gluc / 100.0,
                    "metabolic_risk_count": metabolic_risk,
                    "gender": gender_en,
                    "chronic_disease": primary_disease,
                    "allergies": _map_allergy_to_en(patient.alerjiler),
                    "food_aversions": _map_food_aversion_to_en(patient.sevmedigi_yemekler),
                }
            ]
        )
        meta = {
            "missing_biochem": missing_biochem,
            "derived_notes": derived_notes,
            "unmapped_diseases": unmapped_diseases,
        }
        return df, meta

    def predict_ml_insights(
        self,
        patient: PatientProfile,
        enerji_ozet: dict,
        constraints: dict | None = None,
    ) -> dict:
        row_df, meta = self._build_patient_features(patient, enerji_ozet["bki"])

        clf = self.clf_bundle["pipeline"]
        clf_cols = self.clf_bundle["num_cols"] + self.clf_bundle["cat_cols"]
        probs = clf.predict_proba(row_df[clf_cols])[0]
        classes = self.clf_bundle["classes"]
        ranked_classes = sorted(zip(classes, probs), key=lambda x: -x[1])
        best_label, best_prob = ranked_classes[0]

        # Eksik biyokimya veya model kapsamı dışı hastalık varsa şeffaf güven notu oluştur
        note_parts: list[str] = []
        if meta["missing_biochem"]:
            note_parts.append(
                f"Eksik biyokimya ({', '.join(meta['missing_biochem'])}) nedeniyle ML strateji tahmini "
                "referans değerlerle sınırlı güvenle üretilmiştir."
            )
        if meta["derived_notes"]:
            note_parts.append("; ".join(meta["derived_notes"]) + ".")
        if meta["unmapped_diseases"]:
            note_parts.append(
                f"ML sınıflandırıcı şu hastalıkları doğrudan modellemez ({', '.join(meta['unmapped_diseases'])}); "
                "bu durumlar için klinik kural motoru önceliklidir."
            )
        guven_notu = " ".join(note_parts) if note_parts else None

        # Klinik kılavuz tabanlı DASH / TÜBER referans hedefleri
        dash_targets = _compute_clinical_dash_targets(patient, enerji_ozet, constraints)

        return {
            "kullanilan_model": self.clf_bundle.get("model_name", "RandomForest"),
            "onerilen_diyet_stratejisi": DIET_LABEL_TR.get(best_label, best_label),
            "guven_skoru": round(float(best_prob) * 100, 1),
            "eksik_biyokimya": meta["missing_biochem"],
            "ml_kapsam_disi_hastaliklar": meta["unmapped_diseases"],
            "guven_notu": guven_notu,
            "olasilik_dagilimi": [
                {"strateji": DIET_LABEL_TR.get(c, c), "olasilik_yuzde": round(float(p) * 100, 1)}
                for c, p in ranked_classes[:3]
            ],
            "ml_dash_hedefleri": dash_targets,
        }

    def retrieve_similar_cases(self, patient: PatientProfile, top_k: int = 2) -> list[dict]:
        primary_disease, _ = _map_disease_to_en(patient.hastaliklar)
        bv = patient.kan_degerleri
        biochem_terms: list[str] = []
        if (bv.hba1c is not None and bv.hba1c >= 5.7) or (bv.aclik_glukoz is not None and bv.aclik_glukoz >= 100):
            biochem_terms.append("diabetes hyperglycemia")
        if (bv.tansiyon_sistolik is not None and bv.tansiyon_sistolik >= 130) or (bv.tansiyon_diyastolik is not None and bv.tansiyon_diyastolik >= 85):
            biochem_terms.append("hypertension")
        if (bv.ldl is not None and bv.ldl >= 130) or (bv.total_kolesterol is not None and bv.total_kolesterol >= 200) or (bv.trigliserid is not None and bv.trigliserid >= 150):
            biochem_terms.append("hyperlipidemia cholesterol")
        if (bv.ferritin is not None and bv.ferritin < 20) or (bv.hemoglobin is not None and bv.hemoglobin < 12):
            biochem_terms.append("anemia iron deficiency")
        if (bv.egfr is not None and bv.egfr < 60) or (bv.kreatinin is not None and bv.kreatinin > 1.3) or (bv.potasyum is not None and bv.potasyum >= 5.1):
            biochem_terms.append("chronic kidney disease")
        if bv.tsh is not None and bv.tsh > 4.2:
            biochem_terms.append("hypothyroidism")
        if bv.urik_asit is not None and bv.urik_asit >= 7.0:
            biochem_terms.append("gout hyperuricemia")

        query_parts = [
            primary_disease,
            " ".join(patient.hastaliklar),
            " ".join(patient.ilaclar),
            " ".join(biochem_terms),
        ]
        q = " ".join(p for p in query_parts if p and p != "None")
        if not q.strip():
            return []
        q_vec = self.case_bundle["vectorizer"].transform([q])
        sims = cosine_similarity(q_vec, self.case_matrix).flatten()
        top_idxs = sims.argsort()[::-1][:top_k]

        out = []
        for idx in top_idxs:
            if sims[idx] <= 0.02:
                continue
            case = self.case_bundle["cases"][int(idx)]
            out.append(
                {
                    "vaka_dosyasi": case["file_name"],
                    "benzerlik": round(float(sims[idx]), 3),
                    "ozet": case["content"][:320].replace("\n", " ") + "...",
                }
            )
        return out

    def rank_safe_recipes_ml(
        self,
        patient: PatientProfile,
        constraints_dict: dict,
        per_category: int = 24,
    ) -> dict[str, list[dict]]:
        c = FilterConstraints(**constraints_dict)

        def _query(strict_mode: bool = True):
            where = ["1=1"]
            params = []

            if c.exclude_gluten:
                where.append("has_gluten = 0")
            if c.exclude_dairy:
                where.append("has_dairy = 0")
            if c.exclude_nuts:
                where.append("has_nuts = 0")
            if c.exclude_egg:
                where.append("has_egg = 0")
            if c.exclude_seafood:
                where.append("has_seafood = 0")
            if c.exclude_added_sugar:
                where.append("has_added_sugar = 0")
            if c.exclude_pastry_fried:
                where.append("is_pastry_or_fried = 0")
            if c.exclude_high_potassium:
                where.append("high_potassium_risk = 0")
            if c.exclude_high_purine:
                where.append("high_purine_risk = 0")
            if c.limit_vitamin_k:
                where.append("high_vitamin_k_risk = 0")
            if c.vegan_only:
                where.append("is_vegan = 1")
            elif c.vegetarian_only:
                where.append("is_vegetarian = 1")

            if strict_mode:
                where.append("nutrition_coverage >= 0.5")
                if c.exclude_high_gi:
                    where.append("high_gi_risk = 0")
                if c.min_health_score:
                    where.append("health_score >= ?")
                    params.append(c.min_health_score)
                if c.max_portion_sodium_mg:
                    where.append("est_sodium_mg <= ?")
                    params.append(c.max_portion_sodium_mg)
                if c.max_portion_sat_fat_g:
                    where.append("est_sat_fat_g <= ?")
                    params.append(c.max_portion_sat_fat_g)

            disliked = [normalize_search_text(x) for x in patient.sevmedigi_yemekler if x and x.strip()]
            forbidden = list(set(disliked + [normalize_search_text(x) for x in c.forbidden_keywords if x]))
            for kw in forbidden:
                if kw:
                    where.append("search_text NOT LIKE ?")
                    params.append(f"%{kw}%")

            sql = f"""
                SELECT recipe_id, title, category, cooking_methods, ingredient_names,
                       est_kcal, est_protein_g, est_carbs_g, est_fat_g, est_fiber_g,
                       est_sodium_mg, est_potassium_mg, est_sat_fat_g, health_score
                FROM turkish_recipes
                WHERE {' AND '.join(where)}
            """
            with sqlite3.connect(DB_PATH) as conn:
                return conn.execute(sql, params).fetchall()

        rows = _query(strict_mode=True)
        # Eğer çok fazla kısıt aynı anda çakışıp havuzu daralttıysa kademeli gevşet (alerji/ilaç/sevmediği kesin korunur!)
        if len(rows) < 25:
            rows = _query(strict_mode=False)

        liked_str = " ".join(normalize_search_text(x) for x in patient.sevdigi_yemekler if x)
        healthy_query = f"{liked_str} {liked_str} firin haslama izgara zeytinyagi sebze corba salata"
        q_vec = self.vec_bundle["vectorizer"].transform([healthy_query])
        id_to_idx = self.vec_bundle["id_to_idx"]

        valid_rows = [r for r in rows if int(r[0]) in id_to_idx]
        target_cats = ["kahvaltı", "çorba", "ana yemek", "salata", "atıştırmalık"]
        grouped: dict[str, list[dict]] = {cat: [] for cat in target_cats}
        if not valid_rows:
            return grouped

        idxs = [id_to_idx[int(r[0])] for r in valid_rows]
        sims = cosine_similarity(q_vec, self.tfidf_matrix[idxs]).flatten()

        for r, sim in zip(valid_rows, sims):
            (rid, title, cat, methods, ings, kcal, pro, cho, fat, fib, sod, pot, sat, hscore) = r
            if cat not in grouped:
                continue
            combined_score = round(float(sim) * 0.7 + (float(hscore) / 100.0) * 0.3, 4)
            grouped[cat].append(
                {
                    "recipe_id": int(rid),
                    "tarif_adi": title,
                    "kategori": cat,
                    "pisirme_yontemi": methods or "-",
                    "malzemeler": ings,
                    "est_kcal": float(kcal or 0),
                    "est_protein_g": float(pro or 0),
                    "est_carbs_g": float(cho or 0),
                    "est_fat_g": float(fat or 0),
                    "est_fiber_g": float(fib or 0),
                    "est_sodium_mg": float(sod or 0),
                    "est_potassium_mg": float(pot or 0),
                    "est_sat_fat_g": float(sat or 0),
                    "health_score": float(hscore or 60),
                    "ml_benzerlik_skoru": combined_score,
                }
            )

        for cat in grouped:
            grouped[cat].sort(key=lambda x: -x["ml_benzerlik_skoru"])
            grouped[cat] = grouped[cat][:per_category]

        return grouped

    def build_full_plan(self, patient: PatientProfile) -> dict:
        assessment = analyze_patient(patient, include_recipes=False).to_dict()
        ml_insights = self.predict_ml_insights(
            patient, assessment["enerji_ve_makrolar"], assessment["kisitlar"]
        )
        pes_diagnoses = generate_pes_diagnoses(
            patient, assessment["enerji_ve_makrolar"], assessment["klinik_bulgular"]
        )
        similar_cases = self.retrieve_similar_cases(patient, top_k=2)
        ranked_recipes = self.rank_safe_recipes_ml(patient, assessment["kisitlar"], per_category=24)
        weekly_plan, menu_summary = optimize_weekly_menu(
            assessment["enerji_ve_makrolar"],
            assessment["kisitlar"],
            assessment["ilac_etkilesimleri"],
            ranked_recipes,
            gunluk_insulin_dozu=patient.gunluk_insulin_dozu,
            sevmedigi_yemekler=patient.sevmedigi_yemekler,
        )

        return {
            "hasta_ozeti": assessment["hasta_ozeti"],
            "enerji_ve_makrolar": assessment["enerji_ve_makrolar"],
            "degisim_listesi": assessment["degisim_listesi"],
            "pes_tanilari": pes_diagnoses,
            "ml_tahmini": ml_insights,
            "benzer_klinik_vakalar": similar_cases,
            "klinik_bulgular": assessment["klinik_bulgular"],
            "ilac_etkilesimleri": assessment["ilac_etkilesimleri"],
            "kisitlar": assessment["kisitlar"],
            "ml_onerilen_tarifler": {k: v[:5] for k, v in ranked_recipes.items()},
            "haftalik_menu": weekly_plan,
            "menu_optimizasyon_ozeti": menu_summary,
        }


def generate_homework_report_md(plan: dict) -> str:
    h = plan["hasta_ozeti"]
    e = plan["enerji_ve_makrolar"]
    m = e["makrolar"]
    d = plan["degisim_listesi"]
    ml = plan["ml_tahmini"]
    opt = plan["menu_optimizasyon_ozeti"]

    lines = [
        f"# Kişiselleştirilmiş Tıbbi Beslenme Tedavisi Raporu (ADIME) — {h['ad_soyad']}",
        "",
        "## 1. Hasta Değerlendirmesi (Assessment)",
        f"- **Yaş / Cinsiyet:** {h['yas']} yaş / {h['cinsiyet'].capitalize()}",
        f"- **Boy / Mevcut Ağırlık:** {h['boy_cm']} cm / {h['kilo_kg']} kg",
        f"- **BKİ (BMI):** {e['bki']} kg/m² (**{e['bki_sinifi']}**)",
        f"- **İdeal Ağırlık:** {e['ideal_kilo_kg']} kg" + (f" | **Düzeltilmiş Ağırlık:** {e['duzeltilmis_kilo_kg']} kg" if e["duzeltilmis_kilo_kg"] else ""),
        f"- **Tanılı Hastalıklar:** {', '.join(h['hastaliklar']) or 'Belirtilmedi'}",
        f"- **Kullandığı İlaçlar:** {', '.join(h['ilaclar']) or 'Yok'}",
        f"- **Sevdiği / Sevmediği Yemekler:** {', '.join(h['sevdigi_yemekler']) or '-'} / {', '.join(h['sevmedigi_yemekler']) or '-'}",
        "",
        "## 2. Beslenme Tanısı — PES Formatı (Diagnosis)",
    ]
    for pes in plan.get("pes_tanilari", []):
        lines.append(f"- {pes}")

    lines.extend(
        [
            "",
            "## 3. Enerji, Makro Hedefleri & Türkiye Değişim Listesi (Intervention)",
            f"- **BMH (Mifflin-St Jeor):** {e['bmh_kcal']} kcal | **TDEE:** {e['tdee_kcal']} kcal",
            f"- **Hedef Günlük Enerji:** **{e['hedef_kalori_kcal']} kcal/gün** | **Su Hedefi:** {e['gunluk_su_ml']} ml",
            f"- **Makro Hedefi:** CHO `{m['karbonhidrat_g']} g (%{m['karbonhidrat_yuzde']})` | PRO `{m['protein_g']} g (%{m['protein_yuzde']})` | YAĞ `{m['yag_g']} g (%{m['yag_yuzde']})`",
            f"- **ML Klinik Strateji ({ml['kullanilan_model']}):** {ml['onerilen_diyet_stratejisi']} *(Güven: %{ml['guven_skoru']})*",
            *(
                [f"  - *ML Veri/Kapsam Notu:* {ml['guven_notu']}"]
                if ml.get("guven_notu")
                else []
            ),
            "",
            "| Besin Grubu | Günlük Değişim |",
            "| :--- | :---: |",
            f"| Süt / Yoğurt | {d['sut_yogurt']} |",
            f"| Et / Yumurta / Peynir | {d['et_yumurta_peynir']} |",
            *(
                [f"| Bitkisel Protein (Kurubaklagil / Tofu) | {d['bitkisel_protein']} |"]
                if d.get("bitkisel_protein", 0) > 0
                else []
            ),
            f"| Ekmek / Tahıl / Kurubaklagil (EYG) | {d['ekmek_tahil_eyg']} |",
            f"| Sebze | {d['sebze']} |",
            f"| Meyve | {d['meyve']} |",
            f"| Yağ | {d['yag']} |",
            f"| **Değişim Toplam** | **{d['degisim_toplam_kcal']} kcal** |",
            *(
                ["", f"> *Değişim Notu:* {d['degisim_notu']}"]
                if d.get("degisim_notu")
                else []
            ),
            "",
            "## 4. Kan Değerleri & Tıbbi Beslenme Kuralları",
        ]
    )

    for b in plan["klinik_bulgular"]:
        lines.append(f"- **{b['kategori']}** (*{b['bulgu']}*): {b['beslenme_kurali']}")

    lines.extend(["", "## 5. İlaç–Besin ve İlaç–Mikro Besin Etkileşimleri (DrugBank 6.0)"])
    for ilac in plan["ilac_etkilesimleri"]:
        uyarilar = "; ".join(ilac["turkce_uyarilar"]) if ilac["turkce_uyarilar"] else "Özel uyarı yok."
        lines.append(f"- **{ilac['girilen_ilac']}** (*{ilac['eslesen_etken_madde'] or 'Eşleşmedi'}*): {uyarilar}")

    cho_info = opt.get("karbonhidrat_sayimi", {})
    if cho_info:
        lines.extend(
            [
                "",
                "## 6. Öğün Bazlı Karbonhidrat Sayımı (15 g = 1 CHO Değişimi)",
                f"- **Hedef Günlük CHO:** `{cho_info['hedef_gunluk_cho_g']} g` (**{cho_info['hedef_gunluk_cho_degisimi']} CHO değişimi**) | "
                f"**7 Günlük Menü Ort.:** `{opt['ortalama_karbonhidrat_g']} g` (**{cho_info['ortalama_gunluk_cho_degisimi']} CHO değişimi**)",
            ]
        )
        if cho_info.get("insulin_cho_orani_500_kurali"):
            lines.append(
                f"- **İnsülin/Karbonhidrat Oranı (500 Kuralı):** 1 Ünite hızlı etkili insülin ≈ **{cho_info['insulin_cho_orani_500_kurali']} g CHO** "
                f"*(Günlük toplam insülin: {cho_info['gunluk_insulin_dozu']} Ü — yalnızca eğitim amaçlıdır, doz kararı hekime aittir)*"
            )
        lines.extend(
            [
                "",
                "| Öğün | Ort. CHO (g) | Ort. Net CHO (g) | CHO Değişimi (15 g) |",
                "| :--- | :---: | :---: | :---: |",
            ]
        )
        meal_labels = [
            ("kahvalti", "Kahvaltı"),
            ("kusluk", "Kuşluk Ara Öğün"),
            ("ogle", "Öğle"),
            ("ikindi", "İkindi Ara Öğün"),
            ("aksam", "Akşam"),
        ]
        for mk, mlbl in meal_labels:
            v = cho_info["ogun_ortalamalari"][mk]
            lines.append(f"| {mlbl} | {v['ort_cho_g']} g | {v['ort_net_cho_g']} g | {v['ort_cho_degisimi']} |")

    lines.extend(
        [
            "",
            "## 7. 7 Günlük Optimize Edilmiş Türk Mutfağı Menü Planı",
            f"> **Optimizasyon Özeti:** 7 Günlük Ortalama **{opt['ortalama_gunluk_kcal']} kcal** (Hedef: {opt['hedef_kalori_kcal']} kcal — **%{opt['ortalama_kalori_uyum_yuzde']} uyum**) | "
            f"Ort. PRO: `{opt['ortalama_protein_g']} g` | Ort. CHO: `{opt['ortalama_karbonhidrat_g']} g` | Ort. YAĞ: `{opt['ortalama_yag_g']} g` | Ort. Lif: `{opt['ortalama_lif_g']} g` | Ort. Sodyum: `{opt['ortalama_sodyum_mg']} mg`",
            "",
        ]
    )

    for g in plan["haftalik_menu"]:
        t = g["gunluk_toplam"]
        oc = g.get("ogun_cho_sayimi", {})
        fmt_c = lambda k: f" *[{oc[k]['cho_g']}g CHO / {oc[k]['cho_degisimi']} değ.]*" if k in oc else ""
        lines.extend(
            [
                f"### {g['gun']} *(Toplam: {t['kcal']} kcal — %{g['kalori_uyum_yuzde']} uyum | PRO: {t['protein_g']}g, CHO: {t['karbonhidrat_g']}g [{t.get('cho_degisimi', '')} değ.], YAĞ: {t['yag_g']}g, Lif: {t['lif_g']}g, Na: {t['sodyum_mg']}mg)*",
                f"- **Kahvaltı:** {g['kahvalti']}{fmt_c('kahvalti')}",
                f"- **Kuşluk:** {g['kusluk_ara_ogun']}{fmt_c('kusluk')}",
                f"- **Öğle:** {g['ogle']}{fmt_c('ogle')}",
                f"- **İkindi:** {g['ikindi_ara_ogun']}{fmt_c('ikindi')}",
                f"- **Akşam:** {g['aksam']}{fmt_c('aksam')}",
                f"- **İlaç & Su:** {g['ilac_ve_su_notu']}",
                "",
            ]
        )

    similar_cases = plan.get("benzer_klinik_vakalar") or []
    if similar_cases:
        lines.extend(["", "## 8. Benzer Klinik Vakalar (Referans RAG)"])
        for sc in similar_cases:
            lines.append(f"- **{sc['vaka_dosyasi']}** *(Benzerlik: {sc['benzerlik']})*: {sc['ozet']}")

    lines.append("---")
    lines.append("*Not: Beslenme Bakım Süreci (ADIME) ve diyetisyenlik eğitimi desteği için üretilmiştir.*")
    return "\n".join(lines)


if __name__ == "__main__":
    ai = DietAI()
    demo = PatientProfile(
        ad_soyad="Ayşe Yılmaz",
        yas=54,
        cinsiyet="kadin",
        boy_cm=162,
        kilo_kg=84,
        aktivite_duzeyi="hafif",
        hedef="kilo_verme",
        hastaliklar=["Tip 2 Diyabet", "Hipertansiyon"],
        ilaclar=["Glucophage", "Coumadin", "Euthyrox"],
        kan_degerleri=BloodValues(
            aclik_glukoz=148,
            hba1c=7.4,
            ldl=155,
            trigliserid=195,
            tansiyon_sistolik=145,
            tansiyon_diyastolik=92,
            ferritin=14,
            d_vitamini=16,
        ),
        sevdigi_yemekler=["tavuk", "mercimek", "kabak", "yoğurt"],
        sevmedigi_yemekler=["patlıcan", "pırasa", "balık"],
    )
    res = ai.build_full_plan(demo)
    print(generate_homework_report_md(res))
