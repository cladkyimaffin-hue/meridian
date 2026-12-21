import { useEffect, useState, type FormEvent } from "react";
import { fetchProducts, type Product } from "./api";

type StatusFilter = "all" | "active" | "inactive";

interface AppliedFilters {
  search: string;
  active: boolean | null;
}

const PAGE_SIZES = [25, 50, 100, 200];

function toActiveFilter(status: StatusFilter): boolean | null {
  if (status === "active") return true;
  if (status === "inactive") return false;
  return null;
}

// Экран «Товар» (read-only): серверный поиск по коду/названию, фильтр по
// активности (активные / неактивные), постраничная навигация по total.
// Таблица — обычный HTML <table> (решение 2026-12-21: AG Grid/TanStack пока
// не подключаем, см. docs/DECISIONS.md).
export default function ProductsScreen() {
  const [searchInput, setSearchInput] = useState("");
  const [statusInput, setStatusInput] = useState<StatusFilter>("all");
  const [filters, setFilters] = useState<AppliedFilters>({ search: "", active: null });
  const [limit, setLimit] = useState(50);
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState<Product[]>([]);
  const [total, setTotal] = useState(0);
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetchProducts(filters.search, limit, offset, filters.active)
      .then((data) => {
        if (cancelled) return;
        setItems(data.items);
        setTotal(data.total);
        setLoaded(true);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Не удалось загрузить товары");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [filters, limit, offset]);

  function handleSearch(e: FormEvent) {
    e.preventDefault();
    setFilters({ search: searchInput.trim(), active: toActiveFilter(statusInput) });
    setOffset(0);
  }

  function handleReset() {
    setSearchInput("");
    setStatusInput("all");
    setFilters({ search: "", active: null });
    setOffset(0);
  }

  function handlePageSize(value: number) {
    setLimit(value);
    setOffset(0);
  }

  const pages = Math.max(1, Math.ceil(total / limit));
  const page = Math.floor(offset / limit) + 1;

  return (
    <section className="panel" aria-label="Товар">
      <header className="panel__title">Товар</header>
      <div className="panel__body panel__body--products">
        <form className="toolbar" onSubmit={handleSearch}>
          <input
            className="toolbar__input"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Поиск по коду или названию"
            maxLength={100}
          />
          <select
            className="toolbar__select"
            value={statusInput}
            onChange={(e) => setStatusInput(e.target.value as StatusFilter)}
            aria-label="Фильтр по активности"
          >
            <option value="all">Все товары</option>
            <option value="active">Только активные</option>
            <option value="inactive">Только неактивные</option>
          </select>
          <button type="submit" className="btn">
            Найти
          </button>
          <button type="button" className="btn" onClick={handleReset}>
            Сброс
          </button>
        </form>
        {error && <p className="form-error">{error}</p>}
        <div className="products-table-wrap">
          {loading && !loaded && <p>Загрузка…</p>}
          {loaded && !loading && items.length === 0 && !error && <p>Ничего не найдено.</p>}
          {items.length > 0 && (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Код</th>
                  <th>Артикул</th>
                  <th>Название</th>
                  <th>Статус</th>
                </tr>
              </thead>
              <tbody>
                {items.map((p) => (
                  <tr key={p.prd_id}>
                    <td>{p.primary_code}</td>
                    <td>{p.secondary_code}</td>
                    <td>{p.description}</td>
                    <td className={p.inactive ? "cell-inactive" : undefined}>
                      {p.inactive ? "Неактивен" : "Активен"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
        <div className="pager">
          <span>Всего: {total}</span>
          <span className="pager__spacer" />
          <label className="pager__label">
            На странице:
            <select
              className="toolbar__select"
              value={limit}
              onChange={(e) => handlePageSize(Number(e.target.value))}
              aria-label="Число строк на странице"
            >
              {PAGE_SIZES.map((size) => (
                <option key={size} value={size}>
                  {size}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className="btn"
            disabled={loading || offset === 0}
            onClick={() => setOffset(Math.max(0, offset - limit))}
          >
            ◀ Назад
          </button>
          <span>
            Стр. {page} из {pages}
          </span>
          <button
            type="button"
            className="btn"
            disabled={loading || offset + limit >= total}
            onClick={() => setOffset(offset + limit)}
          >
            Вперёд ▶
          </button>
        </div>
      </div>
    </section>
  );
}
