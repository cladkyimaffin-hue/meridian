import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { fetchSuppliers, type SupplierOut } from "./api";

export function supplierLabel(supplier: SupplierOut): string {
  const code = (supplier.code ?? "").trim();
  const name = (supplier.name ?? "").trim();
  if (code && name) return `${code} - ${name}`;
  return code || name || `#${supplier.id}`;
}

// Поле «Поставщик» с поиском по справочнику LV_Supplier (14 тыс. записей):
// при открытии и вводе текста запрашивает /api/products/suppliers?q=...
export default function SupplierSelect({
  value,
  query,
  onQueryChange,
  onSelect,
}: {
  value: SupplierOut | null;
  query: string;
  onQueryChange: (query: string) => void;
  onSelect: (supplier: SupplierOut | null) => void;
}) {
  const [open, setOpen] = useState(false);
  const [options, setOptions] = useState<SupplierOut[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeIndex, setActiveIndex] = useState(0);
  const rootRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    function handleOutside(event: MouseEvent) {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, []);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    const timer = window.setTimeout(() => {
      const search = value && query === supplierLabel(value) ? "" : query.trim();
      fetchSuppliers(search, 50)
        .then((data) => {
          if (cancelled) return;
          setOptions(data.items);
          setActiveIndex(0);
        })
        .catch((err) => {
          if (cancelled) return;
          setOptions([]);
          setError(err instanceof Error ? err.message : "Не удалось загрузить поставщиков");
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    }, 160);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [open, query, value]);

  function choose(supplier: SupplierOut) {
    onSelect(supplier);
    onQueryChange(supplierLabel(supplier));
    setOpen(false);
    inputRef.current?.focus();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Escape") {
      setOpen(false);
      return;
    }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      if (!open) {
        setOpen(true);
        return;
      }
      setActiveIndex((index) => Math.min(options.length - 1, index + 1));
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveIndex((index) => Math.max(0, index - 1));
    } else if (event.key === "Enter" && open && options.length > 0) {
      event.preventDefault();
      choose(options[Math.min(activeIndex, options.length - 1)]);
    }
  }

  return (
    <div className="ps-supplier" ref={rootRef}>
      <div className="ps-supplier__control">
        <input
          ref={inputRef}
          id="ps-supplier"
          className="ps-input ps-supplier__input"
          value={query}
          autoComplete="off"
          spellCheck={false}
          role="combobox"
          aria-expanded={open}
          aria-controls="ps-supplier-listbox"
          aria-autocomplete="list"
          aria-label="Поставщик"
          onFocus={() => setOpen(true)}
          onClick={() => setOpen(true)}
          onChange={(event) => {
            const next = event.target.value;
            onQueryChange(next);
            if (value) onSelect(null);
            setOpen(true);
          }}
          onKeyDown={handleKeyDown}
        />
        <button
          type="button"
          className="ps-supplier__arrow"
          tabIndex={-1}
          aria-label="Открыть список поставщиков"
          onClick={() => {
            setOpen((current) => !current);
            inputRef.current?.focus();
          }}
        >
          <span className="ps-caret" aria-hidden="true" />
        </button>
      </div>
      {open && (
        <ul className="ps-supplier__list" id="ps-supplier-listbox" role="listbox">
          {loading && <li className="ps-supplier__hint">Загрузка…</li>}
          {!loading && error && (
            <li className="ps-supplier__hint ps-supplier__hint--error">{error}</li>
          )}
          {!loading && !error && options.length === 0 && (
            <li className="ps-supplier__hint">Ничего не найдено</li>
          )}
          {!loading &&
            !error &&
            options.map((supplier, index) => (
              <li
                key={supplier.id}
                role="option"
                aria-selected={value?.id === supplier.id}
                className={
                  "ps-supplier__option" +
                  (index === activeIndex ? " ps-supplier__option--active" : "") +
                  (value?.id === supplier.id ? " ps-supplier__option--selected" : "")
                }
                onMouseEnter={() => setActiveIndex(index)}
                onMouseDown={(event) => {
                  event.preventDefault();
                  choose(supplier);
                }}
              >
                <span className="ps-supplier__code">{supplier.code ?? ""}</span>
                <span className="ps-supplier__name">{supplier.name ?? ""}</span>
              </li>
            ))}
        </ul>
      )}
    </div>
  );
}
