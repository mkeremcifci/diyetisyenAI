import React, { useState, useRef, useEffect } from "react";

const trNorm = (s) =>
  String(s || "")
    .toLocaleLowerCase("tr-TR")
    .replace(/ğ/g, "g")
    .replace(/ü/g, "u")
    .replace(/ş/g, "s")
    .replace(/ı/g, "i")
    .replace(/ö/g, "o")
    .replace(/ç/g, "c");

/**
 * Aramalı, yazım hatasız çoklu seçim bileşeni.
 * options: string[] veya { value: string, label: string }[]
 */
export default function MultiSelect({
  label,
  options = [],
  selected = [],
  onChange,
  placeholder = "Ara ve seç...",
  allowCustom = false,
}) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const wrapperRef = useRef(null);

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const normalizedOptions = options.map((opt) =>
    typeof opt === "string" ? { value: opt, label: opt } : opt
  );

  const selectedSet = new Set(selected.map((x) => trNorm(x)));
  const qNorm = trNorm(query.trim());

  const filtered = normalizedOptions
    .filter((opt) => !selectedSet.has(trNorm(opt.value)))
    .filter((opt) => !qNorm || trNorm(opt.label).includes(qNorm) || trNorm(opt.value).includes(qNorm))
    .slice(0, 30);

  const addItem = (val) => {
    const clean = val.trim();
    if (!clean || selectedSet.has(trNorm(clean))) return;
    onChange([...selected, clean]);
    setQuery("");
  };

  const removeItem = (val) => {
    onChange(selected.filter((x) => x !== val));
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      if (filtered.length > 0 && qNorm) {
        addItem(filtered[0].value);
      } else if (allowCustom && query.trim()) {
        addItem(query.trim());
      }
    }
  };

  return (
    <div className="ms-wrapper" ref={wrapperRef}>
      <span className="ms-label">{label}</span>
      <div className="ms-box" onClick={() => setOpen(true)}>
        {selected.map((item) => (
          <span className="ms-chip" key={item}>
            {item}
            <button
              type="button"
              className="ms-chip-remove"
              onClick={(e) => {
                e.stopPropagation();
                removeItem(item);
              }}
              aria-label={`${item} kaldır`}
            >
              ×
            </button>
          </span>
        ))}
        <input
          type="text"
          className="ms-input"
          value={query}
          onFocus={() => setOpen(true)}
          onChange={(e) => {
            setQuery(e.target.value);
            setOpen(true);
          }}
          onKeyDown={handleKeyDown}
          placeholder={selected.length === 0 ? placeholder : "Ekle..."}
        />
      </div>

      {open && (
        <div className="ms-dropdown">
          {filtered.length > 0 ? (
            filtered.map((opt) => (
              <button
                type="button"
                key={opt.value}
                className="ms-option"
                onClick={() => addItem(opt.value)}
              >
                {opt.label}
              </button>
            ))
          ) : allowCustom && query.trim() ? (
            <button
              type="button"
              className="ms-option ms-custom"
              onClick={() => addItem(query.trim())}
            >
              + "{query.trim()}" ekle
            </button>
          ) : (
            <div className="ms-empty">Eşleşen kayıt bulunamadı</div>
          )}
        </div>
      )}
    </div>
  );
}
