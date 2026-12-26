// Собственные значки панели кнопок экрана «Товар - Поиск» (16×16, без внешних ассетов).
import type { ReactNode } from "react";

type SvgProps = { className?: string };

function Svg({ className, children }: SvgProps & { children: ReactNode }) {
  return (
    <svg
      className={className ? `ps-icon ${className}` : "ps-icon"}
      width="16"
      height="16"
      viewBox="0 0 16 16"
      aria-hidden="true"
      focusable="false"
    >
      {children}
    </svg>
  );
}

export function SearchIcon() {
  return (
    <Svg>
      <circle cx="6.5" cy="6.5" r="4" fill="#DCEBFF" stroke="#2A5DA8" strokeWidth="1.4" />
      <path d="M9.6 9.6L13.8 13.8" stroke="#2A5DA8" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M4.4 5.3A2.6 2.6 0 0 1 6.6 4.2" fill="none" stroke="#FFFFFF" strokeWidth="1" strokeLinecap="round" />
    </Svg>
  );
}

export function ResetIcon() {
  return (
    <Svg>
      <path d="M12.5 6.2A5 5 0 1 0 12.8 9" fill="none" stroke="#D98A0B" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M12.7 2.8V6.5H9" fill="#F2B01E" stroke="#B36B00" strokeWidth="1" strokeLinejoin="round" />
    </Svg>
  );
}

export function NewIcon() {
  return (
    <Svg>
      <path d="M3.5 1.8H9L12.5 5.3V14H3.5Z" fill="#FFFFFF" stroke="#5B7698" strokeWidth="1" />
      <path d="M9 1.8V5.3H12.5" fill="#E8F0FB" stroke="#5B7698" strokeWidth="1" />
      <path d="M8 7.2V12M5.6 9.6H10.4" stroke="#2D8A3E" strokeWidth="1.8" strokeLinecap="round" />
    </Svg>
  );
}

export function EditIcon() {
  return (
    <Svg>
      <path d="M3 2H8.5L11.5 5V13.5H3Z" fill="#FFFFFF" stroke="#5B7698" strokeWidth="1" />
      <path d="M8.5 2V5H11.5" fill="#E8F0FB" stroke="#5B7698" strokeWidth="1" />
      <path d="M6.2 11.8L6.7 9.5L10.6 5.6L12.2 7.2L8.3 11.1Z" fill="#F4C542" stroke="#8B6508" strokeWidth="0.9" strokeLinejoin="round" />
      <path d="M10 6.2L11.6 7.8" stroke="#8B6508" strokeWidth="0.9" />
    </Svg>
  );
}

export function DeleteIcon() {
  return (
    <Svg>
      <path d="M3.6 3.6L12.4 12.4M12.4 3.6L3.6 12.4" stroke="#C02626" strokeWidth="2.2" strokeLinecap="round" />
    </Svg>
  );
}

export function PrintIcon() {
  return (
    <Svg>
      <path d="M4.5 6V2.2H11.5V6" fill="#FFFFFF" stroke="#6B7B8E" strokeWidth="1" />
      <rect x="2.2" y="6" width="11.6" height="6" rx="1" fill="#E9EEF5" stroke="#5E7087" strokeWidth="1" />
      <rect x="4.5" y="9.3" width="7" height="4.6" fill="#FFFFFF" stroke="#5E7087" strokeWidth="1" />
      <path d="M5.8 11.1H10.2M5.8 12.4H9.2" stroke="#9AA7B5" strokeWidth="0.8" />
      <circle cx="11.6" cy="7.8" r="0.7" fill="#4E8A3C" />
    </Svg>
  );
}

export function HelpIcon() {
  return (
    <Svg>
      <circle cx="8" cy="8" r="6.3" fill="#3D7DD8" stroke="#1F4F9A" strokeWidth="1.1" />
      <path d="M6.2 6.2A1.9 1.9 0 0 1 8 4.8C9.1 4.8 9.9 5.5 9.9 6.5C9.9 7.3 9.5 7.7 8.8 8.2C8.3 8.5 8 8.9 8 9.5" fill="none" stroke="#FFFFFF" strokeWidth="1.4" strokeLinecap="round" />
      <circle cx="8" cy="11.5" r="0.9" fill="#FFFFFF" />
    </Svg>
  );
}

export function ExitIcon() {
  return (
    <Svg>
      <rect x="2.4" y="2.4" width="11.2" height="11.2" rx="1" fill="#D9534F" stroke="#9C2B27" strokeWidth="1" />
      <path d="M5.2 5.2L10.8 10.8M10.8 5.2L5.2 10.8" stroke="#FFFFFF" strokeWidth="1.7" strokeLinecap="round" />
    </Svg>
  );
}

export function SaveIcon() {
  return (
    <Svg>
      <rect x="2.2" y="2.2" width="11.6" height="11.6" rx="1" fill="#EAF1FB" stroke="#2A5DA8" strokeWidth="1.2" />
      <rect x="5" y="2.6" width="6" height="4" fill="#F4F7FB" stroke="#2A5DA8" strokeWidth="0.9" />
      <rect x="4.4" y="9" width="7.2" height="4.4" fill="#FFFFFF" stroke="#2A5DA8" strokeWidth="0.9" />
      <path d="M6.4 11.2H9.6" stroke="#2A5DA8" strokeWidth="0.8" />
    </Svg>
  );
}

export function WindowViewIcon() {
  return (
    <Svg>
      <rect x="1.8" y="2.4" width="12.4" height="11.2" rx="0.8" fill="#FFFFFF" stroke="#4B6E9E" strokeWidth="1" />
      <rect x="2.3" y="2.9" width="11.4" height="2.7" fill="#5B8ED6" />
      <rect x="3.2" y="6.8" width="6.3" height="1.3" fill="#BFD3EE" />
      <rect x="3.2" y="9" width="9.6" height="1.3" fill="#DCE8F8" />
      <rect x="3.2" y="11.2" width="9.6" height="1.3" fill="#DCE8F8" />
    </Svg>
  );
}

export function BinocularsIcon() {
  return (
    <Svg>
      <path d="M4.4 3.2H6.8V8H4.4Z" fill="#5C6B7A" />
      <path d="M9.2 3.2H11.6V8H9.2Z" fill="#5C6B7A" />
      <rect x="6.7" y="4.6" width="2.6" height="2.2" fill="#3D4B59" />
      <circle cx="5.4" cy="10.4" r="2.7" fill="#DDE5EE" stroke="#2F3D4B" strokeWidth="1.2" />
      <circle cx="10.6" cy="10.4" r="2.7" fill="#DDE5EE" stroke="#2F3D4B" strokeWidth="1.2" />
      <circle cx="5.4" cy="10.4" r="1.2" fill="#4B6E9E" />
      <circle cx="10.6" cy="10.4" r="1.2" fill="#4B6E9E" />
      <path d="M3.8 5.2H1.8M12.2 5.2H14.2" stroke="#3D4B59" strokeWidth="1.4" strokeLinecap="round" />
    </Svg>
  );
}
