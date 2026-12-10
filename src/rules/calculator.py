from src.rules.models import PatientProfile
from src.preprocessing.text_utils import normalize_search_text

PAL_MULTIPLIERS = {
    "sedanter": 1.2,
    "hafif": 1.375,
    "orta": 1.55,
    "aktif": 1.725,
    "cok aktif": 1.9,
}


def classify_bmi(bmi: float) -> str:
    if bmi < 18.5:
        return "Zayıf"
    if bmi < 25.0:
        return "Normal"
    if bmi < 30.0:
        return "Fazla Kilolu"
    if bmi < 35.0:
        return "1. Derece Obez"
    if bmi < 40.0:
        return "2. Derece Obez"
    return "Morbid Obez (3. Derece)"


def calculate_energy_and_macros(patient: PatientProfile) -> tuple[dict, dict]:
    boy_m = patient.boy_cm / 100.0
    bmi = round(patient.kilo_kg / (boy_m ** 2), 2)
    bmi_sinif = classify_bmi(bmi)

    # İdeal ağırlık (BKİ 22 referansı) ve Obezite için Düzeltilmiş Ağırlık
    ideal_kilo = round(22.0 * (boy_m ** 2), 1)
    duzeltilmis_kilo = None
    hesap_kilosu = patient.kilo_kg
    if bmi >= 30.0:
        duzeltilmis_kilo = round(ideal_kilo + 0.25 * (patient.kilo_kg - ideal_kilo), 1)
        hesap_kilosu = duzeltilmis_kilo

    # Mifflin-St Jeor BMH
    cinsiyet_norm = normalize_search_text(patient.cinsiyet)
    if cinsiyet_norm in ("erkek", "e", "male", "m"):
        bmh = 10 * hesap_kilosu + 6.25 * patient.boy_cm - 5 * patient.yas + 5
        min_kcal = 1500
    else:
        bmh = 10 * hesap_kilosu + 6.25 * patient.boy_cm - 5 * patient.yas - 161
        min_kcal = 1200

    pal = PAL_MULTIPLIERS.get(normalize_search_text(patient.aktivite_duzeyi), 1.2)
    tdee = round(bmh * pal)

    hedef_norm = normalize_search_text(patient.hedef)
    if hedef_norm in ("kilo verme", "zayiflama", "kilo kaybi"):
        hedef_kcal = max(min_kcal, tdee - 500)
    elif hedef_norm in ("kilo alma", "kilo artisi"):
        hedef_kcal = tdee + 400
    else:
        hedef_kcal = tdee

    # Klinik duruma göre makro yüzdeleri
    diseases_norm = " ".join(normalize_search_text(d) for d in patient.hastaliklar)
    bv = patient.kan_degerleri

    cho_pct, pro_pct, fat_pct = 50, 20, 30
    if "diyabet" in diseases_norm or (bv.hba1c and bv.hba1c >= 6.5) or (bv.aclik_glukoz and bv.aclik_glukoz >= 126):
        cho_pct, pro_pct, fat_pct = 45, 20, 35
    if (
        "bobrek" in diseases_norm
        or (bv.egfr is not None and bv.egfr < 60)
        or (bv.kreatinin is not None and bv.kreatinin > 1.3)
        or (bv.ure is not None and bv.ure > 45)
    ):
        # Böbrek yetmezliği / yüksek ürede protein kontrolü (Üre >= 100 ise ~0.65 g/kg, aksi halde ~0.8 g/kg)
        pro_per_kg = 0.65 if (bv.ure is not None and bv.ure >= 100) else 0.8
        target_pro_g = round(pro_per_kg * ideal_kilo)
        pro_pct = max(10, min(16, round((target_pro_g * 4 / hedef_kcal) * 100)))
        cho_pct = 55
        fat_pct = 100 - cho_pct - pro_pct

    cho_g = round((hedef_kcal * (cho_pct / 100.0)) / 4)
    pro_g = round((hedef_kcal * (pro_pct / 100.0)) / 4)
    fat_g = round((hedef_kcal * (fat_pct / 100.0)) / 9)

    gunluk_su = round(patient.kilo_kg * 35)
    if bv.sodyum is not None and bv.sodyum < 135:
        # Hiponatremide aşırı sıvı yüklenmesini önlemek için kontrollü sıvı hedefi
        gunluk_su = min(gunluk_su, 1500)

    enerji_ozet = {
        "bki": bmi,
        "bki_sinifi": bmi_sinif,
        "ideal_kilo_kg": ideal_kilo,
        "duzeltilmis_kilo_kg": duzeltilmis_kilo,
        "bmh_kcal": round(bmh),
        "tdee_kcal": tdee,
        "hedef_kalori_kcal": hedef_kcal,
        "makrolar": {
            "karbonhidrat_g": cho_g,
            "karbonhidrat_yuzde": cho_pct,
            "protein_g": pro_g,
            "protein_yuzde": pro_pct,
            "yag_g": fat_g,
            "yag_yuzde": fat_pct,
        },
        "gunluk_su_ml": gunluk_su,
    }

    # Türkiye Beslenme ve Diyetetik Değişim Listesi Hesabı
    # Referans (1 değişim):
    # Süt: 9 CHO, 6 PRO, 6 YAĞ (114 kcal) | Et/Yumurta/Peynir: 0 CHO, 6 PRO, 5 YAĞ (69 kcal)
    # EYG: 15 CHO, 2 PRO, 0 YAĞ (68 kcal) | Sebze: 6 CHO, 2 PRO, 0 YAĞ (32 kcal)
    # Meyve: 15 CHO, 0 PRO, 0 YAĞ (60 kcal) | Yağ: 0 CHO, 0 PRO, 5 YAĞ (45 kcal)
    sut = 2
    sebze = 3
    meyve = 2 if cho_pct <= 45 else 3

    kalan_cho = max(0, cho_g - (sut * 9 + sebze * 6 + meyve * 15))
    eyg = max(3, round(kalan_cho / 15))

    kalan_pro = max(0, pro_g - (sut * 6 + sebze * 2 + eyg * 2))
    et = max(2, round(kalan_pro / 6))

    kalan_yag = max(0, fat_g - (sut * 6 + et * 5))
    yag = max(2, round(kalan_yag / 5))

    hesaplanan_kcal = sut * 114 + et * 69 + eyg * 68 + sebze * 32 + meyve * 60 + yag * 45

    degisim_listesi = {
        "sut_yogurt": sut,
        "et_yumurta_peynir": et,
        "ekmek_tahil_eyg": eyg,
        "sebze": sebze,
        "meyve": meyve,
        "yag": yag,
        "degisim_toplam_kcal": hesaplanan_kcal,
    }

    return enerji_ozet, degisim_listesi
