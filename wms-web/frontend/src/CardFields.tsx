// Общие поля карточек «Товар - Управление» и «Единицы измерения - Управление».
// Статусы полей — docs/…/AGENT-EDITABLE-vs-DISPLAY.md, глава 1.
import type { ReactNode } from "react";
import type { DictionaryOption } from "./api";

export function errorText(err: unknown, fallback: string): string {
  return err instanceof Error ? err.message : fallback;
}

export function text(value: string | number | null | undefined): string {
  return value === null || value === undefined ? "" : String(value);
}

export function toNumber(value: string): number | null {
  const trimmed = value.trim();
  if (!trimmed) return null;
  const parsed = Number(trimmed.replace(",", "."));
  return Number.isFinite(parsed) ? parsed : null;
}

// Целые колонки БД (int): дробный ввод отбрасывается, чтобы не получать 422.
export function toInteger(value: string): number | null {
  const parsed = toNumber(value);
  return parsed === null ? null : Math.trunc(parsed);
}

export function Field({
  label,
  value,
  onChange,
  width,
  disabled,
  readOnly,
  hint,
  suffix,
}: {
  label: string;
  value: string | number | null | undefined;
  onChange: (value: string) => void;
  width?: number;
  disabled?: boolean;
  readOnly?: boolean;
  hint?: string;
  suffix?: ReactNode;
}) {
  const input = (
    <input
      className="ps-input"
      value={text(value)}
      readOnly={readOnly}
      disabled={disabled}
      onChange={(event) => onChange(event.target.value)}
    />
  );
  return (
    <label className="pc-field" style={width ? { width } : undefined} title={hint}>
      <span className="ps-label">{label}</span>
      {suffix ? (
        <span className="pc-field__row">
          {input}
          {suffix}
        </span>
      ) : (
        input
      )}
    </label>
  );
}

export function SelectField({
  label,
  value,
  options,
  onChange,
  width,
  disabled,
  emptyLabel = "—",
  hint,
}: {
  label: string;
  value: number | null | undefined;
  options: DictionaryOption[];
  onChange: (value: number | null) => void;
  width?: number;
  disabled?: boolean;
  emptyLabel?: string;
  hint?: string;
}) {
  return (
    <label className="pc-field" style={width ? { width } : undefined} title={hint}>
      <span className="ps-label">{label}</span>
      <select
        className="ps-input"
        value={value === null || value === undefined ? "" : String(value)}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value ? Number(event.target.value) : null)}
      >
        <option value="">{emptyLabel}</option>
        {options.map((option) => (
          <option key={option.id} value={option.id}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  );
}

export function Flag({
  label,
  checked,
  onChange,
  disabled,
  hint,
}: {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
  hint?: string;
}) {
  return (
    <label className="ps-check pc-flag" title={hint}>
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span>{label}</span>
    </label>
  );
}