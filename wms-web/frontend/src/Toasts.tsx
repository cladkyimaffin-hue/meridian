import { useEffect, useRef, type ReactNode } from "react";

export type ToastTone = "info" | "warn" | "error";

// Сообщение исчезает через 3 секунды после появления; повторный показ
// того же текста таймер не сбрасывает (объектные notice — сбрасывают).
export function useAutoDismiss(message: unknown, dismiss: () => void, ms = 3000) {
  const dismissRef = useRef(dismiss);
  dismissRef.current = dismiss;
  useEffect(() => {
    if (message === null || message === undefined || message === false) return;
    const timer = setTimeout(() => dismissRef.current(), ms);
    return () => clearTimeout(timer);
  }, [message, ms]);
}

export function Toast({
  text,
  tone = "info",
  onClose,
}: {
  text: string;
  tone?: ToastTone;
  onClose: () => void;
}) {
  useAutoDismiss(text, onClose);
  return (
    <div className={`ps-notice ps-notice--${tone}`} role="status">
      <span className="ps-notice__text">{text}</span>
      <button
        type="button"
        className="ps-notice__close"
        aria-label="Скрыть сообщение"
        onClick={onClose}
      >
        ×
      </button>
    </div>
  );
}

// Стопка сообщений: друг под другом, не перекрывают элементы под собой.
export function ToastStack({ children }: { children: ReactNode }) {
  return <div className="ps-notices">{children}</div>;
}