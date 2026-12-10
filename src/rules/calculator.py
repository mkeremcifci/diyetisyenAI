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
    allergies_norm = " ".join(normalize_search_text(a) for a in patient.alerjiler)
    pref_norm = normalize_search_text(patient.diyet_tercihi)
    bv = patient.kan_degerleri

    is_diabetes = (
        "diyabet" in diseases_norm
        or "insulin" in diseases_norm
        or (bv.hba1c is not None and bv.hba1c >= 6.5)
        or (bv.aclik_glukoz is not None and bv.aclik_glukoz >= 126)
    )
    is_kidney = (
        "bobrek" in diseases_norm
        or (bv.egfr is not None and bv.egfr < 60)
        or (bv.kreatinin is not None and bv.kreatinin > 1.3)
        or (bv.ure is not None and bv.ure > 45)
    )

    cho_pct, pro_pct, fat_pct = 50, 20, 30
    if is_diabetes:
        cho_pct, pro_pct, fat_pct = 45, 20, 35
    if is_kidney:
        # Böbrek yetmezliği / yüksek ürede protein kontrolü (Üre >= 100 ise ~0.65 g/kg, aksi halde ~0.8 g/kg)
        pro_per_kg = 0.65 if (bv.ure is not None and bv.ure >= 100) else 0.8
        target_pro_g = round(pro_per_kg * ideal_kilo)
        pro_pct = max(10, min(16, round((target_pro_g * 4 / hedef_kcal) * 100)))
        # Diyabet eşlik ediyorsa CHO'yu %55'e çıkarmadan %48'de kontrollü tut
        cho_pct = 48 if is_diabetes else 55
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
    # Bitkisel Protein (Kurubaklagil/Tofu): 10 CHO, 6 PRO, 2 YAĞ (82 kcal)
    # EYG: 15 CHO, 2 PRO, 0 YAĞ (68 kcal) | Sebze: 6 CHO, 2 PRO, 0 YAĞ (32 kcal)
    # Meyve: 15 CHO, 0 PRO, 0 YAĞ (60 kcal) | Yağ: 0 CHO, 0 PRO, 5 YAĞ (45 kcal)
    is_vegan = pref_norm == "vegan"
    is_vegetarian = pref_norm == "vejetaryen"
    no_dairy = is_vegan or ("laktoz" in allergies_norm) or ("sut" in allergies_norm)

    sut = 0 if no_dairy else 2
    sebze = 3
    meyve = 2 if cho_pct <= 48 else 3
    bitkisel_pro = 0

    if is_vegan:
        # Vegan beslenmede süt=0, hayvansal et/yumurta/peynir=0; protein kurubaklagil/tofu ile karşılanır
        et = 0
        est_eyg = max(2, round(max(0, cho_g - (sebze * 6 + meyve * 15)) / 18))
        kalan_pro = max(0, pro_g - (sebze * 2 + est_eyg * 2))
        bitkisel_pro = max(2, round(kalan_pro / 6))
        kalan_cho = max(0, cho_g - (sebze * 6 + meyve * 15 + bitkisel_pro * 10))
        eyg = max(2, round(kalan_cho / 15))
        kalan_yag = max(0, fat_g - (bitkisel_pro * 2))
        yag = max(2, round(kalan_yag / 5))
    else:
        kalan_cho = max(0, cho_g - (sut * 9 + sebze * 6 + meyve * 15))
        eyg = max(2, round(kalan_cho / 15))

        kalan_pro = max(0, pro_g - (sut * 6 + sebze * 2 + eyg * 2))
        et = max(1, round(kalan_pro / 6))

        kalan_yag = max(0, fat_g - (sut * 6 + et * 5))
        yag = max(2, round(kalan_yag / 5))

    def _total_kcal(s, e, bp, eg, sb, my, yg):
        return s * 114 + e * 69 + bp * 82 + eg * 68 + sb * 32 + my * 60 + yg * 45

    hesaplanan_kcal = _total_kcal(sut, et, bitkisel_pro, eyg, sebze, meyve, yag)

    # Hedef kalori ile sapma > 60 kcal ise yağ/EYG ile ±1 değişim ince ayar
    for _ in range(3):
        diff = hedef_kcal - hesaplanan_kcal
        if abs(diff) <= 50:
            break
        if diff > 50:
            if diff >= 68:
                eyg += 1
            else:
                yag += 1
        elif diff < -50:
            if yag > 2:
                yag -= 1
            elif eyg > 2:
                eyg -= 1
            else:
                break
        hesaplanan_kcal = _total_kcal(sut, et, bitkisel_pro, eyg, sebze, meyve, yag)

    degisim_notu = None
    if is_vegan:
        degisim_notu = "Vegan tercih nedeniyle Süt/Yoğurt ve Et/Yumurta/Peynir 0 tutulmuş; protein ihtiyacı Kurubaklagil/Tofu (Bitkisel Protein) grubundan planlanmıştır."
    elif no_dairy:
        degisim_notu = "Laktoz/süt kısıtı nedeniyle Süt/Yoğurt değişimi 0 tutulmuş; protein ve enerji diğer gruplara dengelenmiştir."
    elif is_vegetarian:
        degisim_notu = "Vejetaryen tercih nedeniyle Et/Yumurta/Peynir grubu yumurta, peynir ve kurubaklagil kaynaklarından karşılanmalıdır."

    degisim_listesi = {
        "sut_yogurt": sut,
        "et_yumurta_peynir": et,
        "bitkisel_protein": bitkisel_pro,
        "ekmek_tahil_eyg": eyg,
        "sebze": sebze,
        "meyve": meyve,
        "yag": yag,
        "degisim_toplam_kcal": hesaplanan_kcal,
        "degisim_notu": degisim_notu,
    }

    return enerji_ozet, degisim_listesi
