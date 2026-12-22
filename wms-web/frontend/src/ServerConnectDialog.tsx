import { useEffect, useState } from "react";
import { connectServer, fetchServerState, type ServerState } from "./api";

// Окно «Подключиться к серверу»: список серверов приходит с backend
// (задан окружением), произвольный адрес ввести нельзя. После успешного
// подключения backend закрывает сессию, поэтому страница перезагружается
// и вход выполняется заново уже на выбранном сервере.
export default function ServerConnectDialog({
  onClose,
  onConnected,
}: {
  onClose: () => void;
  onConnected: () => void;
}) {
  const [state, setState] = useState<ServerState | null>(null);
  const [selected, setSelected] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetchServerState()
      .then((data) => {
        if (cancelled) return;
        setState(data);
        setSelected(data.current.id);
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

  async function handleConnect() {
    if (!option || busy) return;
    setBusy(true);
    setError(null);
    try {
      await connectServer(option.id);
      onConnected();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось подключиться к серверу");
      setBusy(false);
    }
  }

  return (
    <div className="sv-modal">
      <div className="sv-dialog" role="dialog" aria-modal="true" aria-labelledby="sv-title">
        <div className="sv-title" id="sv-title">
          Подключение к серверу
        </div>
        <p className="sv-hint">Выберите сервер базы LV_MERIDIAN.</p>

        <div className="sv-list" role="radiogroup" aria-label="Серверы">
          {(state?.options ?? []).map((item) => (
            <label key={item.id} className="sv-option">
              <input
                type="radio"
                name="sv-server"
                value={item.id}
                checked={selected === item.id}
                disabled={busy}
                onChange={() => setSelected(item.id)}
              />
              <span className="sv-option__label">{item.label}</span>
              <span className="sv-option__host">{item.host}</span>
            </label>
          ))}
          {!state && !error && <div className="sv-hint">Загрузка…</div>}
        </div>

        <dl className="sv-fields">
          <dt>Сервер</dt>
          <dd>{option?.host ?? "—"}</dd>
          <dt>База</dt>
          <dd>{state?.database ?? "—"}</dd>
          <dt>Пользователь</dt>
          <dd>{state?.login ?? "—"}</dd>
        </dl>

        {error && (
          <p className="sv-error" role="alert">
            {error}
          </p>
        )}

        <div className="sv-actions">
          <button
            type="button"
            className="sv-button sv-button--primary"
            disabled={!option || busy}
            onClick={handleConnect}
          >
            {busy ? "Подключение…" : "Подключиться"}
          </button>
          <button type="button" className="sv-button" disabled={busy} onClick={onClose}>
            Отмена
          </button>
        </div>
      </div>
    </div>
  );
}
