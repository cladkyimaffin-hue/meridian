import { useEffect, useRef, useState, type ReactNode } from "react";
import type { LoginResponse } from "./api";
import Logo from "./Logo";

// Пункты меню — по скриншоту главного окна (docs/modules/00-shell-login.md).
// «Товар» открывает работающий список товаров; остальные пункты — заглушки.
const MENU_ITEMS = [
  "Настройки системы",
  "Ячейки",
  "Товар",
  "Товарный запас",
  "Приход",
  "Расход",
  "Задания",
  "Отчеты",
  "Супервизор ресурсов",
  "Окно",
];

const WINDOW_MENU = "Окно";

export default function Shell({
  user,
  activeItem,
  onSelectItem,
  onLogout,
  children,
}: {
  user: LoginResponse | null;
  activeItem: string | null;
  onSelectItem: (item: string) => void;
  onLogout: () => void;
  children: ReactNode;
}) {
  const [windowMenuOpen, setWindowMenuOpen] = useState(false);
  const windowMenuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!windowMenuOpen) return;
    function handleOutsideClick(event: MouseEvent) {
      if (windowMenuRef.current && !windowMenuRef.current.contains(event.target as Node)) {
        setWindowMenuOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutsideClick);
    return () => document.removeEventListener("mousedown", handleOutsideClick);
  }, [windowMenuOpen]);

  useEffect(() => {
    if (!user) setWindowMenuOpen(false);
  }, [user]);

  function handleMenuClick(item: string) {
    if (!user) return;
    if (item === WINDOW_MENU) {
      setWindowMenuOpen((open) => !open);
      return;
    }
    setWindowMenuOpen(false);
    onSelectItem(item);
  }

  function handleLogoutClick() {
    setWindowMenuOpen(false);
    onLogout();
  }

  return (
    <div className="shell">
      <div className="shell__accent" aria-hidden="true" />
      <header className="shell__header">
        <Logo size={20} className="shell__logo" />
        <span className="shell__title">Меридиан</span>
      </header>
      <nav className="shell__menu" aria-label="Главное меню">
        {MENU_ITEMS.map((item) => {
          const isWindowMenu = item === WINDOW_MENU;
          const isActive = !isWindowMenu && activeItem === item;
          return (
            <div className="menu-entry" key={item} ref={isWindowMenu ? windowMenuRef : undefined}>
              <button
                type="button"
                className={`menu-item${isActive ? " menu-item--active" : ""}`}
                disabled={!user}
                aria-haspopup={isWindowMenu ? "menu" : undefined}
                aria-expanded={isWindowMenu ? windowMenuOpen : undefined}
                onClick={() => handleMenuClick(item)}
              >
                {item}
              </button>
              {isWindowMenu && windowMenuOpen && user && (
                <div className="menu-dropdown" role="menu">
                  <button
                    type="button"
                    className="menu-dropdown__item"
                    role="menuitem"
                    onClick={handleLogoutClick}
                  >
                    Выход
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </nav>
      <main className="shell__workspace">{children}</main>
      <footer className="shell__status">
        <span className="status-bar__spacer" aria-hidden="true" />
        <span className="status-bar__user">{user ? `пользователь (${user.usr_login})` : ""}</span>
        <span className="status-bar__org">АО «Меридиан» — Москва, Нижний Новгород</span>
      </footer>
    </div>
  );
}
