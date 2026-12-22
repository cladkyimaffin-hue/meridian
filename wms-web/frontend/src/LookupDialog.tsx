import { useEffect, useState, type ReactNode } from "react";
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
}

export interface LookupRecord {
  id: number;
  [key: string]: string | number | null | undefined;
}

export interface LookupPage {
  items: LookupRecord[];
  total: number;
}

const PAGE_SIZE = 50;

export default function LookupDialog({
  title,
  fields,
  columns,
  load,
  onChoose,
  onClose,
  extraFilter,
  inTab = false,
}: {
  title: string;
  fields: LookupField[];
  columns: LookupColumn[];
  load: (params: Record<string, string>, limit: number, offset: number) => Promise<LookupPage>;
  onChoose: (row: LookupRecord) => void;
  onClose: () => void;
  extraFilter?: ReactNode;
  /** Окно открыто вкладкой рабочей области, а не поверх таблицы. */
  inTab?: boolean;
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
  }, [applied, offset, load]);

  useEffect(() => {
    if (inTab) return;
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [onClose, inTab]);

  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const page = Math.floor(offset / PAGE_SIZE) + 1;
  const selected = items.find((row) => row.id === selectedId) ?? null;
  const totalWidth = columns.reduce((sum, column) => sum + column.width, 0);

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
      setNotice(`«${action}»: изменение справочника в wms-web недоступно — только чтение.`);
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
        <header className="lk-title">
          <span className="lk-title__text">{title}</span>
          <button type="button" className="lk-title__close" aria-label="Закрыть окно" onClick={onClose}>
            ×
          </button>
        </header>

        <div className="lk-toolbar" role="toolbar" aria-label={`Команды окна ${title}`}>
          <button type="button" className="ps-tool" title="Выполнить поиск" onClick={apply}>
            <SearchIcon />
            <span>Поиск</span>
          </button>
          <button type="button" className="ps-tool" title="Очистить условия" onClick={reset}>
            <ResetIcon />
            <span>Сброс</span>
          </button>
          <button type="button" className="ps-tool" onClick={() => stub("Новый")}>
            <NewIcon />
            <span>Новый</span>
          </button>
          <button
            type="button"
            className="ps-tool"
            onClick={() => stub("Изменить")}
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

        <div className="lk-filters">
          {fields.map((field) => (
            <label key={field.key} className="lk-field" style={{ width: field.width ?? 216 }}>
              <span className="ps-label">{field.label}</span>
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
          ))}
          {extraFilter}
        </div>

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
