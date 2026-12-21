import { useState } from "react";
import { fetchProducts, type Product } from "./api";

// Экран «Товар» (read-only) — перенесён из App.tsx, логика без изменений:
// поиск по коду/названию, первые 50 записей. Теперь показывается панелью
// в рабочем поле главного окна.
export default function ProductsScreen() {
  const [search, setSearch] = useState("");
  const [items, setItems] = useState<Product[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loaded, setLoaded] = useState(false);

  async function runSearch() {
    setError(null);
    try {
      const data = await fetchProducts(search, 50, 0);
      setItems(data.items);
      setLoaded(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось загрузить товары");
    }
  }

  return (
    <section className="panel" aria-label="Товар">
      <header className="panel__title">Товар</header>
      <div className="panel__body">
        <div className="toolbar">
          <input
            className="toolbar__input"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Поиск по коду или названию"
            onKeyDown={(e) => e.key === "Enter" && runSearch()}
          />
          <button type="button" className="btn" onClick={runSearch}>
            Найти
          </button>
        </div>
        {error && <p className="form-error">{error}</p>}
        {loaded && items.length === 0 && <p>Ничего не найдено.</p>}
        {items.length > 0 && (
          <table className="data-table">
            <thead>
              <tr>
                <th>Код</th>
                <th>Название</th>
              </tr>
            </thead>
            <tbody>
              {items.map((p) => (
                <tr key={p.prd_id}>
                  <td>{p.primary_code}</td>
                  <td>{p.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
