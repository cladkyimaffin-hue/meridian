import { useEffect, useState, type FormEvent } from "react";
import {
  connectServer,
  fetchServerState,
  login,
  rememberLogin,
  rememberedLogin,
  type ServerState,
} from "./api";

// Окно «Подключиться к серверу» (меню «Настройки системы»). Вид — по апплету
// входа: шапка с монограммой, карточки серверов, база, пользователь, пароль.
// Список серверов приходит с backend (задан окружением), произвольный адрес
// ввести нельзя. После переключения backend закрывает сессию: если пароль
// введён, входим сразу, иначе страница перезагружается и вход выполняется заново.
export default function ServerConnectDialog({
  onClose,
  onConnected,
}: {
  onClose: () => void;
  onConnected: () => void;
}) {
  const [state, setState] = useState<ServerState | null>(null);
  const [selected, setSelected] = useState("");
  // Логин можно вписать свой; последний введённый запоминается в браузере.
  const [loginValue, setLoginValue] = useState(() => rememberedLogin());
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetchServerState()
      .then((data) => {
        if (cancelled) return;
        setState(data);
        setSelected(data.current.id);
        setLoginValue((value) => value || data.login);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Не удалось получить список серверов");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape" && !busy) onClose();
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [busy, onClose]);

  const option = state?.options.find((item) => item.id === selected) ?? null;

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!option || busy) return;
    const loginName = loginValue.trim();
    if (!loginName) {
      setError("Введите пользователя");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await connectServer(option.id);
      rememberLogin(loginName);
      if (password) {
        // Пароль введён — сразу входим на выбранном сервере.
        await login(loginName, password);
      }
      onConnected();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось подключиться к серверу");
      setBusy(false);
    }
  }

  function handleClear() {
    setPassword("");
    setError(null);
  }

  return (
    <div className="sc-overlay">
      <section className="sc-card" role="dialog" aria-modal="true" aria-labelledby="sc-title">
        <header className="sc-header">
          <div className="sc-logo" aria-hidden="true">
            LM
          </div>
          <div>
            <h2 className="sc-title" id="sc-title">
              Подключение к серверу
            </h2>
            <p className="sc-subtitle">База данных: {state?.database ?? "LV_MERIDIAN"}</p>
          </div>
        </header>

        <form className="sc-form" onSubmit={handleSubmit}>
          <div className="sc-field">
            <span className="sc-label">Сервер</span>
            <div className="sc-servers" role="radiogroup" aria-label="Серверы">
              {(state?.options ?? []).map((item) => (
                <label key={item.id} className="sc-server">
                  <input
                    type="radio"
                    name="sc-server"
                    value={item.id}
                    checked={selected === item.id}
                    disabled={busy}
                    onChange={() => setSelected(item.id)}
                  />
                  <span className="sc-server__box">
                    <strong>{item.label}</strong>
                    <small>{item.host}</small>
                  </span>
                </label>
              ))}
              {!state && !error && <p className="sc-hint">Загрузка…</p>}
            </div>
          </div>

          <label className="sc-field">
            <span className="sc-label">База</span>
            <select className="sc-input" value={state?.database ?? ""} disabled>
              <option value={state?.database ?? ""}>{state?.database ?? "—"}</option>
            </select>
          </label>

          <label className="sc-field">
            <span className="sc-label">Пользователь</span>
            <input
              className="sc-input"
              type="text"
              value={loginValue}
              placeholder="Введите логин"
              autoComplete="username"
              disabled={busy}
              onChange={(event) => setLoginValue(event.target.value)}
            />
          </label>

          <label className="sc-field">
            <span className="sc-label">Пароль</span>
            <span className="sc-pass">
              <input
                className="sc-input"
                type={showPassword ? "text" : "password"}
                value={password}
                placeholder="Введите пароль"
                autoComplete="current-password"
                disabled={busy}
                onChange={(event) => setPassword(event.target.value)}
              />
              <button
                className="sc-toggle"
                type="button"
                disabled={busy}
                onClick={() => setShowPassword((value) => !value)}
              >
                {showPassword ? "Скрыть" : "Показать"}
              </button>
            </span>
          </label>

          {error && (
            <p className="sc-error" role="alert">
              {error}
            </p>
          )}

          <div className="sc-actions">
            <button className="sc-button" type="button" disabled={busy} onClick={handleClear}>
              Очистить
            </button>
            <button className="sc-button sc-button--primary" type="submit" disabled={!option || busy}>
              {busy ? "Подключение…" : "Подключиться"}
            </button>
          </div>

          <p className="sc-hint">Пароль не сохраняется в этом окне</p>
        </form>
      </section>
    </div>
  );
}
