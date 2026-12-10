import React, { useState, useEffect } from "react";
import MultiSelect from "./components/MultiSelect.jsx";

const API_BASE = import.meta.env.VITE_API_URL || "";

const PRESETS = {
  diyabet_ht: {
    ad_soyad: "Ayşe Yılmaz",
    yas: 54,
    cinsiyet: "kadin",
    boy_cm: 162,
    kilo_kg: 84,
    aktivite_duzeyi: "hafif",
    hedef: "kilo_verme",
    diyet_tercihi: "normal",
    hastaliklar: ["Tip 2 Diyabet", "Hipertansiyon"],
    ilaclar: ["Glucophage", "Coumadin", "Euthyrox"],
    alerjiler: [],
    sevdigi_yemekler: ["Tavuk", "Mercimek", "Kabak", "Yoğurt"],
    sevmedigi_yemekler: ["Patlıcan", "Pırasa", "Balık"],
    kan: {
      aclik_glukoz: "148",
      hba1c: "7.4",
      ldl: "155",
      hdl: "",
      trigliserid: "195",
      total_kolesterol: "",
      tansiyon_sistolik: "145",
      tansiyon_diyastolik: "92",
      potasyum: "",
      sodyum: "",
      ure: "",
      pt_inr: "",
      ferritin: "14",
      hemoglobin: "",
      b12: "",
      d_vitamini: "16",
      urik_asit: "",
      kreatinin: "",
      egfr: "",
      tsh: "",
    },
  },
  bobrek: {
    ad_soyad: "Mehmet Kaya",
    yas: 63,
    cinsiyet: "erkek",
    boy_cm: 174,
    kilo_kg: 78,
    aktivite_duzeyi: "sedanter",
    hedef: "koruma",
    diyet_tercihi: "normal",
    hastaliklar: ["Kronik Böbrek Hastalığı", "Hipertansiyon"],
    ilaclar: ["Delix", "Lasix"],
    alerjiler: [],
    sevdigi_yemekler: ["Tavuk", "Kabak", "Elma"],
    sevmedigi_yemekler: ["Bamya", "Kereviz"],
    kan: {
      aclik_glukoz: "",
      hba1c: "",
      ldl: "",
      hdl: "",
      trigliserid: "",
      total_kolesterol: "",
      tansiyon_sistolik: "148",
      tansiyon_diyastolik: "88",
      potasyum: "5.4",
      sodyum: "",
      ure: "",
      pt_inr: "",
      ferritin: "",
      hemoglobin: "",
      b12: "",
      d_vitamini: "",
      urik_asit: "",
      kreatinin: "1.8",
      egfr: "42",
      tsh: "",
    },
  },
  colyak_anemi: {
    ad_soyad: "Zeynep Demir",
    yas: 29,
    cinsiyet: "kadin",
    boy_cm: 166,
    kilo_kg: 56,
    aktivite_duzeyi: "orta",
    hedef: "koruma",
    diyet_tercihi: "normal",
    hastaliklar: ["Çölyak Hastalığı", "Hipotiroidi", "Demir Eksikliği Anemisi"],
    ilaclar: ["Euthyrox", "Ferro Sanol"],
    alerjiler: ["Gluten"],
    sevdigi_yemekler: ["Mercimek", "Yumurta", "Kabak"],
    sevmedigi_yemekler: ["Mantar"],
    kan: {
      aclik_glukoz: "",
      hba1c: "",
      ldl: "",
      hdl: "",
      trigliserid: "",
      total_kolesterol: "",
      tansiyon_sistolik: "",
      tansiyon_diyastolik: "",
      potasyum: "",
      sodyum: "",
      ure: "",
      pt_inr: "",
      ferritin: "9",
      hemoglobin: "10.8",
      b12: "190",
      d_vitamini: "14",
      urik_asit: "",
      kreatinin: "",
      egfr: "",
      tsh: "6.1",
    },
  },
};

const BLOOD_FIELDS = [
  ["aclik_glukoz", "Açlık Glukoz", "mg/dL"],
  ["hba1c", "HbA1c", "%"],
  ["ldl", "LDL", "mg/dL"],
  ["hdl", "HDL", "mg/dL"],
  ["trigliserid", "Trigliserid", "mg/dL"],
  ["total_kolesterol", "Total Kol.", "mg/dL"],
  ["tansiyon_sistolik", "Tansiyon Sis.", "mmHg"],
  ["tansiyon_diyastolik", "Tansiyon Diy.", "mmHg"],
  ["potasyum", "Potasyum", "mEq/L"],
  ["sodyum", "Sodyum (Na+)", "mEq/L"],
  ["ure", "Üre", "mg/dL"],
  ["kreatinin", "Kreatinin", "mg/dL"],
  ["egfr", "eGFR", "mL/dk"],
  ["pt_inr", "PT INR", "INR"],
  ["ferritin", "Ferritin", "ng/mL"],
  ["hemoglobin", "Hemoglobin", "g/dL"],
  ["b12", "Vitamin B12", "pg/mL"],
  ["d_vitamini", "D Vitamini", "ng/mL"],
  ["urik_asit", "Ürik Asit", "mg/dL"],
  ["tsh", "TSH", "mIU/L"],
];

export default function App() {
  const [form, setForm] = useState(PRESETS.diyabet_ht);
  const [activePreset, setActivePreset] = useState("diyabet_ht");
  const [bloodOpen, setBloodOpen] = useState(true);
  const [options, setOptions] = useState({
    hastaliklar: [],
    alerjiler: [],
    ilaclar: [],
    yemekler: [],
  });
  const [result, setResult] = useState(null);
  const [activeTab, setActiveTab] = useState("menu");
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");
  const [modelAccuracy, setModelAccuracy] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE}/api/options`)
      .then((r) => r.json())
      .then((data) => setOptions(data))
      .catch(() => {});

    fetch(`${API_BASE}/api/metrics`)
      .then((r) => r.json())
      .then((data) => {
        const dc = data?.diet_classifier;
        const acc = dc?.benchmark?.[dc?.winner]?.test_accuracy;
        if (typeof acc === "number") {
          setModelAccuracy((acc * 100).toFixed(1));
        }
      })
      .catch(() => {});
  }, []);

  const selectPreset = (key) => {
    setActivePreset(key);
    setForm(PRESETS[key]);
  };

  const updateField = (key, val) => setForm((prev) => ({ ...prev, [key]: val }));
  const updateKan = (key, val) =>
    setForm((prev) => ({ ...prev, kan: { ...prev.kan, [key]: val } }));

  const toggleAllergy = (al) => {
    setForm((prev) => {
      const exists = prev.alerjiler.includes(al);
      return {
        ...prev,
        alerjiler: exists ? prev.alerjiler.filter((x) => x !== al) : [...prev.alerjiler, al],
      };
    });
  };

  const filledBloodCount = Object.values(form.kan).filter((v) => String(v || "").trim() !== "").length;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const bloodLabelMap = Object.fromEntries(BLOOD_FIELDS.map(([k, lbl]) => [k, lbl]));
      const invalidFields = [];
      const kan_degerleri = {};
      for (const [k, v] of Object.entries(form.kan)) {
        const cleaned = String(v || "").trim().replace(",", ".");
        if (cleaned === "") {
          kan_degerleri[k] = null;
        } else {
          const num = Number(cleaned);
          if (!Number.isFinite(num) || num < 0) {
            invalidFields.push(bloodLabelMap[k] || k);
          } else {
            kan_degerleri[k] = num;
          }
        }
      }

      const insCleaned = String(form.gunluk_insulin_dozu || "").trim().replace(",", ".");
      let insulinVal = null;
      if (insCleaned !== "") {
        const num = Number(insCleaned);
        if (!Number.isFinite(num) || num <= 0) {
          invalidFields.push("Günlük İnsülin Dozu");
        } else {
          insulinVal = num;
        }
      }

      if (invalidFields.length > 0) {
        setError(`Geçersiz sayısal değer girildi: ${invalidFields.join(", ")}. Lütfen yalnızca geçerli pozitif sayı girin.`);
        setLoading(false);
        return;
      }

      const payload = {
        ad_soyad: form.ad_soyad,
        yas: Number(form.yas),
        cinsiyet: form.cinsiyet,
        boy_cm: Number(form.boy_cm),
        kilo_kg: Number(form.kilo_kg),
        aktivite_duzeyi: form.aktivite_duzeyi,
        hedef: form.hedef,
        diyet_tercihi: form.diyet_tercihi,
        hastaliklar: form.hastaliklar,
        ilaclar: form.ilaclar,
        alerjiler: form.alerjiler,
        sevdigi_yemekler: form.sevdigi_yemekler,
        sevmedigi_yemekler: form.sevmedigi_yemekler,
        kan_degerleri,
        gunluk_insulin_dozu: insulinVal,
      };

      const res = await fetch(`${API_BASE}/api/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const txt = await res.text();
        throw new Error(`Sunucu hatası (${res.status}): ${txt}`);
      }
      const data = await res.json();
      setResult(data);
    } catch (err) {
      setError(err.message || "API bağlantı hatası. FastAPI sunucusunun çalıştığından emin olun.");
    } finally {
      setLoading(false);
    }
  };

  const downloadReport = () => {
    if (!result?.report_md) return;
    const blob = new Blob([result.report_md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `diyet_raporu_${form.ad_soyad.toLowerCase().replace(/\s+/g, "_")}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const copyReport = async () => {
    if (!result?.report_md) return;
    await navigator.clipboard.writeText(result.report_md);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const plan = result?.plan;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-logo">🥗</div>
          <div>
            <div className="brand-title-row">
              <h1>Diyetisyen AI</h1>
              <span className="status-pill">
                ● Model Aktif{modelAccuracy ? ` · %${modelAccuracy}` : ""}
              </span>
            </div>
            <p>Klinik Beslenme, İlaç–Besin Etkileşimi &amp; ADIME Ödev Planlayıcı</p>
          </div>
        </div>

        <div className="preset-bar">
          <span className="preset-label">Hazır Vaka:</span>
          <button
            type="button"
            className={activePreset === "diyabet_ht" ? "preset-btn active" : "preset-btn"}
            onClick={() => selectPreset("diyabet_ht")}
          >
            Diyabet + HT
          </button>
          <button
            type="button"
            className={activePreset === "bobrek" ? "preset-btn active" : "preset-btn"}
            onClick={() => selectPreset("bobrek")}
          >
            Böbrek + K+
          </button>
          <button
            type="button"
            className={activePreset === "colyak_anemi" ? "preset-btn active" : "preset-btn"}
            onClick={() => selectPreset("colyak_anemi")}
          >
            Çölyak + Anemi
          </button>
        </div>
      </header>

      <main className="layout">
        <aside className="sidebar-card">
          <form onSubmit={handleSubmit} className="sidebar-form">
            <div className="form-section">
              <div className="section-head">
                <span className="step-num">1</span>
                <h2>Hasta &amp; Antropometri</h2>
              </div>

              <label className="field">
                <span>Hasta / Vaka Adı</span>
                <input
                  value={form.ad_soyad}
                  onChange={(e) => updateField("ad_soyad", e.target.value)}
                  required
                />
              </label>

              <div className="grid-2">
                <label className="field">
                  <span>Yaş</span>
                  <input
                    type="number"
                    value={form.yas}
                    onChange={(e) => updateField("yas", e.target.value)}
                    required
                  />
                </label>
                <label className="field">
                  <span>Cinsiyet</span>
                  <select value={form.cinsiyet} onChange={(e) => updateField("cinsiyet", e.target.value)}>
                    <option value="kadin">Kadın</option>
                    <option value="erkek">Erkek</option>
                  </select>
                </label>
                <label className="field">
                  <span>Boy (cm)</span>
                  <input
                    type="number"
                    step="0.5"
                    value={form.boy_cm}
                    onChange={(e) => updateField("boy_cm", e.target.value)}
                    required
                  />
                </label>
                <label className="field">
                  <span>Kilo (kg)</span>
                  <input
                    type="number"
                    step="0.5"
                    value={form.kilo_kg}
                    onChange={(e) => updateField("kilo_kg", e.target.value)}
                    required
                  />
                </label>
              </div>

              <div className="grid-2">
                <label className="field">
                  <span>Aktivite</span>
                  <select value={form.aktivite_duzeyi} onChange={(e) => updateField("aktivite_duzeyi", e.target.value)}>
                    <option value="sedanter">Sedanter</option>
                    <option value="hafif">Hafif Aktif</option>
                    <option value="orta">Orta Aktif</option>
                    <option value="aktif">Aktif</option>
                    <option value="cok_aktif">Çok Aktif</option>
                  </select>
                </label>
                <label className="field">
                  <span>Hedef</span>
                  <select value={form.hedef} onChange={(e) => updateField("hedef", e.target.value)}>
                    <option value="kilo_verme">Kilo Verme</option>
                    <option value="koruma">Kilo Koruma</option>
                    <option value="kilo_alma">Kilo Alma</option>
                  </select>
                </label>
              </div>

              <div className="grid-2">
                <label className="field">
                  <span>Diyet Tercihi</span>
                  <select value={form.diyet_tercihi} onChange={(e) => updateField("diyet_tercihi", e.target.value)}>
                    <option value="normal">Normal</option>
                    <option value="vejetaryen">Vejetaryen</option>
                    <option value="vegan">Vegan</option>
                  </select>
                </label>
                <label className="field">
                  <span>Günlük İnsülin <small className="unit">(Ü — ops.)</small></span>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={form.gunluk_insulin_dozu || ""}
                    onChange={(e) => updateField("gunluk_insulin_dozu", e.target.value)}
                    placeholder="Örn. 40"
                  />
                </label>
              </div>
            </div>

            <div className="form-section">
              <div className="section-head">
                <span className="step-num">2</span>
                <h2>Hastalık, İlaç &amp; Tercihler</h2>
              </div>

              <MultiSelect
                label="Tanılı Hastalıklar"
                options={options.hastaliklar}
                selected={form.hastaliklar}
                onChange={(vals) => updateField("hastaliklar", vals)}
                placeholder="Hastalık ara ve seç..."
              />

              <MultiSelect
                label="Kullandığı İlaçlar (1.500+ Marka & Etken Madde)"
                options={options.ilaclar}
                selected={form.ilaclar}
                onChange={(vals) => updateField("ilaclar", vals)}
                placeholder="İlaç ara... (Coumadin, Glucophage...)"
              />

              <div className="allergy-block">
                <span className="ms-label">Alerji / İntolerans</span>
                <div className="allergy-pills">
                  {options.alerjiler.map((al) => {
                    const active = form.alerjiler.includes(al);
                    return (
                      <button
                        type="button"
                        key={al}
                        className={active ? "toggle-pill active" : "toggle-pill"}
                        onClick={() => toggleAllergy(al)}
                      >
                        {active ? "✓ " : "+ "}
                        {al}
                      </button>
                    );
                  })}
                </div>
              </div>

              <MultiSelect
                label="Sevdiği Yemekler"
                options={options.yemekler}
                selected={form.sevdigi_yemekler}
                onChange={(vals) => updateField("sevdigi_yemekler", vals)}
                placeholder="Seç veya yazıp Enter'a bas..."
                allowCustom
              />

              <MultiSelect
                label="Sevmediği Yemekler"
                options={options.yemekler}
                selected={form.sevmedigi_yemekler}
                onChange={(vals) => updateField("sevmedigi_yemekler", vals)}
                placeholder="Seç veya yazıp Enter'a bas..."
                allowCustom
              />
            </div>

            <div className="form-section">
              <button
                type="button"
                className="accordion-trigger"
                onClick={() => setBloodOpen((v) => !v)}
              >
                <div className="section-head" style={{ margin: 0 }}>
                  <span className="step-num">3</span>
                  <h2>Kan Değerleri</h2>
                  <span className="count-badge">{filledBloodCount} dolu</span>
                </div>
                <span className="chevron">{bloodOpen ? "▲" : "▼"}</span>
              </button>

              {bloodOpen && (
                <div className="grid-2 blood-grid">
                  {BLOOD_FIELDS.map(([key, label, unit]) => (
                    <label className="field" key={key}>
                      <span>
                        {label} <small className="unit">({unit})</small>
                      </span>
                      <input
                        type="text"
                        inputMode="decimal"
                        value={form.kan[key] || ""}
                        onChange={(e) => updateKan(key, e.target.value)}
                        placeholder="-"
                      />
                    </label>
                  ))}
                </div>
              )}
            </div>

            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? "⏳ Klinik Model Hesaplıyor..." : "✨ Diyet Planı & ADIME Raporu Üret"}
            </button>
          </form>
        </aside>

        <section className="content-area">
          {error && <div className="alert-error">{error}</div>}

          {!plan ? (
            <div className="empty-state">
              <div className="empty-badge">🩺 Klinik Karar Destek Sistemi</div>
              <h2>Kişiselleştirilmiş Diyet Planı Oluşturun</h2>
              <p>
                Sol panelden hastanın antropometrik bilgilerini, kan değerlerini, ilaçlarını ve yemek tercihlerini seçin;
                ardından <strong>Diyet Planı &amp; ADIME Raporu Üret</strong> butonuna tıklayın.
              </p>
              <div className="empty-features">
                <div>✅ 1.423 DrugBank İlaç–Besin Kontrolü</div>
                <div>✅ 3.319 Türkçe Tarif Optimizasyonu</div>
                <div>✅ Otomatik ADIME / PES &amp; Değişim Listesi</div>
              </div>
            </div>
          ) : (
            <>
              <div className="kpi-grid">
                <div className="kpi-card">
                  <span className="kpi-title">BKİ (BMI)</span>
                  <strong className="kpi-val">{plan.enerji_ve_makrolar.bki} <small>kg/m²</small></strong>
                  <span className="kpi-sub">{plan.enerji_ve_makrolar.bki_sinifi}</span>
                </div>
                <div className="kpi-card kpi-accent">
                  <span className="kpi-title">Günlük Kalori (Ort. / Hedef)</span>
                  <strong className="kpi-val">
                    {plan.menu_optimizasyon_ozeti.ortalama_gunluk_kcal} / {plan.enerji_ve_makrolar.hedef_kalori_kcal}
                  </strong>
                  <span className="kpi-sub badge-ok">
                    %{plan.menu_optimizasyon_ozeti.ortalama_kalori_uyum_yuzde} hedef uyumu
                  </span>
                </div>
                <div className="kpi-card">
                  <span className="kpi-title">Makro Dağılımı</span>
                  <strong className="kpi-val">
                    %{plan.enerji_ve_makrolar.makrolar.karbonhidrat_yuzde} / %{plan.enerji_ve_makrolar.makrolar.protein_yuzde} / %{plan.enerji_ve_makrolar.makrolar.yag_yuzde}
                  </strong>
                  <span className="kpi-sub">
                    {plan.enerji_ve_makrolar.makrolar.karbonhidrat_g}g CHO · {plan.enerji_ve_makrolar.makrolar.protein_g}g PRO · {plan.enerji_ve_makrolar.makrolar.yag_g}g YAĞ
                  </span>
                </div>
                <div className="kpi-card">
                  <span className="kpi-title">ML Strateji ({plan.ml_tahmini.kullanilan_model})</span>
                  <strong className="kpi-val">{plan.ml_tahmini.onerilen_diyet_stratejisi.split("(")[0].trim()}</strong>
                  <span className="kpi-sub">
                    Güven Skoru: %{plan.ml_tahmini.guven_skoru}
                    {plan.ml_tahmini.eksik_biyokimya?.length > 0 ? " · Sınırlı veri" : ""}
                  </span>
                </div>
              </div>

              <div className="tabs">
                <button className={activeTab === "menu" ? "tab active" : "tab"} onClick={() => setActiveTab("menu")}>
                  📅 7 Günlük Menü
                </button>
                <button className={activeTab === "cho" ? "tab active" : "tab"} onClick={() => setActiveTab("cho")}>
                  🍞 Karbonhidrat Sayımı
                </button>
                <button className={activeTab === "clinical" ? "tab active" : "tab"} onClick={() => setActiveTab("clinical")}>
                  🧪 Klinik, PES &amp; İlaçlar
                </button>
                <button className={activeTab === "exchange" ? "tab active" : "tab"} onClick={() => setActiveTab("exchange")}>
                  📊 Değişim Listesi &amp; ML
                </button>
                <button className={activeTab === "report" ? "tab active" : "tab"} onClick={() => setActiveTab("report")}>
                  📄 ADIME Ödev Raporu
                </button>
              </div>

              {activeTab === "menu" && (
                <div className="menu-grid">
                  {plan.haftalik_menu.map((day) => {
                    const oc = day.ogun_cho_sayimi || {};
                    const choBadge = (k) =>
                      oc[k] ? (
                        <span className="cho-inline-badge">
                          {oc[k].cho_g}g CHO · {oc[k].cho_degisimi} değ.
                        </span>
                      ) : null;
                    return (
                      <article className="day-card" key={day.gun}>
                        <div className="day-header">
                          <h3>{day.gun}</h3>
                          <div className="day-badges">
                            <span className="pill">{day.gunluk_toplam.kcal} kcal · %{day.kalori_uyum_yuzde}</span>
                            <span className="pill-soft">PRO {day.gunluk_toplam.protein_g}g</span>
                            <span className="pill-soft">
                              CHO {day.gunluk_toplam.karbonhidrat_g}g ({day.gunluk_toplam.cho_degisimi} değ.)
                            </span>
                            <span className="pill-soft">YAĞ {day.gunluk_toplam.yag_g}g</span>
                            <span className="pill-soft">Lif {day.gunluk_toplam.lif_g}g</span>
                            <span className="pill-soft">Na {day.gunluk_toplam.sodyum_mg}mg</span>
                          </div>
                        </div>

                        <div className="meals-stack">
                          <div className="meal-row">
                            <span className="meal-tag">Kahvaltı</span>
                            <p>{day.kahvalti} {choBadge("kahvalti")}</p>
                          </div>
                          <div className="meal-row">
                            <span className="meal-tag">Kuşluk</span>
                            <p>{day.kusluk_ara_ogun} {choBadge("kusluk")}</p>
                          </div>
                          <div className="meal-row">
                            <span className="meal-tag">Öğle</span>
                            <p>{day.ogle} {choBadge("ogle")}</p>
                          </div>
                          <div className="meal-row">
                            <span className="meal-tag">İkindi</span>
                            <p>{day.ikindi_ara_ogun} {choBadge("ikindi")}</p>
                          </div>
                          <div className="meal-row">
                            <span className="meal-tag">Akşam</span>
                            <p>{day.aksam} {choBadge("aksam")}</p>
                          </div>
                        </div>

                        <div className="drug-note">
                          <strong>💊 İlaç &amp; Su Notu:</strong> {day.ilac_ve_su_notu}
                        </div>
                      </article>
                    );
                  })}
                </div>
              )}

              {activeTab === "cho" && plan.menu_optimizasyon_ozeti?.karbonhidrat_sayimi && (
                <div className="two-col">
                  <div className="panel">
                    <h3>Öğün Bazlı Karbonhidrat Sayımı (15 g = 1 Değişim)</h3>
                    <div className="info-box">
                      Hedef Günlük CHO: <strong>{plan.menu_optimizasyon_ozeti.karbonhidrat_sayimi.hedef_gunluk_cho_g} g</strong> (
                      <strong>{plan.menu_optimizasyon_ozeti.karbonhidrat_sayimi.hedef_gunluk_cho_degisimi} CHO değişimi</strong>) ·
                      Menü Ortalaması: <strong>{plan.menu_optimizasyon_ozeti.ortalama_karbonhidrat_g} g</strong> (
                      <strong>{plan.menu_optimizasyon_ozeti.karbonhidrat_sayimi.ortalama_gunluk_cho_degisimi} CHO değişimi</strong>)
                    </div>

                    {plan.menu_optimizasyon_ozeti.karbonhidrat_sayimi.insulin_cho_orani_500_kurali && (
                      <div className="warn-box">
                        <strong>500 Kuralı (İnsülin / CHO Oranı):</strong> 1 Ünite hızlı etkili insülin ≈{" "}
                        <strong>{plan.menu_optimizasyon_ozeti.karbonhidrat_sayimi.insulin_cho_orani_500_kurali} g CHO</strong>
                        <p>Günlük toplam insülin: {plan.menu_optimizasyon_ozeti.karbonhidrat_sayimi.gunluk_insulin_dozu} Ü. Yalnızca eğitim/hesaplama referansıdır; insülin dozu mutlaka hekim tarafından belirlenir.</p>
                      </div>
                    )}

                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Öğün</th>
                          <th style={{ textAlign: "right" }}>Ort. CHO</th>
                          <th style={{ textAlign: "right" }}>Net CHO</th>
                          <th style={{ textAlign: "right" }}>CHO Değişimi</th>
                          {plan.menu_optimizasyon_ozeti.karbonhidrat_sayimi.insulin_cho_orani_500_kurali && (
                            <th style={{ textAlign: "right" }}>Tahm. Bolus</th>
                          )}
                        </tr>
                      </thead>
                      <tbody>
                        {[
                          ["kahvalti", "Kahvaltı"],
                          ["kusluk", "Kuşluk Ara Öğün"],
                          ["ogle", "Öğle"],
                          ["ikindi", "İkindi Ara Öğün"],
                          ["aksam", "Akşam"],
                        ].map(([k, lbl]) => {
                          const row = plan.menu_optimizasyon_ozeti.karbonhidrat_sayimi.ogun_ortalamalari[k];
                          return (
                            <tr key={k}>
                              <td>{lbl}</td>
                              <td className="num">{row.ort_cho_g} g</td>
                              <td className="num">{row.ort_net_cho_g} g</td>
                              <td className="num">{row.ort_cho_degisimi}</td>
                              {plan.menu_optimizasyon_ozeti.karbonhidrat_sayimi.insulin_cho_orani_500_kurali && (
                                <td className="num">{row.tahmini_bolus_unite} Ü</td>
                              )}
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>

                  <div className="panel">
                    <h3>Türkiye Standart CHO Değişim Referansı</h3>
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Besin / Porsiyon</th>
                          <th style={{ textAlign: "right" }}>CHO (g)</th>
                          <th style={{ textAlign: "right" }}>Değişim</th>
                        </tr>
                      </thead>
                      <tbody>
                        {plan.menu_optimizasyon_ozeti.karbonhidrat_sayimi.referans_listesi.map((ref, idx) => (
                          <tr key={idx}>
                            <td>{ref.besin}</td>
                            <td className="num">{ref.cho_g} g</td>
                            <td className="num">{ref.degisim}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {activeTab === "clinical" && (
                <div className="two-col">
                  <div className="panel">
                    <h3>ADIME / PES Beslenme Tanıları</h3>
                    {plan.pes_tanilari.map((p, i) => (
                      <div className="info-box" key={i}>{p.replace(/\*\*/g, "")}</div>
                    ))}
                    <h3 className="panel-subhead">Kan Değerleri &amp; Tıbbi Beslenme Kuralları</h3>
                    {plan.klinik_bulgular.map((b, i) => (
                      <div className="warn-box" key={i}>
                        <div className="box-title">
                          <strong>{b.kategori}</strong>
                          <span className="muted">{b.bulgu}</span>
                        </div>
                        <p>{b.beslenme_kurali}</p>
                      </div>
                    ))}
                  </div>

                  <div className="panel">
                    <h3>İlaç–Besin Etkileşimleri (DrugBank 6.0)</h3>
                    {plan.ilac_etkilesimleri.length === 0 ? (
                      <p className="muted">İlaç seçilmedi.</p>
                    ) : (
                      plan.ilac_etkilesimleri.map((ilac, i) => (
                        <div className="danger-box" key={i}>
                          <div className="box-title">
                            <strong>{ilac.girilen_ilac}</strong>
                            <span className="drug-generic">{ilac.eslesen_etken_madde || "Eşleşmedi"}</span>
                          </div>
                          <ul>
                            {ilac.turkce_uyarilar.map((u, j) => (
                              <li key={j}>{u}</li>
                            ))}
                          </ul>
                        </div>
                      ))
                    )}

                    {plan.benzer_klinik_vakalar?.length > 0 && (
                      <>
                        <h3 className="panel-subhead">Benzer Klinik Vakalar (RAG Referans)</h3>
                        {plan.benzer_klinik_vakalar.map((sc, i) => (
                          <div className="info-box" key={i}>
                            <div className="box-title">
                              <strong>{sc.vaka_dosyasi}</strong>
                              <span className="muted">Benzerlik: {Math.round(sc.benzerlik * 100)}%</span>
                            </div>
                            <p>{sc.ozet}</p>
                          </div>
                        ))}
                      </>
                    )}
                  </div>
                </div>
              )}

              {activeTab === "exchange" && (
                <div className="two-col">
                  <div className="panel">
                    <h3>Türkiye Değişim Listesi</h3>
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Besin Grubu</th>
                          <th style={{ textAlign: "right" }}>Günlük Değişim</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr><td>Süt / Yoğurt</td><td className="num">{plan.degisim_listesi.sut_yogurt}</td></tr>
                        <tr><td>Et / Yumurta / Peynir</td><td className="num">{plan.degisim_listesi.et_yumurta_peynir}</td></tr>
                        {plan.degisim_listesi.bitkisel_protein > 0 && (
                          <tr><td>Bitkisel Protein (Kurubaklagil / Tofu)</td><td className="num">{plan.degisim_listesi.bitkisel_protein}</td></tr>
                        )}
                        <tr><td>Ekmek / Tahıl / Kurubaklagil (EYG)</td><td className="num">{plan.degisim_listesi.ekmek_tahil_eyg}</td></tr>
                        <tr><td>Sebze</td><td className="num">{plan.degisim_listesi.sebze}</td></tr>
                        <tr><td>Meyve</td><td className="num">{plan.degisim_listesi.meyve}</td></tr>
                        <tr><td>Yağ</td><td className="num">{plan.degisim_listesi.yag}</td></tr>
                        <tr className="total-row">
                          <td>Değişim Toplam Enerji</td>
                          <td className="num">{plan.degisim_listesi.degisim_toplam_kcal} kcal</td>
                        </tr>
                      </tbody>
                    </table>
                    {plan.degisim_listesi.degisim_notu && (
                      <div className="info-box" style={{ marginTop: "10px" }}>
                        {plan.degisim_listesi.degisim_notu}
                      </div>
                    )}
                    <div className="water-banner">
                      💧 Günlük Su Hedefi: <strong>{plan.enerji_ve_makrolar.gunluk_su_ml} ml</strong>
                      {plan.enerji_ve_makrolar.duzeltilmis_kilo_kg && (
                        <> · Düzeltilmiş Ağırlık: <strong>{plan.enerji_ve_makrolar.duzeltilmis_kilo_kg} kg</strong></>
                      )}
                    </div>
                  </div>

                  <div className="panel">
                    <h3>ML Diyet Stratejisi Olasılıkları</h3>
                    {plan.ml_tahmini.guven_notu && (
                      <div className="warn-box" style={{ marginBottom: "12px" }}>
                        <strong>⚠️ Model Veri &amp; Kapsam Notu:</strong>
                        <p>{plan.ml_tahmini.guven_notu}</p>
                      </div>
                    )}
                    {plan.ml_tahmini.olasilik_dagilimi.map((o, i) => (
                      <div className="prob-row" key={i}>
                        <div className="prob-label">
                          <span>{o.strateji}</span>
                          <strong>%{o.olasilik_yuzde}</strong>
                        </div>
                        <div className="prob-bar">
                          <div className="prob-fill" style={{ width: `${o.olasilik_yuzde}%` }} />
                        </div>
                      </div>
                    ))}
                    <h3 className="panel-subhead">Klinik Kılavuz Referans Hedefleri (DASH / TÜBER)</h3>
                    <div className="dash-grid">
                      <div className="dash-item">
                        <span>Maks. Doymuş Yağ</span>
                        <strong>{plan.ml_tahmini.ml_dash_hedefleri.max_daily_saturated_fat_g} g</strong>
                      </div>
                      <div className="dash-item">
                        <span>Min. Lif</span>
                        <strong>{plan.ml_tahmini.ml_dash_hedefleri.min_daily_fiber_g} g</strong>
                      </div>
                      <div className="dash-item">
                        <span>Sebze Hedefi</span>
                        <strong>{plan.ml_tahmini.ml_dash_hedefleri.min_daily_servings_of_vegetables} pors.</strong>
                      </div>
                      <div className="dash-item">
                        <span>Meyve Hedefi</span>
                        <strong>{plan.ml_tahmini.ml_dash_hedefleri.min_daily_servings_of_fruit} pors.</strong>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {activeTab === "report" && (
                <div className="panel">
                  <div className="report-actions">
                    <button className="btn-primary btn-inline" onClick={downloadReport}>
                      📥 Ödev Raporunu İndir (.md)
                    </button>
                    <button className="preset-btn" onClick={copyReport}>
                      {copied ? "✅ Kopyalandı!" : "📋 Metni Kopyala"}
                    </button>
                    <button className="preset-btn" onClick={() => window.print()}>
                      🖨️ Yazdır / PDF Kaydet
                    </button>
                  </div>
                  <pre className="report-pre">{result.report_md}</pre>
                </div>
              )}
            </>
          )}
        </section>
      </main>
    </div>
  );
}
