import json
import sqlite3
from src.config import DB_PATH
from src.rules.models import FilterConstraints
from src.preprocessing.text_utils import normalize_search_text

# Türkiye'de sık kullanılan ticari marka / Türkçe etken madde -> DrugBank İngilizce etken madde eşleşmesi (100+ ilaç)
TR_DRUG_ALIASES = {
    # Antikoagülan & Antiplatelet
    "coumadin": "warfarin",
    "varfarin": "warfarin",
    "coraspin": "acetylsalicylic acid",
    "ecopirin": "acetylsalicylic acid",
    "aspirin": "acetylsalicylic acid",
    "plavix": "clopidogrel",
    "karum": "clopidogrel",
    "pingel": "clopidogrel",
    "xarelto": "rivaroxaban",
    "eliquis": "apixaban",
    "pradaxa": "dabigatran etexilate",
    "brilinta": "ticagrelor",
    # Diyabet & Endokrin
    "glucophage": "metformin",
    "matofin": "metformin",
    "glifor": "metformin",
    "diaformin": "metformin",
    "jardiance": "empagliflozin",
    "forxiga": "dapagliflozin",
    "januvia": "sitagliptin",
    "galvus": "vildagliptin",
    "trayenta": "linagliptin",
    "diamicron": "gliclazide",
    "betanorm": "gliclazide",
    "amaryl": "glimepiride",
    "piogtan": "pioglitazone",
    "glifix": "pioglitazone",
    "glucobay": "acarbose",
    "ozempic": "semaglutide",
    "saxenda": "liraglutide",
    "victoza": "liraglutide",
    "lantus": "insulin glargine",
    "levemir": "insulin detemir",
    "humalog": "insulin lispro",
    "novorapid": "insulin aspart",
    "insülin": "insulin human",
    "insulin": "insulin human",
    # Tiroid
    "euthyrox": "levothyroxine",
    "levotiron": "levothyroxine",
    "tefor": "levothyroxine",
    "tiromel": "liothyronine",
    "thyromazol": "methimazole",
    "propycil": "propylthiouracil",
    # Kolesterol / Lipid
    "lipitor": "atorvastatin",
    "ator": "atorvastatin",
    "tarden": "atorvastatin",
    "crestor": "rosuvastatin",
    "rosuva": "rosuvastatin",
    "ultrox": "rosuvastatin",
    "zocor": "simvastatin",
    "lescol": "fluvastatin",
    "alvastin": "pravastatin",
    "lipanthyl": "fenofibrate",
    "lipofen": "fenofibrate",
    "ezetrol": "ezetimibe",
    # Tansiyon & Kardiyoloji
    "delix": "ramipril",
    "race": "ramipril",
    "coversyl": "perindopril",
    "enalap": "enalapril",
    "sinoretik": "lisinopril",
    "norvasc": "amlodipine",
    "amlodis": "amlodipine",
    "monovas": "amlodipine",
    "cozaar": "losartan",
    "e klips": "losartan",
    "atacand": "candesartan",
    "diovan": "valsartan",
    "co diovan": "valsartan",
    "karvea": "irbesartan",
    "micardis": "telmisartan",
    "olmetec": "olmesartan",
    "beloc": "metoprolol",
    "sanerol": "metoprolol",
    "concor": "bisoprolol",
    "vazoxen": "nebivolol",
    "nexivol": "nebivolol",
    "dilatrend": "carvedilol",
    "dideral": "propranolol",
    "diltizem": "diltiazem",
    "isoptin": "verapamil",
    "lasix": "furosemide",
    "desal": "furosemide",
    "aldactone": "spironolactone",
    "fludex": "indapamide",
    "digoxin": "digoxin",
    "cordarone": "amiodarone",
    # Mide & Gastrointestinal
    "nexium": "esomeprazole",
    "lansor": "lansoprazole",
    "aprazol": "lansoprazole",
    "pantpas": "pantoprazole",
    "pulcet": "pantoprazole",
    "panto": "pantoprazole",
    "omeprol": "omeprazole",
    "famodin": "famotidine",
    "gaviscon": "alginic acid",
    "meteospasmyl": "alverine",
    "debridat": "trimebutine",
    # Gut, Romatoloji, Ağrı
    "allopurinol": "allopurinol",
    "urikoliz": "allopurinol",
    "kolsin": "colchicine",
    "colchicum": "colchicine",
    "prednol": "methylprednisolone",
    "deltacortril": "prednisolone",
    "arveles": "dexketoprofen",
    "majezik": "flurbiprofen",
    "apranax": "naproxen",
    "voltaren": "diclofenac",
    "parol": "acetaminophen",
    # Demir, Vitamin, Kemik
    "ferro sanol": "ferrous sulfate",
    "gynoferon": "ferrous sulfate",
    "tardyferon": "ferrous sulfate",
    "ferrum": "iron",
    "maltofer": "iron",
    "fosamax": "alendronic acid",
    "bonviva": "ibandronate",
    # Antibiyotik & Psikiyatri
    "augmentin": "amoxicillin",
    "klamoks": "amoxicillin",
    "cipro": "ciprofloxacin",
    "avelox": "moxifloxacin",
    "tavanic": "levofloxacin",
    "monodoks": "doxycycline",
    "tetradox": "doxycycline",
    "flagyl": "metronidazole",
    "nidazol": "metronidazole",
    "prozac": "fluoxetine",
    "lustral": "sertraline",
    "selectra": "sertraline",
    "cipralex": "escitalopram",
    "citoles": "escitalopram",
    "efexor": "venlafaxine",
    "cymbalta": "duloxetine",
    "paxil": "paroxetine",
    "remeron": "mirtazapine",
}


# Klinik ilaç–mikro besin etkileşim kuralları (Diyetisyenlik ödevlerinde kritik puan alanı)
CLINICAL_DRUG_MICRONUTRIENT_NOTES = {
    "metformin": "Uzun süreli Metformin kullanımı Vitamin B12 emilimini azaltabilir; B12 düzeyi düzenli takip edilmelidir.",
    "ramipril": "ACE inhibitörü kullanımı serum potasyumunu yükseltebilir; aşırı potasyum takviyesinden ve potasyumlu tuzlardan kaçınılmalıdır.",
    "enalapril": "ACE inhibitörü kullanımı serum potasyumunu yükseltebilir; aşırı potasyum alımı izlenmelidir.",
    "lisinopril": "ACE inhibitörü kullanımı serum potasyumunu yükseltebilir; aşırı potasyum alımı izlenmelidir.",
    "spironolactone": "Potasyum tutucu diüretiktir; yüksek potasyumlu besinler ve potasyum tuzları sınırlandırılmalıdır.",
    "furosemide": "Loop diüretiği potasyum, magnezyum ve kalsiyum atılımını artırır; böbrek fonksiyonu normalse potasyumdan zengin besinler desteklenmelidir.",
    "omeprazole": "PPI grubu mide asidini azalttığından uzun dönemde B12, demir, kalsiyum ve magnezyum emilimini düşürebilir.",
    "esomeprazole": "PPI grubu uzun dönemde B12, demir, kalsiyum ve magnezyum emilimini düşürebilir.",
    "lansoprazole": "PPI grubu uzun dönemde B12, demir, kalsiyum ve magnezyum emilimini düşürebilir.",
    "pantoprazole": "PPI grubu uzun dönemde B12, demir, kalsiyum ve magnezyum emilimini düşürebilir.",
    "atorvastatin": "Statin kullanımı CoQ10 düzeyini düşürebilir; greyfurt/greyfurt suyu kesinlikle tüketilmemelidir.",
    "rosuvastatin": "Statin kullanımı CoQ10 düzeyini düşürebilir; alkol sınırlandırılmalıdır.",
    "warfarin": "Günlük K vitamini alımı aniden artırılıp azaltılmamalı, sabit düzeyde tutulmalıdır (INR dengesi için).",
    "losartan": "ARB grubu tansiyon ilacı serum potasyumunu yükseltebilir; potasyumlu tuzlardan ve aşırı potasyum takviyesinden kaçınılmalıdır.",
    "valsartan": "ARB grubu tansiyon ilacı serum potasyumunu yükseltebilir; potasyumlu tuzlardan ve aşırı potasyum takviyesinden kaçınılmalıdır.",
    "candesartan": "ARB grubu tansiyon ilacı serum potasyumunu yükseltebilir; potasyumlu tuzlardan ve aşırı potasyum takviyesinden kaçınılmalıdır.",
    "irbesartan": "ARB grubu tansiyon ilacı serum potasyumunu yükseltebilir; potasyumlu tuzlardan ve aşırı potasyum takviyesinden kaçınılmalıdır.",
    "telmisartan": "ARB grubu tansiyon ilacı serum potasyumunu yükseltebilir; potasyumlu tuzlardan ve aşırı potasyum takviyesinden kaçınılmalıdır.",
    "olmesartan": "ARB grubu tansiyon ilacı serum potasyumunu yükseltebilir; potasyumlu tuzlardan ve aşırı potasyum takviyesinden kaçınılmalıdır.",
}


def check_drug_interactions(medications: list[str], constraints: FilterConstraints) -> list[dict]:
    if not medications:
        return []

    results = []
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        for med in medications:
            raw_norm = normalize_search_text(med)
            if not raw_norm:
                continue

            mapped_name = TR_DRUG_ALIASES.get(raw_norm, raw_norm)

            # 1) Tam eşleşme
            row = cur.execute(
                "SELECT drug_name, tags, tr_warnings_json, interactions_json "
                "FROM drug_food_interactions WHERE drug_name_norm = ?",
                (mapped_name,),
            ).fetchone()

            # 2) Kısmi eşleşme (yanlış eşleşmeyi önlemek için en az 4 karakter ve önce başlangıç eşleşmesi)
            if not row and len(mapped_name) >= 4:
                row = cur.execute(
                    "SELECT drug_name, tags, tr_warnings_json, interactions_json "
                    "FROM drug_food_interactions WHERE drug_name_norm LIKE ? LIMIT 1",
                    (f"{mapped_name}%",),
                ).fetchone()
            if not row and len(mapped_name) >= 4:
                row = cur.execute(
                    "SELECT drug_name, tags, tr_warnings_json, interactions_json "
                    "FROM drug_food_interactions WHERE drug_name_norm LIKE ? LIMIT 1",
                    (f"% {mapped_name}%",),
                ).fetchone()

            if not row:
                results.append(
                    {
                        "girilen_ilac": med,
                        "eslesen_etken_madde": None,
                        "bulundu": False,
                        "etiketler": [],
                        "turkce_uyarilar": ["Veritabanında doğrudan etkileşim kaydı bulunamadı; prospektüs kontrol edilmelidir."],
                        "orijinal_etkilesimler": [],
                    }
                )
                continue

            drug_name, tags_str, tr_warn_json, inter_json = row
            tags = [t.strip() for t in (tags_str or "").split(",") if t.strip()]
            tr_warnings = json.loads(tr_warn_json) if tr_warn_json else []
            interactions = json.loads(inter_json) if inter_json else []

            # Klinik mikro besin notunu ekle
            micro_note = CLINICAL_DRUG_MICRONUTRIENT_NOTES.get(normalize_search_text(drug_name))
            if micro_note and micro_note not in tr_warnings:
                tr_warnings.append(micro_note)

            # İlaç etiketlerini tarif filtre kısıtlarına yansıt
            if "monitor_vitamin_k" in tags:
                constraints.limit_vitamin_k = True
            if "monitor_potassium" in tags:
                constraints.exclude_high_potassium = True
            if "avoid_grapefruit" in tags:
                constraints.forbidden_keywords.append("greyfurt")
            if "avoid_tyramine" in tags:
                constraints.forbidden_keywords.extend(["tursu", "sucuk", "pastirma", "salam", "eski kasar"])

            results.append(
                {
                    "girilen_ilac": med,
                    "eslesen_etken_madde": drug_name,
                    "bulundu": True,
                    "etiketler": tags,
                    "turkce_uyarilar": tr_warnings,
                    "orijinal_etkilesimler": interactions,
                }
            )

    return results
