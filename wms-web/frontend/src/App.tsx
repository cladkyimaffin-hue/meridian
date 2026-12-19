import { useState } from "react";
import { login, logout, fetchProducts, type LoginResponse, type Product } from "./api";

function LoginForm({ onSuccess }: { onSuccess: (user: LoginResponse) => void }) {
  const [loginValue, setLoginValue] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const user = await login(loginValue, password);
      onSuccess(user);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось войти");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} style={{ maxWidth: 320, margin: "80px auto", fontFamily: "sans-serif" }}>
      <h2>wms-web — вход</h2>
      <label style={{ display: "block", marginBottom: 8 }}>
        Логин
        <input
          value={loginValue}
          onChange={(e) => setLoginValue(e.target.value)}
          style={{ display: "block", width: "100%", padding: 6 }}
          autoFocus
        />
      </label>
      <label style={{ display: "block", marginBottom: 12 }}>
        Пароль
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          style={{ display: "block", width: "100%", padding: 6 }}
        />
      </label>
      {error && <p style={{ color: "crimson" }}>{error}</p>}
      <button type="submit" disabled={busy} style={{ padding: "8px 16px" }}>
        {busy ? "Входим…" : "Войти"}
      </button>
    </form>
  );
}

function ProductsScreen({ user, onLogout }: { user: LoginResponse; onLogout: () => void }) {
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

  async function handleLogout() {
    await logout();
    onLogout();
  }

  return (
    <div style={{ maxWidth: 800, margin: "40px auto", fontFamily: "sans-serif" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Товары</h2>
        <div>
          <span style={{ marginRight: 12 }}>{user.usr_login}</span>
          <button onClick={handleLogout}>Выйти</button>
        </div>
      </div>
      <div style={{ margin: "16px 0" }}>
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Поиск по коду или названию"
          style={{ padding: 6, width: 300 }}
          onKeyDown={(e) => e.key === "Enter" && runSearch()}
        />
        <button onClick={runSearch} style={{ marginLeft: 8 }}>
          Найти
        </button>
      </div>
      {error && <p style={{ color: "crimson" }}>{error}</p>}
      {loaded && items.length === 0 && <p>Ничего не найдено.</p>}
      {items.length > 0 && (
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr style={{ textAlign: "left", borderBottom: "1px solid #ccc" }}>
              <th>Код</th>
              <th>Название</th>
            </tr>
          </thead>
          <tbody>
            {items.map((p) => (
              <tr key={p.prd_id} style={{ borderBottom: "1px solid #eee" }}>
                <td>{p.primary_code}</td>
                <td>{p.description}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState<LoginResponse | null>(null);

  if (!user) return <LoginForm onSuccess={setUser} />;
  return <ProductsScreen user={user} onLogout={() => setUser(null)} />;
}
