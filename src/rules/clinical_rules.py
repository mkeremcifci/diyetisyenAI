from src.rules.models import PatientProfile, FilterConstraints
from src.preprocessing.text_utils import normalize_search_text


def _format_measured_values(
    items: list[tuple[str, object, str]],
    fallback: str = "Tanı beyanına göre (biyokimyasal ölçüm girilmedi)",
) -> tuple[str, bool]:
    """Yalnızca gerçekten girilmiş (None olmayan) ölçümleri metne çevirir."""
    parts = []
    for label, val, unit in items:
        if val is not None:
            suffix = f" {unit}" if unit and not unit.startswith("%") else (unit or "")
            parts.append(f"{label}: {val}{suffix}")
    if not parts:
        return fallback, False
    return ", ".join(parts), True


def _format_bp(sis: object, diy: object) -> tuple[str, bool]:
    if sis is not None and diy is not None:
        return f"Tansiyon: {sis}/{diy} mmHg", True
    if sis is not None:
        return f"Sistolik Tansiyon: {sis} mmHg", True
    if diy is not None:
        return f"Diyastolik Tansiyon: {diy} mmHg", True
    return "Hipertansiyon tanı beyanına göre (kan basıncı ölçümü girilmedi)", False


def evaluate_clinical_rules(patient: PatientProfile, constraints: FilterConstraints) -> list[dict]:
    findings: list[dict] = []
    bv = patient.kan_degerleri
    diseases = normalize_search_text(" ".join(patient.hastaliklar))
    allergies = normalize_search_text(" ".join(patient.alerjiler))
    cinsiyet = normalize_search_text(patient.cinsiyet)

    # 1. Glisemik kontrol (Diyabet / İnsülin direnci)
    if (
        (bv.aclik_glukoz is not None and bv.aclik_glukoz >= 100)
        or (bv.hba1c is not None and bv.hba1c >= 5.7)
        or "diyabet" in diseases
        or "insulin" in diseases
    ):
        severe = (bv.aclik_glukoz is not None and bv.aclik_glukoz >= 126) or (bv.hba1c is not None and bv.hba1c >= 6.5) or ("diyabet" in diseases)
        constraints.exclude_added_sugar = True
        constraints.exclude_high_gi = True
        constraints.min_health_score = max(constraints.min_health_score, 65.0)
        constraints.min_fiber_g = max(constraints.min_fiber_g, 30)
        bulgu_str, olcum_var = _format_measured_values(
            [("Açlık Glukoz", bv.aclik_glukoz, "mg/dL"), ("HbA1c", bv.hba1c, "%")],
            fallback="Diyabet / İnsülin direnci tanı beyanına göre (glisemik ölçüm girilmedi)",
        )
        findings.append(
            {
                "kategori": "Glisemik Kontrol",
                "siddet": "yuksek" if severe else "orta",
                "bulgu": bulgu_str,
                "olcum_var": olcum_var,
                "beslenme_kurali": "Eklenmiş şeker ve basit karbonhidratlar çıkarılmalı; düşük glisemik indeksli tam tahıllar, yüksek posa (>=30 g/gün) ve düzenli ara öğünler planlanmalıdır.",
            }
        )

    # 2. Lipid profili (Kolesterol / LDL / HDL / Trigliserid)
    hdl_limit = 40.0 if cinsiyet in ("erkek", "e", "male", "m") else 50.0
    low_hdl = bv.hdl is not None and bv.hdl < hdl_limit
    if (
        (bv.ldl is not None and bv.ldl >= 130)
        or (bv.total_kolesterol is not None and bv.total_kolesterol >= 200)
        or (bv.trigliserid is not None and bv.trigliserid >= 150)
        or low_hdl
        or "kolesterol" in diseases
        or "hiperlipidemi" in diseases
    ):
        if bv.trigliserid is not None and bv.trigliserid >= 150:
            constraints.exclude_added_sugar = True
            constraints.exclude_high_gi = True
        constraints.max_portion_sat_fat_g = 7.0
        constraints.min_fiber_g = max(constraints.min_fiber_g, 30)
        bulgu_str, olcum_var = _format_measured_values(
            [
                ("Total Kolesterol", bv.total_kolesterol, "mg/dL"),
                ("LDL", bv.ldl, "mg/dL"),
                ("HDL", bv.hdl, "mg/dL"),
                ("Trigliserid", bv.trigliserid, "mg/dL"),
            ],
            fallback="Hiperlipidemi / Yüksek kolesterol tanı beyanına göre (lipid ölçümü girilmedi)",
        )
        findings.append(
            {
                "kategori": "Lipid Profili",
                "siddet": "yuksek" if (bv.ldl is not None and bv.ldl >= 160) or (bv.trigliserid is not None and bv.trigliserid >= 200) else "orta",
                "bulgu": bulgu_str,
                "olcum_var": olcum_var,
                "beslenme_kurali": "Doymuş yağ <%7, trans yağ %0 olmalı; zeytinyağı, ceviz ve haftada en az 2 kez balık (omega-3) ile çözünür posa (yulaf, kurubaklagil) artırılmalıdır.",
            }
        )

    # 3. Kan basıncı / Hipertansiyon (DASH)
    if (
        (bv.tansiyon_sistolik is not None and bv.tansiyon_sistolik >= 130)
        or (bv.tansiyon_diyastolik is not None and bv.tansiyon_diyastolik >= 85)
        or "hipertansiyon" in diseases
        or "tansiyon" in diseases
    ):
        constraints.max_sodium_mg = 2000
        constraints.max_portion_sodium_mg = 650.0
        constraints.forbidden_keywords.extend(["tursu", "salamura", "sucuk", "pastirma", "salam", "sosis"])
        bulgu_str, olcum_var = _format_bp(bv.tansiyon_sistolik, bv.tansiyon_diyastolik)
        findings.append(
            {
                "kategori": "Kan Basıncı (DASH)",
                "siddet": "yuksek" if (bv.tansiyon_sistolik is not None and bv.tansiyon_sistolik >= 140) else "orta",
                "bulgu": bulgu_str,
                "olcum_var": olcum_var,
                "beslenme_kurali": "DASH diyeti uygulanmalı; sodyum <=2000 mg/gün (yaklaşık <5 g tuz), turşu/salamura/işlenmiş etler çıkarılmalıdır.",
            }
        )

    # 4. Böbrek fonksiyonu, Üre & Elektrolitler (Potasyum, Sodyum)
    if (
        (bv.potasyum is not None and bv.potasyum >= 5.1)
        or (bv.egfr is not None and bv.egfr < 60)
        or (bv.kreatinin is not None and bv.kreatinin > 1.3)
        or (bv.ure is not None and bv.ure > 43)
        or "bobrek" in diseases
    ):
        if (bv.potasyum is not None and bv.potasyum >= 5.1) or (bv.egfr is not None and bv.egfr < 45):
            constraints.exclude_high_potassium = True
        constraints.max_sodium_mg = min(constraints.max_sodium_mg or 2000, 2000)
        bulgu_str, olcum_var = _format_measured_values(
            [
                ("Üre", bv.ure, "mg/dL"),
                ("Kreatinin", bv.kreatinin, "mg/dL"),
                ("eGFR", bv.egfr, "mL/dk"),
                ("Potasyum", bv.potasyum, "mEq/L"),
            ],
            fallback="Kronik böbrek hastalığı tanı beyanına göre (böbrek fonksiyon testi girilmedi)",
        )
        findings.append(
            {
                "kategori": "Böbrek / Üre / Elektrolit",
                "siddet": "yuksek",
                "bulgu": bulgu_str,
                "olcum_var": olcum_var,
                "beslenme_kurali": "Protein alımı yüksek biyolojik değerli kaynaklarla (0.6–0.8 g/kg/gün) sınırlandırılmalı, yeterli enerji ile doku yıkımı önlenmeli; potasyum ve fosfor düzeyi izlenmelidir.",
            }
        )

    # 4b. Sodyum (Hiponatremi / Hipernatremi)
    if bv.sodyum is not None and bv.sodyum < 135:
        had_sodium_restriction = constraints.max_sodium_mg is not None
        # Hiponatremide agresif sodyum kısıtlaması risklidir; kısıt gevşetilir ve hekim takibi vurgulanır
        constraints.max_sodium_mg = None
        constraints.max_portion_sodium_mg = None
        ek_not = (
            " Eşlik eden hipertansiyon/böbrek kaynaklı sıkı tuz kısıtlaması hiponatremi nedeniyle geçici olarak gevşetilmiştir."
            if had_sodium_restriction
            else ""
        )
        findings.append(
            {
                "kategori": "Elektrolit (Hiponatremi)",
                "siddet": "yuksek",
                "bulgu": f"Serum Sodyum (Na+): {bv.sodyum} mEq/L (<135)",
                "olcum_var": True,
                "beslenme_kurali": (
                    "Hiponatremi nedeniyle aşırı sıvı alımından kaçınılmalı (sıvı hedefi hekim onayıyla ~1500 ml düzeyinde kontrollü tutulmalı) "
                    f"ve aşırı/gereksiz tuz kısıtlaması gözden geçirilmelidir.{ek_not}"
                ),
            }
        )
    elif bv.sodyum is not None and bv.sodyum > 145:
        constraints.max_sodium_mg = min(constraints.max_sodium_mg or 1800, 1800)
        findings.append(
            {
                "kategori": "Elektrolit (Hipernatremi)",
                "siddet": "yuksek",
                "bulgu": f"Serum Sodyum (Na+): {bv.sodyum} mEq/L (>145)",
                "olcum_var": True,
                "beslenme_kurali": "Diyet sodyumu sıkı kısıtlanmalı (<=1800 mg/gün) ve hekim gözetiminde hidrasyon desteklenmelidir.",
            }
        )

    # 4c. Koagülasyon (PT INR >= 2.0 -> K vitamini sabit/kontrollü)
    if bv.pt_inr is not None and bv.pt_inr >= 2.0:
        constraints.limit_vitamin_k = True
        constraints.forbidden_keywords.append("greyfurt")
        findings.append(
            {
                "kategori": "Koagülasyon (Yüksek PT INR)",
                "siddet": "yuksek",
                "bulgu": f"PT INR: {bv.pt_inr} (Referans: 0.8–1.3)",
                "olcum_var": True,
                "beslenme_kurali": "Yüksek INR nedeniyle K vitamini zengin koyu yeşil yapraklı sebzeler (ıspanak, pazı, brokoli, maydanoz) ani dalgalanma yaratmayacak şekilde sınırlandırılmalı/sabit tutulmalı; greyfurt ve kan sulandırıcı bitkisel takviyelerden kaçınılmalıdır.",
            }
        )

    # 5. Ürik asit / Gut
    uric_limit = 7.0 if cinsiyet in ("erkek", "e", "male", "m") else 6.0
    if (bv.urik_asit is not None and bv.urik_asit >= uric_limit) or "gut" in diseases:
        constraints.exclude_high_purine = True
        bulgu_str, olcum_var = _format_measured_values(
            [("Ürik Asit", bv.urik_asit, "mg/dL")],
            fallback="Gut / Yüksek ürik asit tanı beyanına göre (ürik asit ölçümü girilmedi)",
        )
        findings.append(
            {
                "kategori": "Ürik Asit / Gut",
                "siddet": "yuksek",
                "bulgu": bulgu_str,
                "olcum_var": olcum_var,
                "beslenme_kurali": "Yüksek pürinli besinler (sakatat, hamsi/sardalya, aşırı kırmızı et, alkol) çıkarılmalı; günlük 2.5–3 L su tüketilmelidir.",
            }
        )

    # 6. Demir / Ferritin / Anemi
    hb_limit = 13.0 if cinsiyet in ("erkek", "e", "male", "m") else 12.0
    if (bv.ferritin is not None and bv.ferritin < 20) or (bv.hemoglobin is not None and bv.hemoglobin < hb_limit) or "anemi" in diseases:
        bulgu_str, olcum_var = _format_measured_values(
            [("Ferritin", bv.ferritin, "ng/mL"), ("Hemoglobin", bv.hemoglobin, "g/dL")],
            fallback="Demir eksikliği anemisi tanı beyanına göre (hematolojik ölçüm girilmedi)",
        )
        findings.append(
            {
                "kategori": "Demir / Anemi",
                "siddet": "orta",
                "bulgu": bulgu_str,
                "olcum_var": olcum_var,
                "beslenme_kurali": "Demir zengini besinler C vitamini (limon, biber, portakal) ile birlikte tüketilmeli; çay/kahve yemeklerden en az 1-2 saat sonra içilmelidir.",
            }
        )

    # 7. Vitamin B12, D Vitamini & Tiroid / Karaciğer / Reflü / PKOS
    if bv.b12 is not None and bv.b12 < 250:
        findings.append(
            {
                "kategori": "B12 Eksikliği",
                "siddet": "orta",
                "bulgu": f"Vitamin B12: {bv.b12} pg/mL",
                "olcum_var": True,
                "beslenme_kurali": "Yumurta, süt ürünleri, balık ve yağsız et gibi B12 kaynakları artırılmalı; hekim takibinde destek değerlendirilmelidir.",
            }
        )
    if bv.d_vitamini is not None and bv.d_vitamini < 20:
        findings.append(
            {
                "kategori": "D Vitamini Eksikliği",
                "siddet": "orta",
                "bulgu": f"25(OH) D Vitamini: {bv.d_vitamini} ng/mL",
                "olcum_var": True,
                "beslenme_kurali": "Yağlı balık ve yumurta sarısı destekleyici olarak eklenmeli; güneşlenme ve hekim önerili D vitamini takviyesi planlanmalıdır.",
            }
        )
    if (bv.tsh is not None and bv.tsh > 4.2) or "hipotiroidi" in diseases or "tiroid" in diseases:
        bulgu_str, olcum_var = _format_measured_values(
            [("TSH", bv.tsh, "mIU/L")],
            fallback="Hipotiroidi tanı beyanına göre (TSH ölçümü girilmedi)",
        )
        findings.append(
            {
                "kategori": "Tiroid / Hipotiroidi",
                "siddet": "orta",
                "bulgu": bulgu_str,
                "olcum_var": olcum_var,
                "beslenme_kurali": "Selenyum (ceviz, yumurta, balık) ve çinko yeterli alınmalı; çiğ guatrojen sebzeler (çiğ lahana, brokoli, karnabahar) aşırı tüketilmemeli, pişirilerek tüketilmelidir.",
            }
        )
    if "karaciger" in diseases or "nafld" in diseases or "yaglanma" in diseases:
        constraints.exclude_added_sugar = True
        constraints.exclude_high_gi = True
        constraints.max_portion_sat_fat_g = 6.5
        findings.append(
            {
                "kategori": "Karaciğer Yağlanması (NAFLD)",
                "siddet": "yuksek",
                "bulgu": "Hepatosteatoz / Karaciğer Yağlanması (tanı beyanı)",
                "olcum_var": False,
                "beslenme_kurali": "Akdeniz diyeti uygulanmalı; fruktoz/basit şeker, alkol ve doymuş yağ tamamen kısıtlanmalı, %7–10 ağırlık kaybı hedeflenmelidir.",
            }
        )
    if "reflu" in diseases or "gerd" in diseases or "gastrit" in diseases:
        constraints.forbidden_keywords.extend(["acili", "pul biber", "sarımsak", "cikolata", "nane"])
        findings.append(
            {
                "kategori": "Gastrointestinal (Reflü / Gastrit)",
                "siddet": "orta",
                "bulgu": "Reflü / Gastrit (tanı beyanı)",
                "olcum_var": False,
                "beslenme_kurali": "Az ve sık beslenilmeli; çok yağlı, baharatlı, asitli gıdalar, çikolata ve kafein sınırlandırılmalı; yatmadan en az 3 saat önce yemek kesilmelidir.",
            }
        )
    if "pkos" in diseases or "pcos" in diseases:
        constraints.exclude_added_sugar = True
        constraints.exclude_high_gi = True
        findings.append(
            {
                "kategori": "PKOS (Polikistik Over Sendromu)",
                "siddet": "orta",
                "bulgu": "PKOS (tanı beyanı)",
                "olcum_var": False,
                "beslenme_kurali": "Anti-inflamatuvar ve düşük glisemik indeksli beslenme uygulanmalı; posa, omega-3 ve yeterli protein ile insülin duyarlılığı desteklenmelidir.",
            }
        )
    if any(k in diseases for k in ("kalp", "damar", "koroner", "kardiyovaskuler")):
        constraints.max_portion_sat_fat_g = min(constraints.max_portion_sat_fat_g or 6.5, 6.5)
        if not (bv.sodyum is not None and bv.sodyum < 135):
            constraints.max_sodium_mg = min(constraints.max_sodium_mg or 2000, 2000)
        constraints.min_fiber_g = max(constraints.min_fiber_g, 30)
        findings.append(
            {
                "kategori": "Kalp-Damar Hastalığı",
                "siddet": "yuksek",
                "bulgu": "Kalp-Damar Hastalığı (tanı beyanı)",
                "olcum_var": False,
                "beslenme_kurali": "Akdeniz / DASH temelli beslenme uygulanmalı; doymuş yağ <%7, trans yağ %0, sodyum <=2000 mg/gün tutulmalı; tam tahıl, kurubaklagil, zeytinyağı ve omega-3 kaynakları önceliklendirilmelidir.",
            }
        )
    if "obez" in diseases:
        constraints.exclude_added_sugar = True
        constraints.min_health_score = max(constraints.min_health_score, 65.0)
        constraints.min_fiber_g = max(constraints.min_fiber_g, 30)
        findings.append(
            {
                "kategori": "Obezite / Ağırlık Yönetimi",
                "siddet": "orta",
                "bulgu": "Obezite (tanı beyanı)",
                "olcum_var": False,
                "beslenme_kurali": "Enerji yoğunluğu düşük, posa ve protein içeriği dengeli besinler tercih edilmeli; eklenmiş şeker ve rafine karbonhidratlar çıkarılmalı, sürdürülebilir ağırlık kaybı (0.5–1 kg/hafta) hedeflenmelidir.",
            }
        )

    # 8. Alerjiler & Diyet Tercihleri
    if "gluten" in allergies or "colyak" in diseases or "colyak" in allergies:
        constraints.exclude_gluten = True
    if "laktoz" in allergies or "sut" in allergies:
        constraints.exclude_dairy = True
    if "kuruyemis" in allergies or "fistik" in allergies or "ceviz" in allergies or "findik" in allergies:
        constraints.exclude_nuts = True
    if "yumurta" in allergies:
        constraints.exclude_egg = True
    if "balik" in allergies or "deniz" in allergies:
        constraints.exclude_seafood = True

    pref = normalize_search_text(patient.diyet_tercihi)
    if pref == "vejetaryen":
        constraints.vegetarian_only = True
    elif pref == "vegan":
        constraints.vegan_only = True

    return findings


def generate_pes_diagnoses(patient: PatientProfile, energy_summary: dict, findings: list[dict]) -> list[str]:
    """Diyetisyenlik vaka ödevleri için ADIME / PES (Problem-Etiyoloji-Semptom) beslenme tanıları üretir."""
    pes_list: list[str] = []
    bmi = energy_summary["bki"]
    bmi_cls = energy_summary["bki_sinifi"]
    aktivite_norm = normalize_search_text(patient.aktivite_duzeyi)
    is_active = aktivite_norm in ("aktif", "cok aktif")

    etiyoloji_enerji = (
        "enerji gereksiniminin üzerinde alıma bağlı olarak"
        if is_active
        else "enerji gereksiniminin üzerinde alım ve yetersiz fiziksel aktiviteye bağlı olarak"
    )

    if bmi >= 30.0:
        pes_list.append(
            f"**Aşırı enerji alımı / Obezite (P)**, {etiyoloji_enerji} **(E)**, BKİ'nin {bmi} kg/m² ({bmi_cls}) olmasıyla kanıtlanmıştır **(S)**."
        )
    elif bmi >= 25.0:
        pes_list.append(
            f"**Aşırı enerji alımı / Fazla kiloluluk (P)**, {etiyoloji_enerji} **(E)**, BKİ'nin {bmi} kg/m² ({bmi_cls}) olmasıyla kanıtlanmıştır **(S)**."
        )
    elif bmi < 18.5:
        pes_list.append(
            f"**Yetersiz enerji alımı (P)**, günlük gereksinimin karşılanamamasına bağlı olarak **(E)**, BKİ'nin {bmi} kg/m² (Zayıf) olmasıyla kanıtlanmıştır **(S)**."
        )

    by_cat = {f["kategori"]: f for f in findings}

    def _evidence(cat: str, measured_label: str) -> str:
        item = by_cat[cat]
        if item.get("olcum_var", True):
            return f"{measured_label} ({item['bulgu']})"
        return f"tıbbi tanı öyküsü ({item['bulgu']})"

    if "Glisemik Kontrol" in by_cat:
        pes_list.append(
            f"**Karbonhidrat metabolizmasında bozulma / Tutarsız karbonhidrat alımı (P)**, insülin direnci / diyabete bağlı olarak **(E)**, {_evidence('Glisemik Kontrol', 'biyokimyasal bulgular')} ile kanıtlanmıştır **(S)**."
        )
    if "Lipid Profili" in by_cat:
        pes_list.append(
            f"**Aşırı doymuş yağ alımı / Besin ögesi dengesizliği (P)**, dislipidemiye uygun olmayan beslenme örüntüsüne bağlı olarak **(E)**, {_evidence('Lipid Profili', 'lipid profili')} ile kanıtlanmıştır **(S)**."
        )
    if "Kan Basıncı (DASH)" in by_cat:
        pes_list.append(
            f"**Aşırı sodyum alımı (P)**, tuzlu ve işlenmiş besin tüketimine bağlı olarak **(E)**, {_evidence('Kan Basıncı (DASH)', 'kan basıncı ölçümü')} ile kanıtlanmıştır **(S)**."
        )
    if "Demir / Anemi" in by_cat:
        pes_list.append(
            f"**Yetersiz demir alımı / biyoyararlanımı (P)**, demir emilimini azaltan beslenme alışkanlıklarına bağlı olarak **(E)**, {_evidence('Demir / Anemi', 'hematolojik bulgular')} ile kanıtlanmıştır **(S)**."
        )
    if "Böbrek / Üre / Elektrolit" in by_cat:
        pes_list.append(
            f"**Protein ve elektrolit metabolizması değişikliği (P)**, renal fonksiyon azalması ve üremiye bağlı olarak **(E)**, {_evidence('Böbrek / Üre / Elektrolit', 'laboratuvar bulguları')} ile kanıtlanmıştır **(S)**."
        )
    if "Elektrolit (Hiponatremi)" in by_cat:
        pes_list.append(
            f"**Sıvı–elektrolit dengesizliği (P)**, aşırı sıvı alımı veya altta yatan klinik tabloya bağlı olarak **(E)**, {_evidence('Elektrolit (Hiponatremi)', 'düşük serum sodyumu')} ile kanıtlanmıştır **(S)**."
        )
    if "Koagülasyon (Yüksek PT INR)" in by_cat:
        pes_list.append(
            f"**İlaç–besin etkileşimi riski (P)**, antikoagülan etki ve K vitamini alımındaki dalgalanma riskine bağlı olarak **(E)**, {_evidence('Koagülasyon (Yüksek PT INR)', 'yüksek INR değeri')} ile kanıtlanmıştır **(S)**."
        )

    return pes_list
