import { useEffect, useMemo, useState } from "react";
import {
  fetchProducts,
  type AttributeListOption,
  type ProductAttributeDictionary,
} from "./api";

// Малое окно «Товар - Поиск», которое открывает кнопка-бинокль рядом с полем
// «Товар» (эталон вендора, 2026-12-25): условия «Код» и «Владелец товара»,
// слева дерево атрибутов товара, справа таблица «Код / Описание», внизу
// «Отменить» и «OK». Окно не открывает вкладку рабочей области.
//
// Дерево двухуровневое, как в эталоне (2026-12-26): значение атрибута может
// иметь родителя (LV_ProductAttributeList.pal_ParentListID). Размеры вложены
// под значения «Типа размера», отдельной ветки «Размер» нет.

export interface ProductPick {
  code: string;
  description: string;
}

const LIST_LIMIT = 200;

interface TreeFilter {
  attributeId: number;
  value: string;
  // Условие-родитель: при выборе размера ставим ещё и тип размера.
  chain: Array<{ attributeId: number; value: string }>;
}

interface ChildNode {
  attributeId: number;
  option: AttributeListOption;
}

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
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});
  const [treeFilter, setTreeFilter] = useState<TreeFilter | null>(null);
  const [items, setItems] = useState<Array<{ id: number; code: string; description: string }>>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);

  // Дерево: атрибуты со значениями. Значения без родителя — верхний уровень,
  // значения с родителем — вложенный, под значением родительского атрибута.
  // Атрибут, у которого все значения вложены, отдельной веткой не показываем.
  const tree = useMemo(() => {
    const children = new Map<string, ChildNode[]>();
    for (const attribute of attributes) {
      for (const option of attribute.options) {
        if (option.parent_attribute_id == null || !option.parent_value) continue;
        const key = `${option.parent_attribute_id}:${option.parent_value}`;
        const bucket = children.get(key);
        const node = { attributeId: attribute.id, option };
        if (bucket) bucket.push(node);
        else children.set(key, [node]);
      }
    }
    return attributes
      .map((attribute) => ({
        id: attribute.id,
        label: attribute.label,
        values: attribute.options
          .filter((option) => option.parent_attribute_id == null || !option.parent_value)
          .map((option) => ({
            option,
            children: children.get(`${attribute.id}:${option.value}`) ?? [],
          })),
      }))
      .filter((attribute) => attribute.values.length > 0);
  }, [attributes]);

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
            ? [
                ...treeFilter.chain.map((row) => ({
                  attribute_id: row.attributeId,
                  value: row.value,
                  include: true,
                })),
                {
                  attribute_id: treeFilter.attributeId,
                  value: treeFilter.value,
                  include: true,
                },
              ]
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

  function toggle(key: string) {
    setExpanded((current) => ({ ...current, [key]: !current[key] }));
  }

  // Повторный щелчок по значению снимает условие по атрибуту.
  function pickValue(
    attributeId: number,
    value: string,
    chain: TreeFilter["chain"] = [],
  ) {
    setSelectedId(null);
    setTreeFilter((current) =>
      current && current.attributeId === attributeId && current.value === value
        ? null
        : { attributeId, value, chain },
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
            {tree.map((attribute) => {
              const attrKey = `attr-${attribute.id}`;
              return (
                <div key={attribute.id}>
                  <div
                    className="plk-tree__row"
                    role="treeitem"
                    aria-expanded={Boolean(expanded[attrKey])}
                    tabIndex={0}
                    onClick={() => toggle(attrKey)}
                    onKeyDown={(event) => {
                      if (event.key === "Enter" || event.key === " ") {
                        event.preventDefault();
                        toggle(attrKey);
                      }
                    }}
                  >
                    <span className="plk-tree__toggle">{expanded[attrKey] ? "−" : "+"}</span>
                    <span className="plk-tree__label">{attribute.label}</span>
                    <span className="plk-tree__icon" aria-hidden="true">▣</span>
                  </div>
                  {expanded[attrKey] &&
                    attribute.values.map(({ option, children }) => {
                      const active =
                        treeFilter?.attributeId === attribute.id &&
                        treeFilter.value === option.value;
                      const valueKey = `value-${attribute.id}:${option.value}`;
                      return (
                        <div key={option.value}>
                          <div
                            className={`plk-tree__row plk-tree__row--child${
                              active ? " plk-tree__row--active" : ""
                            }`}
                            role="treeitem"
                            aria-expanded={children.length > 0 ? Boolean(expanded[valueKey]) : undefined}
                            tabIndex={0}
                            title={option.label}
                            onClick={(event) => {
                              // Двойной щелчок не должен снимать только что
                              // выбранное условие (второй click идёт с detail=2).
                              if (event.detail > 1) return;
                              if (children.length > 0) {
                                toggle(valueKey);
                                return;
                              }
                              pickValue(attribute.id, option.value);
                            }}
                            onKeyDown={(event) => {
                              if (event.key === "Enter" || event.key === " ") {
                                event.preventDefault();
                                if (children.length > 0) toggle(valueKey);
                                else pickValue(attribute.id, option.value);
                              }
                            }}
                          >
                            <span className="plk-tree__toggle">
                              {children.length > 0 ? (expanded[valueKey] ? "−" : "+") : ""}
                            </span>
                            <span className="plk-tree__label">{option.label}</span>
                          </div>
                          {children.length > 0 &&
                            expanded[valueKey] &&
                            children.map((child) => {
                              const childActive =
                                treeFilter?.attributeId === child.attributeId &&
                                treeFilter.value === child.option.value;
                              return (
                                <div
                                  key={`${child.attributeId}:${child.option.value}`}
                                  className={`plk-tree__row plk-tree__row--sub${
                                    childActive ? " plk-tree__row--active" : ""
                                  }`}
                                  role="treeitem"
                                  tabIndex={0}
                                  title={child.option.label}
                                  onClick={(event) => {
                                    if (event.detail > 1) return;
                                    // Размер выбираем вместе с его типом размера.
                                    pickValue(child.attributeId, child.option.value, [
                                      { attributeId: attribute.id, value: option.value },
                                    ]);
                                  }}
                                  onKeyDown={(event) => {
                                    if (event.key === "Enter" || event.key === " ") {
                                      event.preventDefault();
                                      pickValue(child.attributeId, child.option.value, [
                                        { attributeId: attribute.id, value: option.value },
                                      ]);
                                    }
                                  }}
                                >
                                  {child.option.label}
                                </div>
                              );
                            })}
                        </div>
                      );
                    })}
                </div>
              );
            })}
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
