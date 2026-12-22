import { useState, type FormEvent } from "react";
import { login, rememberLogin, rememberedLogin, type LoginResponse } from "./api";
import Logo from "./Logo";

// Окно входа по образцу клиента (docs/modules/00-shell-login.md).
// Работают только «Имя пользователя» и «Пароль»; «Домен», «Язык» и
// «Складской комплекс» — неинтерактивные заглушки.
export default function LoginDialog({ onSuccess }: { onSuccess: (user: LoginResponse) => void }) {
  const [loginValue, setLoginValue] = useState(() => rememberedLogin());
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const user = await login(loginValue, password);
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
  }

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
            <select disabled defaultValue="ru" aria-label="Язык">
              <option value="ru">РУССКИЙ</option>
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
            <select disabled defaultValue="" aria-label="Складской комплекс">
              <option value="">{"\u00a0"}</option>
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
