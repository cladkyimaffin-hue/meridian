import { useEffect, useState, type FormEvent } from "react";
import {
  fetchLoginOptions,
  login,
  rememberLogin,
  rememberedLogin,
  type LoginOptions,
  type LoginResponse,
} from "./api";
import Logo from "./Logo";

// Окно входа по образцу клиента (docs/modules/00-shell-login.md).
// «Язык» и «Складской комплекс» заполняются по имени пользователя: сервер
// отдаёт языки и только те комплексы, что разрешены этому логину
// (GET /api/auth/login-options). «Домен» — по-прежнему заглушка.
export default function LoginDialog({ onSuccess }: { onSuccess: (user: LoginResponse) => void }) {
  const [loginValue, setLoginValue] = useState(() => rememberedLogin());
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [options, setOptions] = useState<LoginOptions | null>(null);
  const [languageId, setLanguageId] = useState<number | null>(null);
  const [siteId, setSiteId] = useState<number | null>(null);

  // Списки грузим после паузы в наборе логина: без запроса на каждую букву.
  useEffect(() => {
    const name = loginValue.trim();
    if (!name) {
      setOptions(null);
      setLanguageId(null);
      setSiteId(null);
      return;
    }
    let cancelled = false;
    const timer = window.setTimeout(() => {
      fetchLoginOptions(name)
        .then((next) => {
          if (cancelled) return;
          setOptions(next);
          setLanguageId(next.language_id);
          setSiteId(next.logistic_site_id);
        })
        .catch(() => {
          if (!cancelled) setOptions(null);
        });
    }, 400);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [loginValue]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const user = await login(loginValue, password, languageId, siteId);
      rememberLogin(loginValue);
      setPassword("");
      onSuccess(user);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось войти");
    } finally {
      setBusy(false);
    }
  }

  function handleCancel() {
    setLoginValue("");
    setPassword("");
    setError(null);
    setOptions(null);
    setLanguageId(null);
    setSiteId(null);
  }

  const languages = options?.languages ?? [];
  const sites = options?.sites ?? [];

  return (
    <div className="login-overlay">
      <section className="login-dialog" role="dialog" aria-modal="true" aria-labelledby="login-title">
        <div className="login-dialog__banner">
          <Logo size={72} className="login-dialog__logo" />
          <div className="login-dialog__brand">АО «Меридиан»</div>
        </div>
        <form className="login-form" onSubmit={handleSubmit}>
          <h2 id="login-title" className="visually-hidden">
            Вход в систему
          </h2>

          <label className="login-field">
            <span className="login-link">Домен</span>
            <select disabled defaultValue="lv_meridian" aria-label="Домен">
              <option value="lv_meridian">1 - LV_Meridian</option>
            </select>
          </label>

          <label className="login-field">
            <span>Язык</span>
            <select
              value={languageId ?? ""}
              onChange={(e) => setLanguageId(e.target.value ? Number(e.target.value) : null)}
              disabled={busy || languages.length === 0}
              aria-label="Язык"
            >
              {languages.length === 0 && <option value="">{"\u00a0"}</option>}
              {languages.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>

          <label className="login-field">
            <span>Имя пользователя</span>
            <input
              name="username"
              autoComplete="username"
              value={loginValue}
              onChange={(e) => setLoginValue(e.target.value)}
              disabled={busy}
              autoFocus
              required
            />
          </label>

          <label className="login-field">
            <span>Складской комплекс</span>
            <select
              value={siteId ?? ""}
              onChange={(e) => setSiteId(e.target.value ? Number(e.target.value) : null)}
              disabled={busy || sites.length < 2}
              aria-label="Складской комплекс"
            >
              {sites.length === 0 && <option value="">{"\u00a0"}</option>}
              {sites.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.code ? `${item.code} - ${item.name}` : item.name}
                </option>
              ))}
            </select>
          </label>

          <label className="login-field">
            <span>Пароль</span>
            <input
              name="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={busy}
              required
            />
          </label>

          <div className="login-actions">
            <button type="submit" className="btn btn--default" disabled={busy}>
              {busy ? "Вход…" : "OK"}
            </button>
            <button type="button" className="btn" onClick={handleCancel} disabled={busy}>
              Отменить
            </button>
          </div>

          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}
        </form>
      </section>
    </div>
  );
}
