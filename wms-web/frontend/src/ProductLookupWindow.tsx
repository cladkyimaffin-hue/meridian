import { useEffect, useMemo, useState } from "react";
import { fetchProducts, type ProductAttributeDictionary } from "./api";

// Малое окно «Товар - Поиск», которое открывает кнопка-бинокль рядом с полем
// «Товар» (эталон вендора, 2026-12-25): условия «Код» и «Владелец товара»,
// слева дерево атрибутов товара, справа таблица «Код / Описание», внизу
// «Отменить» и «OK». Окно не открывает вкладку рабочей области.

export interface ProductPick {
  code: string;
  description: string;
}

const LIST_LIMIT = 200;

export default function ProductLookupWindow({
  depositors,
  attributes,
  onChoose,
  onClose,
}: {
  depositors: Array<{ id: number; label: string }>;
  attributes: ProductAttributeDictionary[];
  onChoose: (row: ProductPick) => void;
  onClose: () => void;
}) {
  const [code, setCode] = useState("");
  const [depositorId, setDepositorId] = useState("");
  const [expanded, setExpanded] = useState<Record<number, boolean>>({});
  const [treeFilter, setTreeFilter] = useState<{ attributeId: number; value: string } | null>(null);
  const [items, setItems] = useState<Array<{ id: number; code: string; description: string }>>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);

  // Дерево: только атрибуты со значениями. В тестовой базе это ровно
  // «Тип размера», «Рост», «Размер», «Группа товара», «ABC», «ТИП ХРАНЕНИЯ».
  const tree = useMemo(() => attributes.filter((item) => item.options.length > 0), [attributes]);

  useEffect(() => {
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [onClose]);

  // Правая таблица показывает только результат условий: пока не выбрано
  // значение в левом дереве и не задан код или владелец, список пуст
  // (запрос: не показывать здесь полный список товаров, 2026-12-25).
  const hasCondition = Boolean(code.trim() || depositorId || treeFilter);

  // Список обновляется с задержкой: пока набирают код, лишние запросы не идут.
  useEffect(() => {
    if (!hasCondition) {
      setItems([]);
      setTotal(0);
      setLoading(false);
      setError(null);
      return;
    }
    let cancelled = false;
    const timer = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      fetchProducts(
        {
          code: code.trim() || undefined,
          depositor_id: depositorId ? Number(depositorId) : undefined,
          attributes: treeFilter
            ? [{ attribute_id: treeFilter.attributeId, value: treeFilter.value, include: true }]
            : undefined,
        },
        LIST_LIMIT,
        0,
      )
        .then((page) => {
          if (cancelled) return;
          setItems(
            page.items.map((row) => ({
              id: row.prd_id,
              code: row.primary_code ?? "",
              description: row.description ?? "",
            })),
          );
          setTotal(page.total);
        })
        .catch((err) => {
          if (cancelled) return;
          setItems([]);
          setTotal(0);
          setError(err instanceof Error ? err.message : "Не удалось загрузить список");
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    }, 300);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [code, depositorId, treeFilter, hasCondition]);

  const selected = items.find((row) => row.id === selectedId) ?? null;

  function choose(row: { code: string; description: string }) {
    onChoose({ code: row.code, description: row.description });
  }

  function toggle(attributeId: number) {
    setExpanded((current) => ({ ...current, [attributeId]: !current[attributeId] }));
  }

  // Повторный щелчок по значению снимает условие по атрибуту.
  function pickValue(attributeId: number, value: string) {
    setSelectedId(null);
    setTreeFilter((current) =>
      current && current.attributeId === attributeId && current.value === value
        ? null
        : { attributeId, value },
    );
  }

  return (
    <div className="plk-overlay">
      <section
        className="plk-window"
        role="dialog"
        aria-modal="true"
        aria-label="Товар - Поиск"
        onKeyDown={(event) => {
          if (event.key === "Enter" && selected) {
            event.preventDefault();
            choose(selected);
          }
        }}
      >
        <header className="plk-title">
          <span>Товар - Поиск</span>
          <button type="button" className="lk-title__close" aria-label="Закрыть окно" onClick={onClose}>
            ×
          </button>
        </header>

        <div className="plk-filters">
          <label className="plk-field">
            <span className="ps-label">Код</span>
            <input
              className="ps-input"
              value={code}
              maxLength={100}
              autoFocus
              onChange={(event) => setCode(event.target.value)}
            />
          </label>
          <label className="plk-field plk-field--grow">
            <span className="ps-label">Владелец товара</span>
            <select
              className="ps-input ps-select"
              value={depositorId}
              onChange={(event) => {
                setSelectedId(null);
                setDepositorId(event.target.value);
              }}
            >
              <option value=""></option>
              {depositors.map((option) => (
                <option key={option.id} value={String(option.id)}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="plk-body">
          <div className="plk-tree" role="tree" aria-label="Атрибуты товара">
            {tree.map((attribute) => (
              <div key={attribute.id}>
                <div
                  className="plk-tree__row"
                  role="treeitem"
                  aria-expanded={Boolean(expanded[attribute.id])}
                  tabIndex={0}
                  onClick={() => toggle(attribute.id)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      event.preventDefault();
                      toggle(attribute.id);
                    }
                  }}
                >
                  <span className="plk-tree__toggle">{expanded[attribute.id] ? "−" : "+"}</span>
                  <span className="plk-tree__label">{attribute.label}</span>
                  <span className="plk-tree__icon" aria-hidden="true">▣</span>
                </div>
                {expanded[attribute.id] &&
                  attribute.options.map((option) => {
                    const active =
                      treeFilter?.attributeId === attribute.id && treeFilter.value === option.value;
                    return (
                      <div
                        key={option.value}
                        className={`plk-tree__row plk-tree__row--child${active ? " plk-tree__row--active" : ""}`}
                        role="treeitem"
                        tabIndex={0}
                        title={option.label}
                        onClick={(event) => {
                          // Двойной щелчок не должен снимать только что
                          // выбранное условие (второй click идёт с detail=2).
                          if (event.detail > 1) return;
                          pickValue(attribute.id, option.value);
                        }}
                        onKeyDown={(event) => {
                          if (event.key === "Enter" || event.key === " ") {
                            event.preventDefault();
                            pickValue(attribute.id, option.value);
                          }
                        }}
                      >
                        {option.label}
                      </div>
                    );
                  })}
              </div>
            ))}
          </div>

          <div className="plk-grid-wrap">
            <table className="plk-grid">
              <colgroup>
                <col style={{ width: 140 }} />
                <col />
              </colgroup>
              <thead>
                <tr>
                  <th scope="col">Код</th>
                  <th scope="col">Описание</th>
                </tr>
              </thead>
              <tbody>
                {loading && (
                  <tr>
                    <td className="plk-msg" colSpan={2}>
                      Загрузка…
                    </td>
                  </tr>
                )}
                {!loading && error && (
                  <tr>
                    <td className="plk-msg" colSpan={2}>
                      {error}
                    </td>
                  </tr>
                )}
                {!loading && !error && items.length === 0 && (
                  <tr>
                    <td className="plk-msg" colSpan={2}>
                      {hasCondition
                        ? "Записей нет"
                        : "Выберите значение в левом списке или задайте код."}
                    </td>
                  </tr>
                )}
                {!loading &&
                  !error &&
                  items.map((row) => (
                    <tr
                      key={row.id}
                      className={row.id === selectedId ? "plk-grid__row--selected" : undefined}
                      onClick={() => setSelectedId(row.id)}
                      onDoubleClick={() => choose(row)}
                    >
                      <td>{row.code}</td>
                      <td>{row.description}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>

        {!loading && !error && total > items.length && (
          <div className="plk-hint">
            Показано {items.length} из {total}. Уточните условия поиска.
          </div>
        )}

        <div className="plk-actions">
          <button type="button" className="plk-button" onClick={onClose}>
            Отменить
          </button>
          <button
            type="button"
            className="plk-button plk-button--ok"
            disabled={!selected}
            onClick={() => {
              if (selected) choose(selected);
            }}
          >
            OK
          </button>
        </div>
      </section>
    </div>
  );
}
