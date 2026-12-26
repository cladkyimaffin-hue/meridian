import {
  useEffect,
  useRef,
  useState,
  type KeyboardEvent as ReactKeyboardEvent,
  type ReactNode,
} from "react";
import {
  BinocularsIcon,
  DeleteIcon,
  EditIcon,
  ExitIcon,
  HelpIcon,
  NewIcon,
  PrintIcon,
  ResetIcon,
  SearchIcon,
} from "./ProductIcons";
import { useAutoDismiss } from "./Toasts";

// Окно подбора записи из справочника по образцу серверного клиента:
// «Владельцы товара - Поиск», «Поставщики - Поиск», «Единица - Поиск»,
// «Товар - Поиск». Слева — поля условий, ниже — таблица и строки
// «Всего / Стр. … из …». Двойной щелчок по строке возвращает запись в поле
// формы, из которой окно открыли. Окно только читает данные.

export interface LookupColumn {
  key: string;
  label: string;
  width: number;
  title?: string;
}

export interface LookupField {
  key: string;
  label: string;
  width?: number;
  /** Если заданы значения — поле выводится списком, а не строкой ввода. */
  options?: Array<{ value: string; label: string }>;
  /** Подпись синей ссылкой, как у поля-связки в серверном клиенте. */
  labelLink?: boolean;
  /** Номер ряда условий (раздел «Общие сведения» в окне подбора): поля
   * одного ряда стоят в одной строке, следующий ряд — ниже. */
  row?: number;
}

export interface LookupRecord {
  id: number;
  [key: string]: string | number | null | undefined;
}

/** Элемент списка выбора атрибута в колонке «Код» вкладки «Атрибуты»
 * (режим "tabs"). */
export interface LookupAttributeOption {
  value: string;
  label: string;
  code: string | null;
}

/** Карандаш в колонке-маркере строки атрибута, которую сейчас правят. */
function PencilMark() {
  return (
    <svg
      className="ps-icon lk-attr__pencil"
      width="11"
      height="11"
      viewBox="0 0 12 12"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M2 9.5L2.5 7.5 8 2 10 4 4.5 9.5Z" fill="#F4C542" stroke="#8B6508" strokeWidth="0.9" strokeLinejoin="round" />
      <path d="M7.2 2.8L9.2 4.8" stroke="#8B6508" strokeWidth="0.9" />
    </svg>
  );
}

export interface LookupPage {
  items: LookupRecord[];
  total: number;
}

const PAGE_SIZE = 50;

export default function LookupDialog({
  title,
  fields = [],
  columns,
  load,
  loadAttributes,
  loadAttributeOptions,
  loadAttributeCodes,
  onChoose,
  onClose,
  onNew,
  onEdit,
  extraFilter,
  inTab = false,
  sections = "card",
  reloadEvent,
}: {
  title: string;
  fields?: LookupField[];
  columns: LookupColumn[];
  load: (params: Record<string, string>, limit: number, offset: number) => Promise<LookupPage>;
  /** Вкладка «Атрибуты» (режим "tabs"): атрибуты выбранной записи. */
  loadAttributes?: (id: number) => Promise<LookupRecord[]>;
  /** Вкладка «Атрибуты» (режим "tabs"): словарь атрибутов для списка
   * «Название атрибута»; нужен и без выбранной строки. */
  loadAttributeOptions?: () => Promise<LookupAttributeOption[]>;
  /** Вкладка «Атрибуты» (режим "tabs"): коды выбранного атрибута для списка
   * «Код» (LV_SupplierAttributeList; в тестовой базе пуст — как в серверном
   * клиенте). */
  loadAttributeCodes?: (attributeId: string) => Promise<LookupAttributeOption[]>;
  onChoose: (row: LookupRecord) => void;
  onClose: () => void;
  /** «Новый» открывает карточку записи, если задано. */
  onNew?: () => void;
  /** «Изменить» открывает карточку выбранной записи, если задано. */
  onEdit?: (row: LookupRecord) => void;
  /** Имя события window, после которого перечитать текущую страницу списка. */
  reloadEvent?: string;
  extraFilter?: ReactNode;
  /** Окно открыто вкладкой рабочей области, а не поверх таблицы. */
  inTab?: boolean;
  /** Разделы окна: "card" — вкладки «Общие сведения»/«Атрибуты» и карточка
   * выбранной записи; "filters" — только условия поиска под заголовком
   * «Общие сведения» (окно «Единица - Поиск» в серверном клиенте); "none" —
   * без полей условий и разделов, сразу панель команд и таблица (окно
   * «Владельцы товара - Поиск» в серверном клиенте); "tabs" — условия поиска
   * внутри вкладки «Общие сведения», во вкладке «Атрибуты» таблица атрибутов
   * выбранной записи, таблица — ниже в обеих вкладках (окно «Поставщики -
   * Поиск» в серверном клиенте). */
  sections?: "card" | "filters" | "none" | "tabs";
}) {
  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(fields.map((field) => [field.key, ""])),
  );
  const [applied, setApplied] = useState<Record<string, string>>({});
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState<LookupRecord[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  useAutoDismiss(notice, () => setNotice(null));
  // Разделы окна подбора: «Общие сведения» с полями записи и «Атрибуты».
  const [view, setView] = useState<"general" | "attributes">("general");
  const [attributesLoading, setAttributesLoading] = useState(false);
  const [attrOptions, setAttrOptions] = useState<LookupAttributeOption[]>([]);
  // Коды «Код» по выбранному атрибуту: ключ — attributeId.
  const [attrCodes, setAttrCodes] = useState<Record<string, LookupAttributeOption[]>>({});
  // Строка, которую сейчас правят (в колонке-маркере — карандаш).
  const [activeAttrRow, setActiveAttrRow] = useState<string | null>(null);
  // Строки вкладки «Атрибуты»: значения выбранной записи и добавленные
  // строки; правки только локальные — окно подбора не сохраняет изменения.
  const [attrRows, setAttrRows] = useState<
    Array<{ key: string; attributeId: string; code: string; value: string }>
  >([]);
  const attrKeyRef = useRef(0);

  useEffect(() => {
    if (!reloadEvent) return;
    const handleReload = () => setReloadKey((key) => key + 1);
    window.addEventListener(reloadEvent, handleReload);
    return () => window.removeEventListener(reloadEvent, handleReload);
  }, [reloadEvent]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    load(applied, PAGE_SIZE, offset)
      .then((page) => {
        if (cancelled) return;
        setItems(page.items);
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
    return () => {
      cancelled = true;
    };
  }, [applied, offset, load, reloadKey]);

  useEffect(() => {
    if (inTab) return;
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [onClose, inTab]);

  // Вкладка «Атрибуты» (режим "tabs"): словарь атрибутов для списка
  // в колонке «Код» — загружается один раз при открытии вкладки,
  // не зависит от выбранной строки.
  useEffect(() => {
    if (view !== "attributes" || !loadAttributeOptions) return;
    let cancelled = false;
    loadAttributeOptions()
      .then((options) => {
        if (!cancelled) setAttrOptions(options);
      })
      .catch(() => {
        if (!cancelled) setAttrOptions([]);
      });
    return () => {
      cancelled = true;
    };
  }, [view, loadAttributeOptions]);

  // Вкладка «Атрибуты» (режим "tabs"): значения атрибутов выбранной строки;
  // без выбранной строки строк нет — добавление по строке «*».
  useEffect(() => {
    if (view !== "attributes" || !loadAttributes || selectedId === null) {
      setAttrRows([]);
      setActiveAttrRow(null);
      return;
    }
    let cancelled = false;
    setAttributesLoading(true);
    loadAttributes(selectedId)
      .then((rows) => {
        if (cancelled) return;
        const mapped = rows.map((attr) => ({
          key: `attr-${attr.id}`,
          attributeId:
            attr.attribute_id === null || attr.attribute_id === undefined
              ? ""
              : String(attr.attribute_id),
          // «Код» — категория атрибута из LV_SupplierAttributeList, её в
          // записях значений нет (в тестовой базе список пуст).
          code: "",
          value: attr.value === null || attr.value === undefined ? "" : String(attr.value),
        }));
        setAttrRows(mapped);
        setActiveAttrRow(mapped[0]?.key ?? null);
      })
      .catch(() => {
        if (!cancelled) {
          setAttrRows([]);
          setActiveAttrRow(null);
        }
      })
      .finally(() => {
        if (!cancelled) setAttributesLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [view, selectedId, loadAttributes]);

  // Вкладка «Атрибуты» (режим "tabs"): коды «Код» для атрибутов строк,
  // которых ещё нет в кэше (в тестовой базе списки пустые — как в оригинале).
  useEffect(() => {
    if (view !== "attributes" || !loadAttributeCodes) return;
    const missing = new Set<string>();
    for (const row of attrRows) {
      if (row.attributeId !== "" && !(row.attributeId in attrCodes)) {
        missing.add(row.attributeId);
      }
    }
    if (missing.size === 0) return;
    let cancelled = false;
    Promise.all(
      [...missing].map((id) =>
        loadAttributeCodes(id)
          .then((codes) => [id, codes] as const)
          .catch(() => [id, [] as LookupAttributeOption[]] as const),
      ),
    ).then((pairs) => {
      if (cancelled) return;
      setAttrCodes((prev) => {
        const next = { ...prev };
        for (const [id, codes] of pairs) next[id] = codes;
        return next;
      });
    });
    return () => {
      cancelled = true;
    };
  }, [view, attrRows, attrCodes, loadAttributeCodes]);

  function updateAttrRow(key: string, patch: Partial<{ attributeId: string; code: string; value: string }>) {
    setAttrRows((rows) => rows.map((row) => (row.key === key ? { ...row, ...patch } : row)));
  }

  // Строка «*» внизу таблицы добавляет новую строку атрибута (как в
  // серверном клиенте); добавленные строки живут только до смены выбора.
  function addAttrRow() {
    attrKeyRef.current += 1;
    const key = `attr-new-${attrKeyRef.current}`;
    setAttrRows((rows) => [
      ...rows,
      { key, attributeId: "", code: "", value: "" },
    ]);
    setActiveAttrRow(key);
  }

  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const page = Math.floor(offset / PAGE_SIZE) + 1;
  const selected = items.find((row) => row.id === selectedId) ?? null;
  const totalWidth = columns.reduce((sum, column) => sum + column.width, 0);

  const renderField = (field: LookupField) => (
    <label key={field.key} className="lk-field" style={{ width: field.width ?? 216 }}>
      <span className={`ps-label${field.labelLink ? " ps-label--link" : ""}`}>{field.label}</span>
      {field.options ? (
        <select
          className="ps-input ps-select"
          value={values[field.key] ?? ""}
          onChange={(event) =>
            setValues((current) => ({ ...current, [field.key]: event.target.value }))
          }
        >
          <option value=""></option>
          {field.options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      ) : (
        <input
          className="ps-input"
          value={values[field.key] ?? ""}
          maxLength={100}
          onChange={(event) =>
            setValues((current) => ({ ...current, [field.key]: event.target.value }))
          }
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              apply();
            }
          }}
        />
      )}
    </label>
  );

  // В разделе «Общие сведения» поля с одинаковым row стоят в одной строке,
  // следующий ряд переносится ниже (в серверном клиенте два ряда: Код +
  // Описание, Тип + Размеры).
  const fieldRows: ReactNode[] = [];
  let currentRow: LookupField[] = [];
  let lastRow = fields[0]?.row;
  for (const field of fields) {
    if (field.row !== undefined && currentRow.length > 0 && field.row !== lastRow) {
      fieldRows.push(
        <div className="lk-filters__row" key={fieldRows.length}>
          {currentRow.map(renderField)}
        </div>,
      );
      currentRow = [];
    }
    currentRow.push(field);
    if (field.row !== undefined) lastRow = field.row;
  }
  if (currentRow.length > 0) {
    fieldRows.push(
      <div className="lk-filters__row" key={fieldRows.length}>
        {currentRow.map(renderField)}
      </div>,
    );
  }

  const filterFields = (
    <div className="lk-filters">
      {fieldRows}
      {extraFilter}
    </div>
  );

  function apply() {
    const next: Record<string, string> = {};
    for (const field of fields) {
      const text = (values[field.key] ?? "").trim();
      if (text) next[field.key] = text;
    }
    setSelectedId(null);
    setOffset(0);
    setNotice(null);
    setApplied(next);
  }

  function reset() {
    setValues(Object.fromEntries(fields.map((field) => [field.key, ""])));
    setSelectedId(null);
    setOffset(0);
    setNotice(null);
    setApplied({});
  }

  function choose() {
    if (selected) onChoose(selected);
  }

  function stub(action: string) {
    if (action === "help") {
      setNotice("Справка: задайте условия и нажмите «Поиск». Двойной щелчок по строке выбирает запись.");
    } else {
      setNotice(`«${action}»: в окне подбора пока не реализовано. Записи справочника редактируются в его окне из главного меню.`);
    }
  }

  return (
    <div className={inTab ? "lk-tab" : "lk-overlay"}>
      <section
        className="lk-window"
        role={inTab ? "region" : "dialog"}
        aria-modal={inTab ? undefined : true}
        aria-label={title}
        onKeyDown={(event) => {
          if (event.key === "Enter" && selected) {
            event.preventDefault();
            choose();
          }
        }}
      >
        {!inTab && (
          <header className="lk-title">
            <span className="lk-title__text">{title}</span>
            <button type="button" className="lk-title__close" aria-label="Закрыть окно" onClick={onClose}>
              ×
            </button>
          </header>
        )}

        <div className="lk-toolbar" role="toolbar" aria-label={`Команды окна ${title}`}>
          <button type="button" className="ps-tool" title="Выполнить поиск" onClick={apply}>
            <SearchIcon />
            <span>Поиск</span>
          </button>
          {fields.length > 0 && (
            <button type="button" className="ps-tool" title="Очистить условия" onClick={reset}>
              <ResetIcon />
              <span>Сброс</span>
            </button>
          )}
          <button
            type="button"
            className="ps-tool"
            onClick={() => (onNew ? onNew() : stub("Новый"))}
          >
            <NewIcon />
            <span>Новый</span>
          </button>
          <button
            type="button"
            className="ps-tool"
            onClick={() => {
              if (!onEdit) {
                stub("Изменить");
                return;
              }
              if (selected) onEdit(selected);
              else setNotice("Выберите запись в таблице.");
            }}
          >
            <EditIcon />
            <span>Изменить</span>
          </button>
          <button type="button" className="ps-tool" onClick={() => stub("Удалить")}>
            <DeleteIcon />
            <span>Удалить</span>
          </button>
          <button type="button" className="ps-tool" onClick={() => stub("Печать")}>
            <PrintIcon />
            <span>Печать</span>
          </button>
          <button type="button" className="ps-tool" onClick={() => stub("help")}>
            <HelpIcon />
            <span>Помощь</span>
          </button>
          <button type="button" className="ps-tool" onClick={onClose}>
            <ExitIcon />
            <span>Выход</span>
          </button>
        </div>

        {sections === "none" ? null : sections === "filters" ? (
          <div className="lk-page">
            <div className="lk-views" role="tablist" aria-label="Разделы окна">
              <span className="ps-filter-tab ps-filter-tab--active" role="tab" aria-selected="true">
                Общие сведения
              </span>
            </div>
            {filterFields}
          </div>
        ) : sections === "tabs" ? (
          <div className="lk-page">
            <div className="lk-views" role="tablist" aria-label="Разделы окна">
              <button
                type="button"
                role="tab"
                aria-selected={view === "general"}
                className={`ps-filter-tab${view === "general" ? " ps-filter-tab--active" : ""}`}
                onClick={() => setView("general")}
              >
                Общие сведения
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={view === "attributes"}
                className={`ps-filter-tab${view === "attributes" ? " ps-filter-tab--active" : ""}`}
                onClick={() => setView("attributes")}
              >
                Атрибуты
              </button>
            </div>
            {view === "general" ? (
              filterFields
            ) : (
              <div className="lk-attr">
                <table className="ps-grid lk-grid lk-attr__grid" style={{ width: "max(100%, 800px)" }}>
                  <colgroup>
                    <col style={{ width: 26 }} />
                    <col style={{ width: 300 }} />
                    <col style={{ width: 140 }} />
                    <col style={{ width: 330 }} />
                  </colgroup>
                  <thead>
                    <tr>
                      <th scope="col" />
                      <th scope="col">Название атрибута</th>
                      <th scope="col">Код</th>
                      <th scope="col">Значение</th>
                    </tr>
                  </thead>
                  <tbody>
                    {attributesLoading && (
                      <tr className="ps-grid__message-row">
                        <td className="ps-grid__message" colSpan={4}>
                          Загрузка…
                        </td>
                      </tr>
                    )}
                    {!attributesLoading &&
                      attrRows.map((row) => {
                        const valueRequired = row.attributeId !== "" && row.value.trim() === "";
                        const codes = row.attributeId !== "" ? attrCodes[row.attributeId] ?? [] : [];
                        return (
                          <tr key={row.key} className="ps-grid__row">
                            <td className="lk-attr__mark">
                              {activeAttrRow === row.key && <PencilMark />}
                            </td>
                            <td>
                              {/* Как в руководстве (глава «Товар - Поиск», вкладка
                                  «Атрибуты»): нужный атрибут выбирается из списка
                                  в колонке «Название атрибута». */}
                              <select
                                className="ps-input ps-select lk-attr__select"
                                value={row.attributeId}
                                aria-label="Название атрибута"
                                title="Выбрать атрибут строки"
                                onFocus={() => setActiveAttrRow(row.key)}
                                onChange={(event) => {
                                  updateAttrRow(row.key, {
                                    attributeId: event.target.value,
                                    code: "",
                                  });
                                }}
                              >
                                <option value="" />
                                {attrOptions.map((opt) => (
                                  <option key={opt.value} value={opt.value}>
                                    {opt.label}
                                  </option>
                                ))}
                              </select>
                            </td>
                            <td>
                              {/* «Код» — категория (код) выбранного атрибута из
                                  LV_SupplierAttributeList; в тестовой базе пусто,
                                  как в серверном клиенте. */}
                              <select
                                className="ps-input ps-select lk-attr__select"
                                value={row.code}
                                aria-label="Код"
                                title="Выбрать код атрибута"
                                disabled={row.attributeId === ""}
                                onFocus={() => setActiveAttrRow(row.key)}
                                onChange={(event) =>
                                  updateAttrRow(row.key, { code: event.target.value })
                                }
                              >
                                <option value="" />
                                {codes.map((opt) => (
                                  <option key={opt.value} value={opt.value}>
                                    {opt.label}
                                  </option>
                                ))}
                              </select>
                            </td>
                            <td>
                              <div className="lk-attr__value">
                                {valueRequired && (
                                  <span
                                    className="lk-attr__req"
                                    role="img"
                                    aria-label="Обязательное значение"
                                    title="Обязательное значение"
                                  >
                                    !
                                  </span>
                                )}
                                <input
                                  className="ps-input lk-attr__input"
                                  value={row.value}
                                  aria-label="Значение"
                                  onFocus={() => setActiveAttrRow(row.key)}
                                  onChange={(event) =>
                                    updateAttrRow(row.key, { value: event.target.value })
                                  }
                                />
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    {!attributesLoading && (
                      <tr
                        className="ps-grid__row lk-attr__add"
                        role="button"
                        tabIndex={0}
                        title="Добавить строку атрибута"
                        aria-label="Добавить строку атрибута"
                        onClick={addAttrRow}
                        onKeyDown={(event) => {
                          if (event.key === "Enter" || event.key === " ") {
                            event.preventDefault();
                            addAttrRow();
                          }
                        }}
                      >
                        <td className="lk-attr__mark">*</td>
                        <td />
                        <td />
                        <td />
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        ) : (
          <>
            {filterFields}
            <div className="lk-views" role="tablist" aria-label="Разделы окна">
              <button
                type="button"
                role="tab"
                aria-selected={view === "general"}
                className={`ps-filter-tab${view === "general" ? " ps-filter-tab--active" : ""}`}
                onClick={() => setView("general")}
              >
                Общие сведения
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={view === "attributes"}
                className={`ps-filter-tab${view === "attributes" ? " ps-filter-tab--active" : ""}`}
                onClick={() => setView("attributes")}
              >
                Атрибуты
              </button>
            </div>

            <div className="lk-detail">
              {view === "general" ? (
                <div className="lk-detail__panel">
                  {columns.slice(0, 6).map((column) => {
                    const raw = selected ? selected[column.key] : null;
                    const text = raw === null || raw === undefined ? "" : String(raw);
                    return (
                      <label key={column.key} className="lk-detail__field">
                        <span className="ps-label">{column.label}</span>
                        <input className="ps-input" value={text} readOnly tabIndex={-1} />
                      </label>
                    );
                  })}
                </div>
              ) : (
                <div className="lk-detail__panel lk-detail__panel--empty">
                  Атрибуты записи в wms-web не ведутся.
                </div>
              )}
            </div>
          </>
        )}

        {notice && (
          <div className="lk-notice" role="status">
            <span>{notice}</span>
            <button type="button" className="ps-notice__close" aria-label="Скрыть сообщение" onClick={() => setNotice(null)}>
              ×
            </button>
          </div>
        )}

        <div className="lk-grid-wrap">
          <table className="ps-grid lk-grid" style={{ width: `max(100%, ${totalWidth}px)` }}>
            <colgroup>
              {columns.map((column) => (
                <col key={column.key} style={{ width: `${column.width}px` }} />
              ))}
            </colgroup>
            <thead>
              <tr>
                {columns.map((column) => (
                  <th key={column.key} scope="col" title={column.title ?? column.label}>
                    {column.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {error && (
                <tr className="ps-grid__message-row">
                  <td className="ps-grid__message ps-grid__message--error" colSpan={columns.length}>
                    {error}
                  </td>
                </tr>
              )}
              {!error && items.length === 0 && (
                <tr className="ps-grid__message-row">
                  <td className="ps-grid__message" colSpan={columns.length}>
                    {loading ? "Загрузка…" : "Ничего не найдено"}
                  </td>
                </tr>
              )}
              {items.map((row) => (
                <tr
                  key={row.id}
                  className={`ps-grid__row${row.id === selectedId ? " ps-grid__row--selected" : ""}`}
                  aria-selected={row.id === selectedId}
                  title="Двойной щелчок — выбрать запись"
                  onMouseDown={(event) => {
                    if (event.button === 0) setSelectedId(row.id);
                  }}
                  onDoubleClick={() => onChoose(row)}
                >
                  {columns.map((column) => {
                    const value = row[column.key];
                    const text = value === null || value === undefined ? "" : String(value);
                    return (
                      <td key={column.key} title={text || undefined}>
                        {text}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="ps-pager lk-pager">
          <span>Всего: {total}</span>
          <span>
            Стр. {page} из {pages}
          </span>
          <span className="ps-pager__spacer" />
          <span className="lk-hint">Двойной щелчок — выбрать запись</span>
          <button
            type="button"
            className="ps-nav"
            aria-label="Предыдущая страница"
            disabled={loading || offset === 0}
            onClick={() => {
              setSelectedId(null);
              setOffset(Math.max(0, offset - PAGE_SIZE));
            }}
          >
            ◀
          </button>
          <button
            type="button"
            className="ps-nav"
            aria-label="Следующая страница"
            disabled={loading || offset + PAGE_SIZE >= total}
            onClick={() => {
              setSelectedId(null);
              setOffset(offset + PAGE_SIZE);
            }}
          >
            ▶
          </button>
        </div>
      </section>
    </div>
  );
}

// Поле-связка: щелчок по полю (или ссылке-заголовку, или биноклю) открывает
// окно подбора отдельной вкладкой, как в серверном клиенте. Стрелка вниз у
// поля раскрывает короткий список записей поверх таблицы, без перехода.
const COMBO_LIMIT = 50;

// Открытый список закрывает список другого поля: раскрыт только один.
const COMBO_OPEN_EVENT = "wms-combo-open";

export function LookupCombo({
  id,
  value,
  load,
  display,
  onPick,
  onClear,
  editable = false,
  onChange,
  onOpenWindow,
  windowTitle,
}: {
  id: string;
  value: string;
  load: (query: string, limit: number) => Promise<LookupPage>;
  display: (row: LookupRecord) => string;
  onPick: (row: LookupRecord) => void;
  onClear?: () => void;
  editable?: boolean;
  onChange?: (text: string) => void;
  onOpenWindow?: () => void;
  windowTitle?: string;
}) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<LookupRecord[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeIndex, setActiveIndex] = useState(-1);
  const rootRef = useRef<HTMLDivElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const loadRef = useRef(load);
  loadRef.current = load;

  // Список загружается с задержкой: пока набирают, лишние запросы не идут.
  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    const timer = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      loadRef
        .current(query.trim(), COMBO_LIMIT)
        .then((page) => {
          if (cancelled) return;
          setItems(page.items);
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
    }, 150);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [open, query]);

  useEffect(() => {
    function handleOther(event: Event) {
      if ((event as CustomEvent<string>).detail !== id) setOpen(false);
    }
    window.addEventListener(COMBO_OPEN_EVENT, handleOther);
    return () => window.removeEventListener(COMBO_OPEN_EVENT, handleOther);
  }, [id]);

  useEffect(() => {
    if (!open) return;
    function handleOutside(event: MouseEvent) {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) setOpen(false);
    }
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("keydown", handleKey);
    };
  }, [open]);

  useEffect(() => {
    if (open) {
      searchRef.current?.focus();
      return;
    }
    setQuery("");
    setActiveIndex(-1);
  }, [open]);

  function show(next: boolean) {
    setOpen(next);
    if (next) window.dispatchEvent(new CustomEvent(COMBO_OPEN_EVENT, { detail: id }));
  }

  function choose(row: LookupRecord) {
    onPick(row);
    setOpen(false);
  }

  function handleSearchKey(event: ReactKeyboardEvent<HTMLInputElement>) {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActiveIndex((index) => Math.min(items.length - 1, index + 1));
      return;
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveIndex((index) => Math.max(0, index - 1));
      return;
    }
    if (event.key === "Enter") {
      event.preventDefault();
      const row = items[activeIndex] ?? items[0];
      if (row) choose(row);
    }
  }

  const hint = total > items.length ? `Показано ${items.length} из ${total}` : `Всего: ${total}`;

  return (
    <div className="ps-lookup ps-combo" ref={rootRef}>
      <div className="ps-lookup__wrap">
        <input
          id={id}
          className="ps-input ps-lookup__input"
          value={value}
          readOnly={!editable}
          autoComplete="off"
          title={
            editable
              ? "Наберите код или нажмите стрелку вниз, чтобы раскрыть список"
              : "Нажмите, чтобы выбрать запись в окне подбора"
          }
          onClick={() => {
            if (editable) return;
            setOpen(false);
            if (onOpenWindow) onOpenWindow();
            else show(true);
          }}
          onChange={(event) => {
            if (!editable) return;
            onChange?.(event.target.value);
            setQuery(event.target.value);
            show(true);
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter" || event.key === "ArrowDown") {
              event.preventDefault();
              if (editable) show(true);
              else if (onOpenWindow) onOpenWindow();
              else show(true);
            }
          }}
        />
        <span
          className="ps-lookup__arrow ps-lookup__arrow--active"
          aria-hidden="true"
          title="Раскрыть список записей"
          onClick={() => show(!open)}
        >
          <span className="ps-caret" />
        </span>
      </div>
      {editable && onOpenWindow && (
        <button
          type="button"
          className="ps-lookup__btn"
          title="Подбор товара из справочника"
          aria-label="Подбор товара из справочника"
          onClick={() => {
            setOpen(false);
            onOpenWindow();
          }}
        >
          <BinocularsIcon />
        </button>
      )}
      {onClear && (
        <button
          type="button"
          className="ps-lookup__btn ps-lookup__btn--clear"
          title="Очистить поле"
          aria-label="Очистить поле"
          disabled={!value}
          onClick={onClear}
        >
          ×
        </button>
      )}
      {open && (
        <div className="ps-combo__panel">
          <input
            ref={searchRef}
            className="ps-input ps-combo__search"
            value={query}
            placeholder="Поиск по списку…"
            autoComplete="off"
            aria-label="Поиск по списку"
            onChange={(event) => {
              setQuery(event.target.value);
              setActiveIndex(-1);
            }}
            onKeyDown={handleSearchKey}
          />
          <div className="ps-combo__list" role="listbox" aria-label="Записи справочника">
            {error && <div className="ps-combo__message ps-combo__message--error">{error}</div>}
            {!error && items.length === 0 && (
              <div className="ps-combo__message">{loading ? "Загрузка…" : "Ничего не найдено"}</div>
            )}
            {items.map((row, index) => (
              <button
                type="button"
                role="option"
                aria-selected={index === activeIndex}
                key={row.id}
                className={`ps-combo__row${index === activeIndex ? " ps-combo__row--active" : ""}`}
                title={display(row)}
                onClick={() => choose(row)}
                onMouseEnter={() => setActiveIndex(index)}
              >
                {display(row)}
              </button>
            ))}
          </div>
          <div className="ps-combo__foot">
            <span>{loading ? "Загрузка…" : hint}</span>
            {onOpenWindow && (
              <button
                type="button"
                className="ps-combo__window"
                onClick={() => {
                  setOpen(false);
                  onOpenWindow();
                }}
              >
                {windowTitle ?? "Открыть окно подбора"}
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
