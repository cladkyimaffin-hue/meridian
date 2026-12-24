import { useEffect, useState, type FormEvent } from "react";
import {
  deleteUnit,
  fetchUnitDictionaries,
  fetchUnitSearch,
  type SortDirection,
  type UnitDictionaries,
  type UnitFilters,
  type UnitSearchRow,
  type UnitSortKey,
} from "./api";
import { errorText, text } from "./CardFields";
import {
  DeleteIcon,
  EditIcon,
  ExitIcon,
  HelpIcon,
  NewIcon,
  PrintIcon,
  ResetIcon,
  SearchIcon,
} from "./ProductIcons";

// «Единица - Поиск» (020): справочник единиц измерения.
// Спецификация: docs/modules/02-unit.md.

interface Notice {
  tone: "info" | "warn" | "error";
  text: string;
}

const PAGE_SIZES = [25, 50, 100, 200];

const COLUMNS: { key: UnitSortKey; label: string; width: number }[] = [
  { key: "code", label: "Код", width: 110 },
  { key: "description", label: "Описание", width: 230 },
  { key: "short_description", label: "Краткое описание", width: 120 },
  { key: "type", label: "Тип", width: 160 },
  { key: "dimension", label: "Размеры", width: 130 },
  { key: "conversion", label: "Коэффициент", width: 110 },
  { key: "conv_exponent", label: "Степень 10", width: 90 },
  { key: "rounding", label: "Округление", width: 95 },
  { key: "is_base", label: "Базовая", width: 75 },
];

const EMPTY_FORM = { code: "", description: "", typeId: "", dimensionId: "" };

function cellText(row: UnitSearchRow, key: UnitSortKey): string {
  if (key === "is_base") return row.is_base ? "Да" : "";
  if (key === "unt_id") return String(row.id);
  return text(row[key as keyof UnitSearchRow] as string | number | null);
}

function unitLabel(row: UnitSearchRow): string {
  const parts = [row.code, row.description].filter(
    (part): part is string => Boolean(part && part.trim()),
  );
  return parts.join(" - ") || `#${row.id}`;
}

export default function UnitsScreen({
  active,
  onClose,
  onOpenUnit,
  onNewUnit,
}: {
  active: boolean;
  onClose: () => void;
  onOpenUnit: (row: UnitSearchRow) => void;
  onNewUnit: () => void;
}) {
  const [form, setForm] = useState({ ...EMPTY_FORM });
  const [quickSearch, setQuickSearch] = useState("");
  const [applied, setApplied] = useState<UnitFilters>({});
  const [limit, setLimit] = useState(50);
  const [offset, setOffset] = useState(0);
  const [sort, setSort] = useState<{ key: UnitSortKey; dir: SortDirection } | null>(null);
  const [items, setItems] = useState<UnitSearchRow[]>([]);
  const [total, setTotal] = useState(0);
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [dictionaries, setDictionaries] = useState<UnitDictionaries | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [dirty, setDirty] = useState(false);
  const [exitAsk, setExitAsk] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    fetchUnitDictionaries()
      .then((data) => {
        if (!cancelled) setDictionaries(data);
      })
      .catch((err) => {
        if (cancelled) return;
        setNotice({
          tone: "error",
          text: `Не удалось загрузить справочники: ${errorText(err, "ошибка сети")}.`,
        });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!active) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetchUnitSearch(applied, limit, offset, sort?.key, sort?.dir)
      .then((data) => {
        if (cancelled) return;
        setItems(data.items);
        setTotal(data.total);
      })
      .catch((err) => {
        if (cancelled) return;
        setItems([]);
        setTotal(0);
        setError(errorText(err, "Не удалось загрузить единицы измерения"));
      })
      .finally(() => {
        if (cancelled) return;
        setLoading(false);
        setLoaded(true);
      });
    return () => {
      cancelled = true;
    };
  }, [active, applied, limit, offset, sort, refreshKey]);

  const selectedUnit =
    selectedId === null ? null : items.find((item) => item.id === selectedId) ?? null;
  const pages = Math.max(1, Math.ceil(total / limit));
  const page = Math.floor(offset / limit) + 1;
  const canPrev = !loading && offset > 0;
  const canNext = !loading && offset + limit < total;
  const totalWidth = COLUMNS.reduce((sum, column) => sum + column.width, 0);

  function setField(key: keyof typeof EMPTY_FORM, value: string) {
    setForm((current) => ({ ...current, [key]: value }));
    setDirty(true);
  }

  function handleApply() {
    setNotice(null);
    setSelectedId(null);
    setOffset(0);
    setDirty(false);
    setApplied({
      q: quickSearch.trim() || undefined,
      code: form.code.trim() || undefined,
      description: form.description.trim() || undefined,
      type_id: form.typeId ? Number(form.typeId) : undefined,
      dimension_id: form.dimensionId ? Number(form.dimensionId) : undefined,
    });
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    handleApply();
  }

  function handleReset() {
    setForm({ ...EMPTY_FORM });
    setQuickSearch("");
    setSelectedId(null);
    setNotice(null);
    setOffset(0);
    setDirty(false);
    setApplied({});
  }

  function handlePageSize(value: number) {
    setSelectedId(null);
    setLimit(value);
    setOffset(0);
  }

  function goPrev() {
    if (!canPrev) return;
    setSelectedId(null);
    setOffset(Math.max(0, offset - limit));
  }

  function goNext() {
    if (!canNext) return;
    setSelectedId(null);
    setOffset(offset + limit);
  }

  function handleSort(key: UnitSortKey) {
    setSelectedId(null);
    setSort((current) =>
      current?.key === key
        ? { key, dir: current.dir === "asc" ? "desc" : "asc" }
        : { key, dir: "asc" },
    );
    setOffset(0);
  }

  async function handleDeleteSelected() {
    if (!selectedUnit) {
      setNotice({ tone: "warn", text: "«Удалить»: сначала выберите строку в таблице результатов." });
      return;
    }
    if (!window.confirm(`Удалить единицу «${unitLabel(selectedUnit)}»?`)) return;
    try {
      await deleteUnit(selectedUnit.id);
      setNotice({ tone: "info", text: `Единица «${unitLabel(selectedUnit)}» удалена.` });
      setSelectedId(null);
      setRefreshKey((key) => key + 1);
    } catch (err) {
      setNotice({ tone: "error", text: errorText(err, "Не удалось удалить единицу") });
    }
  }

  function requestExit() {
    if (dirty) {
      setExitAsk(true);
      return;
    }
    onClose();
  }

  return (
    <section className="product-search" aria-label="Единица - Поиск">
      <div className="ps-toolbar" role="toolbar" aria-label="Команды экрана Единица - Поиск">
        <button
          type="button"
          className="ps-tool"
          title="Выполнить поиск по заданным условиям"
          onClick={handleApply}
        >
          <SearchIcon />
          <span>Поиск</span>
          <span className="ps-caret" aria-hidden="true" />
        </button>
        <button
          type="button"
          className="ps-tool"
          title="Очистить условия и обновить список"
          onClick={handleReset}
        >
          <ResetIcon />
          <span>Сброс</span>
        </button>
        <button type="button" className="ps-tool" onClick={onNewUnit}>
          <NewIcon />
          <span>Новый</span>
        </button>
        <button
          type="button"
          className="ps-tool"
          onClick={() => {
            if (selectedUnit) onOpenUnit(selectedUnit);
            else
              setNotice({
                tone: "warn",
                text: "«Изменить»: сначала выберите строку в таблице результатов.",
              });
          }}
        >
          <EditIcon />
          <span>Изменить</span>
        </button>
        <button type="button" className="ps-tool" onClick={handleDeleteSelected}>
          <DeleteIcon />
          <span>Удалить</span>
        </button>
        <button
          type="button"
          className="ps-tool"
          onClick={() =>
            setNotice({
              tone: "info",
              text: "«Печать»: печать списка единиц в разработке; данные не изменяются.",
            })
          }
        >
          <PrintIcon />
          <span>Печать</span>
        </button>
        <button
          type="button"
          className="ps-tool"
          onClick={() =>
            setNotice({
              tone: "info",
              text: "Справка: задайте условия на вкладке «Общие сведения» и нажмите «Поиск». Двойной щелчок по строке открывает карточку единицы.",
            })
          }
        >
          <HelpIcon />
          <span>Помощь</span>
        </button>
        <button type="button" className="ps-tool" onClick={requestExit}>
          <ExitIcon />
          <span>Выход</span>
        </button>
        <div className="ps-toolbar__spacer" />
        <input
          className="ps-quick"
          aria-label="Быстрый поиск по коду или описанию"
          title="Быстрый поиск по коду или описанию (Enter)"
          value={quickSearch}
          maxLength={100}
          onChange={(event) => {
            setQuickSearch(event.target.value);
            setDirty(true);
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              handleApply();
            } else if (event.key === "Escape") {
              setQuickSearch("");
            }
          }}
        />
        <button
          type="button"
          className="ps-nav"
          title="Предыдущая страница"
          aria-label="Предыдущая страница"
          disabled={!canPrev}
          onClick={goPrev}
        >
          ◀
        </button>
        <button
          type="button"
          className="ps-nav"
          title="Следующая страница"
          aria-label="Следующая страница"
          disabled={!canNext}
          onClick={goNext}
        >
          ▶
        </button>
      </div>

      <div className="ps-tabs-row">
        <div className="ps-filter-tabs" role="tablist" aria-label="Условия поиска">
          <button
            type="button"
            role="tab"
            aria-selected={true}
            className="ps-filter-tab ps-filter-tab--active"
          >
            Общие сведения
          </button>
        </div>
      </div>

      {notice && (
        <div className={`ps-notice ps-notice--${notice.tone}`} role="status">
          <span className="ps-notice__text">{notice.text}</span>
          <button
            type="button"
            className="ps-notice__close"
            aria-label="Скрыть сообщение"
            onClick={() => setNotice(null)}
          >
            ×
          </button>
        </div>
      )}

      <div className="ps-filter-panel" role="tabpanel" aria-label="Общие сведения">
        <form className="ps-form ps-form--general" onSubmit={handleSubmit} noValidate autoComplete="off">
          <div className="ps-row ps-row--two">
            <div className="ps-field ps-field--216">
              <label className="ps-label" htmlFor="us-code">
                Код
              </label>
              <input
                id="us-code"
                className="ps-input"
                value={form.code}
                maxLength={50}
                onChange={(event) => setField("code", event.target.value)}
              />
            </div>
            <div className="ps-field ps-field--216">
              <label className="ps-label" htmlFor="us-description">
                Описание
              </label>
              <input
                id="us-description"
                className="ps-input"
                value={form.description}
                maxLength={100}
                onChange={(event) => setField("description", event.target.value)}
              />
            </div>
          </div>
          <div className="ps-row ps-row--two">
            <div className="ps-field ps-field--216">
              <label className="ps-label" htmlFor="us-type">
                Тип
              </label>
              <select
                id="us-type"
                className="ps-input ps-select"
                value={form.typeId}
                onChange={(event) => setField("typeId", event.target.value)}
              >
                <option value=""></option>
                {(dictionaries?.unit_types ?? []).map((option) => (
                  <option key={option.id} value={String(option.id)}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="ps-field ps-field--216">
              <label className="ps-label" htmlFor="us-dimension">
                Размеры
              </label>
              <select
                id="us-dimension"
                className="ps-input ps-select"
                value={form.dimensionId}
                onChange={(event) => setField("dimensionId", event.target.value)}
              >
                <option value=""></option>
                {(dictionaries?.dimensions ?? []).map((option) => (
                  <option key={option.id} value={String(option.id)}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </form>
      </div>

      <div className="ps-table-area">
        <div
          className={`ps-grid-wrap${loading ? " ps-grid-wrap--loading" : ""}`}
          aria-busy={loading}
        >
          <table
            className="ps-grid"
            style={{ width: `max(100%, ${totalWidth}px)` }}
            aria-label="Результаты поиска единиц измерения"
          >
            <colgroup>
              {COLUMNS.map((column) => (
                <col key={column.key} style={{ width: `${column.width}px` }} />
              ))}
            </colgroup>
            <thead>
              <tr>
                {COLUMNS.map((column) => {
                  const sorted = sort?.key === column.key ? sort.dir : null;
                  return (
                    <th
                      key={column.key}
                      scope="col"
                      title={column.label}
                      aria-sort={sorted === "asc" ? "ascending" : sorted === "desc" ? "descending" : "none"}
                    >
                      <button
                        type="button"
                        className={`ps-grid__sort${sorted ? " ps-grid__sort--active" : ""}`}
                        title={`Сортировать по столбцу «${column.label}»`}
                        onClick={() => handleSort(column.key)}
                      >
                        <span className="ps-grid__th">{column.label}</span>
                        <span className="ps-grid__arrow" aria-hidden="true">
                          {sorted === "asc" ? "▲" : sorted === "desc" ? "▼" : ""}
                        </span>
                      </button>
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody>
              {loading && !loaded && (
                <tr className="ps-grid__message-row">
                  <td className="ps-grid__message" colSpan={COLUMNS.length}>
                    Загрузка…
                  </td>
                </tr>
              )}
              {error && (
                <tr className="ps-grid__message-row">
                  <td className="ps-grid__message ps-grid__message--error" colSpan={COLUMNS.length}>
                    {error}
                  </td>
                </tr>
              )}
              {!error && loaded && !loading && items.length === 0 && (
                <tr className="ps-grid__message-row">
                  <td className="ps-grid__message" colSpan={COLUMNS.length}>
                    Ничего не найдено
                  </td>
                </tr>
              )}
              {items.map((row) => {
                const selected = row.id === selectedId;
                return (
                  <tr
                    key={row.id}
                    className={`ps-grid__row${selected ? " ps-grid__row--selected" : ""}`}
                    aria-selected={selected}
                    title="Двойной щелчок — открыть карточку единицы"
                    onMouseDown={(event) => {
                      if (event.button === 0) setSelectedId(row.id);
                    }}
                    onDoubleClick={() => onOpenUnit(row)}
                  >
                    {COLUMNS.map((column) => {
                      const value = cellText(row, column.key);
                      return (
                        <td key={column.key} title={value || undefined}>
                          {value}
                        </td>
                      );
                    })}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="ps-pager">
          <span>Всего: {total}</span>
          <span>
            Стр. {page} из {pages}
          </span>
          <span className="ps-pager__spacer" />
          <label className="ps-pager__label">
            На странице:
            <select
              className="ps-pager__select"
              value={limit}
              aria-label="Число строк на странице"
              onChange={(event) => handlePageSize(Number(event.target.value))}
            >
              {PAGE_SIZES.map((size) => (
                <option key={size} value={size}>
                  {size}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      {exitAsk && (
        <div className="ps-modal">
          <div
            className="ps-modal__dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="us-exit-title"
          >
            <div className="ps-modal__title" id="us-exit-title">
              Выйти без сохранения?
            </div>
            <p className="ps-modal__text">
              Условия поиска изменены. Если выйти, они не будут применены.
            </p>
            <div className="ps-modal__actions">
              <button
                type="button"
                className="ps-modal__button ps-modal__button--yes"
                onClick={() => {
                  setExitAsk(false);
                  setDirty(false);
                  onClose();
                }}
              >
                Да
              </button>
              <button
                type="button"
                className="ps-modal__button"
                autoFocus
                onClick={() => setExitAsk(false)}
              >
                Нет
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}