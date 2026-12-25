import { useEffect, useRef, useState, type ReactNode } from "react";
import type { LoginResponse } from "./api";
import Logo from "./Logo";

// Верхнее меню — по скриншоту главного окна (docs/modules/00-shell-login.md).
// Группа «Товар» — по руководству пользователя и скриншоту администратора:
// «Товар», «Единицы измерения», «Печать этикеток товара», «Форматы штрих кодов»,
// «Производственные спецификации (Компл.)», «Просмотр фотографий».
// «Товар» открывает рабочую область списка товаров, остальные пункты — заглушки.
// «Окно» — служебное меню с выходом.

interface MenuAction {
  label: string;
  logout?: boolean;
  server?: boolean;
}

type MenuEntry =
  | { kind: "item"; label: string }
  | { kind: "menu"; label: string; items: Array<MenuAction | "separator"> };

const MENU: MenuEntry[] = [
  {
    kind: "menu",
    label: "Настройки системы",
    items: [
      { label: "Подключиться к серверу", server: true },
      "separator",
      { label: "Выйти", logout: true },
    ],
  },
  { kind: "item", label: "Ячейки" },
  {
    kind: "menu",
    label: "Товар",
    items: [
      { label: "Товар" },
      { label: "Единицы измерения" },
      { label: "Печать этикеток товара" },
      { label: "Форматы штрих кодов" },
      { label: "Производственные спецификации (Компл.)" },
      { label: "Просмотр фотографий" },
    ],
  },
  { kind: "item", label: "Товарный запас" },
  { kind: "item", label: "Приход" },
  { kind: "item", label: "Расход" },
  { kind: "item", label: "Задания" },
  { kind: "item", label: "Отчеты" },
  { kind: "item", label: "Супервизор ресурсов" },
  {
    kind: "menu",
    label: "Окно",
    items: [{ label: "Выход", logout: true }],
  },
];

// Пункт меню -> код(ы) формы LV_Form.frm_SecurityCode (право чтения).
// Пункты без отдельной формы (домен, выход, «Подключиться к серверу»)
// видны всегда. Остальные сверены по LV_Form и русским LV_Messages 2026-12-25:
// «Отчеты» — любая форма группы Reports («Отчеты»), «Супервизор ресурсов» —
// WFS (форма 146, группа GRP_WFS «Супервизор ресурсов»).
// Подробности — docs/UI_CHECKLIST.md.
const MENU_RIGHTS: Record<string, string | string[]> = {
  "Настройки системы": "SystemParameters",
  "Ячейки": "Location",
  "Товар": "Product",
  "Единицы измерения": "Units",
  "Печать этикеток товара": "ProductLabels",
  "Форматы штрих кодов": "PackTypes",
  "Производственные спецификации (Компл.)": "ProductionSpecification",
  "Товарный запас": "Stock",
  "Приход": "Receipt",
  "Расход": "Order",
  "Задания": "Task",
  // Группа LV_Form.frm_GroupMessageCode = 'Reports' («Отчеты»).
  "Отчеты": [
    "RPT_LocationBalance",
    "RPT_EmployeeProductivity",
    "RPT_Inventory",
    "RPT_ItemBalance",
    "RPT_ItemOrders",
    "RPT_LocationViolations",
    "RPT_LogStock",
    "RPT_PickingTasksPerDay",
    "RPT_SafetyStock",
    "RPT_Replenishment",
  ],
  "Супервизор ресурсов": "WFS",
};

function isAction(item: MenuAction | "separator"): item is MenuAction {
  return item !== "separator";
}

// forms = null — права ещё не пришли, показываем меню целиком.
function isAllowed(label: string, forms: string[] | null): boolean {
  if (!forms) return true;
  const code = MENU_RIGHTS[label];
  if (!code) return true;
  const codes = Array.isArray(code) ? code : [code];
  return codes.some((form) => forms.includes(form));
}

export default function Shell({
  user,
  activeItem,
  onSelectItem,
  onLogout,
  onOpenServer,
  serverHost,
  forms,
  children,
}: {
  user: LoginResponse | null;
  activeItem: string | null;
  onSelectItem: (item: string) => void;
  onLogout: () => void;
  onOpenServer: () => void;
  serverHost: string;
  forms: string[] | null;
  children: ReactNode;
}) {
  const [openMenu, setOpenMenu] = useState<string | null>(null);
  const menuBarRef = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!openMenu) return;
    function handleOutsideClick(event: MouseEvent) {
      if (menuBarRef.current && !menuBarRef.current.contains(event.target as Node)) {
        setOpenMenu(null);
      }
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") setOpenMenu(null);
    }
    document.addEventListener("mousedown", handleOutsideClick);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [openMenu]);

  useEffect(() => {
    if (!user) setOpenMenu(null);
  }, [user]);

  function handleEntryClick(entry: MenuEntry) {
    if (!user) return;
    if (entry.kind === "menu") {
      setOpenMenu((open) => (open === entry.label ? null : entry.label));
      return;
    }
    setOpenMenu(null);
    onSelectItem(entry.label);
  }

  function handleSubItemClick(item: MenuAction) {
    setOpenMenu(null);
    if (item.logout) {
      onLogout();
      return;
    }
    // Пункт открывает окно выбора сервера, а не рабочую область.
    if (item.server) {
      onOpenServer();
      return;
    }
    onSelectItem(item.label);
  }

  // Пункты меню без права чтения на форму убираем; меню, где не осталось
  // пунктов, тоже убираем (разделители при этом не нужны).
  const visibleMenu: MenuEntry[] = [];
  for (const entry of MENU) {
    if (entry.kind === "item") {
      if (isAllowed(entry.label, forms)) visibleMenu.push(entry);
      continue;
    }
    const items = entry.items.filter(
      (item) => item !== "separator" && isAllowed(item.label, forms)
    );
    if (items.length > 0) visibleMenu.push({ ...entry, items });
  }

  return (
    <div className="shell">
      <div className="shell__accent" aria-hidden="true" />
      <header className="shell__header">
        <Logo size={20} className="shell__logo" />
        <span className="shell__title">Меридиан</span>
      </header>
      <nav className="shell__menu" aria-label="Главное меню" ref={menuBarRef}>
        {visibleMenu.map((entry) => {
          if (entry.kind === "item") {
            const isActive = activeItem === entry.label;
            return (
              <div className="menu-entry" key={entry.label}>
                <button
                  type="button"
                  className={`menu-item${isActive ? " menu-item--active" : ""}`}
                  disabled={!user}
                  onClick={() => handleEntryClick(entry)}
                >
                  {entry.label}
                </button>
              </div>
            );
          }
          const isOpen = openMenu === entry.label;
          const isActive = entry.items.some(
            (item) => isAction(item) && item.label === activeItem
          );
          return (
            <div className="menu-entry" key={entry.label}>
              <button
                type="button"
                className={`menu-item${isActive || isOpen ? " menu-item--active" : ""}`}
                disabled={!user}
                aria-haspopup="menu"
                aria-expanded={isOpen}
                onClick={() => handleEntryClick(entry)}
              >
                {entry.label}
              </button>
              {isOpen && user && (
                <div className="menu-dropdown" role="menu" aria-label={entry.label}>
                  {entry.items.map((item, index) =>
                    item === "separator" ? (
                      <div
                        className="menu-dropdown__separator"
                        role="separator"
                        key={`separator-${index}`}
                      />
                    ) : (
                      <button
                        key={item.label}
                        type="button"
                        className={`menu-dropdown__item${
                          activeItem === item.label ? " menu-dropdown__item--active" : ""
                        }`}
                        role="menuitem"
                        onClick={() => handleSubItemClick(item)}
                      >
                        {item.label}
                      </button>
                    )
                  )}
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
        <span className="status-bar__server">{serverHost ? `сервер: ${serverHost}` : ""}</span>
        <span className="status-bar__org">АО «Меридиан» — Москва, Нижний Новгород</span>
      </footer>
    </div>
  );
}
