import streamlit as st
import pandas as pd

from src.rules.models import PatientProfile, BloodValues
from src.ai.predictor import DietAI, generate_homework_report_md

st.set_page_config(page_title="Diyetisyen Yapay Zeka Asistanı", page_icon="🥗", layout="wide")


@st.cache_resource
def load_ai() -> DietAI:
    return DietAI()


def parse_csv_list(text: str) -> list[str]:
    return [x.strip() for x in text.split(",") if x.strip()]


def parse_opt_float(val: str):
    val = val.strip().replace(",", ".")
    if not val:
        return None
    try:
        return float(val)
    except ValueError:
        return None


st.title("🥗 Diyetisyen Yapay Zeka Asistanı")
st.caption("Kendi eğittiğimiz ML modelleri + DrugBank 6.0 ilaç-besin etkileşimi + 3.319 Türkçe tarif tabanlı klinik diyet planlayıcı")

ai = load_ai()

with st.sidebar:
    st.header("1. Hasta Bilgileri")
    ad_soyad = st.text_input("Hasta Adı / Vaka Adı", value="Örnek Vaka 1")
    col1, col2 = st.columns(2)
    yas = col1.number_input("Yaş", min_value=10, max_value=100, value=45)
    cinsiyet = col2.selectbox("Cinsiyet", ["kadin", "erkek"], format_func=lambda x: "Kadın" if x == "kadin" else "Erkek")
    boy_cm = col1.number_input("Boy (cm)", min_value=120.0, max_value=220.0, value=165.0)
    kilo_kg = col2.number_input("Kilo (kg)", min_value=30.0, max_value=220.0, value=78.0)

    aktivite = st.selectbox(
        "Aktivite Düzeyi",
        ["sedanter", "hafif", "orta", "aktif", "cok_aktif"],
        index=1,
        format_func=lambda x: {
            "sedanter": "Sedanter (Hareketsiz)",
            "hafif": "Hafif Aktif",
            "orta": "Orta Aktif",
            "aktif": "Aktif",
            "cok_aktif": "Çok Aktif",
        }[x],
    )
    hedef = st.selectbox(
        "Hedef",
        ["kilo_verme", "koruma", "kilo_alma"],
        format_func=lambda x: {"kilo_verme": "Kilo Verme", "koruma": "Kilo Koruma", "kilo_alma": "Kilo Alma"}[x],
    )
    diyet_tercihi = st.selectbox("Diyet Tercihi", ["normal", "vejetaryen", "vegan"])
    gunluk_insulin_dozu = parse_opt_float(st.text_input("Günlük İnsülin Dozu (Ünite — opsiyonel)", value=""))

    st.header("2. Hastalıklar, İlaçlar & Tercihler")
    hastaliklar = st.text_input("Hastalıklar (virgülle ayır)", value="Tip 2 Diyabet, Hipertansiyon")
    ilaclar = st.text_input("Kullandığı İlaçlar (virgülle ayır)", value="Glucophage, Coumadin, Euthyrox")
    alerjiler = st.text_input("Alerji / İntolerans (virgülle ayır)", placeholder="gluten, laktoz, kuruyemiş, yumurta, balık")
    sevdigi = st.text_input("Sevdiği Yemekler / Malzemeler", value="tavuk, mercimek, kabak, yoğurt")
    sevmedigi = st.text_input("Sevmediği Yemekler / Malzemeler", value="patlıcan, pırasa, balık")

    st.header("3. Kan Değerleri (Boş bırakılabilir)")
    c1, c2 = st.columns(2)
    aclik_glukoz = parse_opt_float(c1.text_input("Açlık Glukoz (mg/dL)", value="142"))
    hba1c = parse_opt_float(c2.text_input("HbA1c (%)", value="7.1"))
    ldl = parse_opt_float(c1.text_input("LDL (mg/dL)", value="150"))
    hdl = parse_opt_float(c2.text_input("HDL (mg/dL)", value=""))
    trigliserid = parse_opt_float(c1.text_input("Trigliserid (mg/dL)", value="185"))
    total_kol = parse_opt_float(c2.text_input("Total Kolesterol", value=""))
    tansiyon_sis = parse_opt_float(c1.text_input("Tansiyon Sistolik", value="145"))
    tansiyon_diy = parse_opt_float(c2.text_input("Tansiyon Diyastolik", value="90"))
    potasyum = parse_opt_float(c1.text_input("Potasyum (mEq/L)", value=""))
    sodyum = parse_opt_float(c2.text_input("Sodyum (mEq/L)", value=""))
    ure = parse_opt_float(c1.text_input("Üre (mg/dL)", value=""))
    kreatinin = parse_opt_float(c2.text_input("Kreatinin (mg/dL)", value=""))
    egfr = parse_opt_float(c1.text_input("eGFR (mL/dk)", value=""))
    pt_inr = parse_opt_float(c2.text_input("PT INR", value=""))
    ferritin = parse_opt_float(c1.text_input("Ferritin (ng/mL)", value="15"))
    hemoglobin = parse_opt_float(c2.text_input("Hemoglobin (g/dL)", value=""))
    b12 = parse_opt_float(c1.text_input("Vitamin B12 (pg/mL)", value=""))
    d_vit = parse_opt_float(c2.text_input("D Vitamini (ng/mL)", value="17"))
    urik_asit = parse_opt_float(c1.text_input("Ürik Asit (mg/dL)", value=""))
    tsh = parse_opt_float(c2.text_input("TSH (mIU/L)", value=""))

    run_btn = st.button("✨ Diyet Planı Oluştur", type="primary", use_container_width=True)

if run_btn:
    patient = PatientProfile(
        ad_soyad=ad_soyad,
        yas=int(yas),
        cinsiyet=cinsiyet,
        boy_cm=float(boy_cm),
        kilo_kg=float(kilo_kg),
        aktivite_duzeyi=aktivite,
        hedef=hedef,
        hastaliklar=parse_csv_list(hastaliklar),
        ilaclar=parse_csv_list(ilaclar),
        kan_degerleri=BloodValues(
            aclik_glukoz=aclik_glukoz,
            hba1c=hba1c,
            total_kolesterol=total_kol,
            ldl=ldl,
            hdl=hdl,
            trigliserid=trigliserid,
            tansiyon_sistolik=tansiyon_sis,
            tansiyon_diyastolik=tansiyon_diy,
            potasyum=potasyum,
            sodyum=sodyum,
            ure=ure,
            kreatinin=kreatinin,
            egfr=egfr,
            pt_inr=pt_inr,
            ferritin=ferritin,
            hemoglobin=hemoglobin,
            b12=b12,
            d_vitamini=d_vit,
            urik_asit=urik_asit,
            tsh=tsh,
        ),
        alerjiler=parse_csv_list(alerjiler),
        sevdigi_yemekler=parse_csv_list(sevdigi),
        sevmedigi_yemekler=parse_csv_list(sevmedigi),
        diyet_tercihi=diyet_tercihi,
        gunluk_insulin_dozu=gunluk_insulin_dozu,
    )

    plan = ai.build_full_plan(patient)
    e = plan["enerji_ve_makrolar"]
    m = e["makrolar"]
    d = plan["degisim_listesi"]
    ml = plan["ml_tahmini"]

    # Üst Metrik Kartları
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("BKİ (BMI)", f"{e['bki']} kg/m²", e["bki_sinifi"])
    k2.metric("Hedef Kalori", f"{e['hedef_kalori_kcal']} kcal", f"TDEE: {e['tdee_kcal']} kcal")
    k3.metric("Makro Dağılımı", f"%{m['karbonhidrat_yuzde']} / %{m['protein_yuzde']} / %{m['yag_yuzde']}", f"{m['karbonhidrat_g']}g CHO | {m['protein_g']}g PRO | {m['yag_g']}g YAĞ")
    k4.metric("ML Diyet Stratejisi", ml["onerilen_diyet_stratejisi"].split("(")[0].strip(), f"Güven: %{ml['guven_skoru']}")

    tab1, tab2, tab3, tab4 = st.tabs(["📅 7 Günlük Menü", "🧪 Klinik & İlaç Uyarıları", "📊 Değişim Listesi & ML", "📄 Ödev Raporu"])

    with tab1:
        st.subheader("7 Günlük Kişiselleştirilmiş Türk Mutfağı Menüsü")
        menu_cols = ["gun", "kahvalti", "kusluk_ara_ogun", "ogle", "ikindi_ara_ogun", "aksam", "ilac_ve_su_notu"]
        menu_df = pd.DataFrame(plan["haftalik_menu"])[menu_cols]
        menu_df.columns = ["Gün", "Kahvaltı", "Kuşluk Ara Öğün", "Öğle", "İkindi Ara Öğün", "Akşam", "İlaç & Su Notu"]
        st.dataframe(menu_df, use_container_width=True, hide_index=True)

    with tab2:
        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("Kan Değerleri & Klinik Kurallar")
            if plan["klinik_bulgular"]:
                for b in plan["klinik_bulgular"]:
                    st.warning(f"**{b['kategori']}** ({b['bulgu']})\n\n{b['beslenme_kurali']}")
            else:
                st.success("Özel klinik kısıtlama saptanmadı.")
        with col_b:
            st.subheader("İlaç–Besin Etkileşimleri (DrugBank 6.0)")
            if plan["ilac_etkilesimleri"]:
                for ilac in plan["ilac_etkilesimleri"]:
                    uyari_metni = "\n".join(f"- {u}" for u in ilac["turkce_uyarilar"]) or "- Özel uyarı yok."
                    st.error(f"**{ilac['girilen_ilac']}** → *{ilac['eslesen_etken_madde'] or 'Bilinmiyor'}*\n{uyari_metni}")
            else:
                st.info("İlaç girilmedi.")

    with tab3:
        col_x, col_y = st.columns(2)
        with col_x:
            st.subheader("Türkiye Değişim Listesi")
            deg_df = pd.DataFrame(
                [
                    {"Besin Grubu": "Süt / Yoğurt", "Değişim": d["sut_yogurt"]},
                    {"Besin Grubu": "Et / Yumurta / Peynir", "Değişim": d["et_yumurta_peynir"]},
                    {"Besin Grubu": "Ekmek / Tahıl / Kurubaklagil (EYG)", "Değişim": d["ekmek_tahil_eyg"]},
                    {"Besin Grubu": "Sebze", "Değişim": d["sebze"]},
                    {"Besin Grubu": "Meyve", "Değişim": d["meyve"]},
                    {"Besin Grubu": "Yağ", "Değişim": d["yag"]},
                ]
            )
            st.table(deg_df)
            st.caption(f"Değişim Toplam Enerji: **{d['degisim_toplam_kcal']} kcal** | Günlük Su: **{e['gunluk_su_ml']} ml**")
        with col_y:
            st.subheader("Kendi Eğittiğimiz ML Model Olasılıkları")
            st.table(pd.DataFrame(ml["olasilik_dagilimi"]))

    with tab4:
        report_md = generate_homework_report_md(plan)
        st.download_button(
            label="📥 Ödev Raporunu İndir (.md)",
            data=report_md,
            file_name=f"diyet_raporu_{ad_soyad.lower().replace(' ', '_')}.md",
            mime="text/markdown",
            use_container_width=True,
        )
        st.markdown(report_md)
else:
    st.info("👈 Sol menüden hasta bilgilerini, kan değerlerini, ilaçlarını ve sevdiği/sevmediği yemekleri girip **Diyet Planı Oluştur** butonuna tıklayın.")
