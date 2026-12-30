import { useEffect, useState, type ReactNode } from "react";
import { fetchMe, fetchReadableForms, fetchServerState, logout, OPEN_UNIT_EVENT, type LoginResponse } from "./api";
import LoginDialog from "./LoginDialog";
import ProductCardScreen from "./ProductCardScreen";
import ProductsScreen from "./ProductsScreen";
import ServerConnectDialog from "./ServerConnectDialog";
import Shell from "./Shell";
import UnitCardScreen from "./UnitCardScreen";
import UnitsScreen from "./UnitsScreen";
import type { Product, UnitSearchRow } from "./api";
import Workspace, { type WorkspaceTab } from "./Workspace";

function StubScreen({ title }: { title: string }) {
  return (
    <section className="panel" aria-label={title}>
      <header className="panel__title">{title}</header>
      <div className="panel__body panel__body--stub">
        <p>Раздел в разработке.</p>
      </div>
    </section>
  );
}

// Окно, открываемое пунктом меню: у «Товара» своя рабочая область, у
// остальных пунктов пока заглушка. id детерминирован по пункту меню —
// повторный выбор пункта активирует уже открытую вкладку, а не дублирует её.
function makeTab(item: string): WorkspaceTab {
  if (item === "Товар") {
    return { id: "product-search", title: "Товар - Поиск", menuItem: item };
  }
  if (item === "Единицы измерения") {
    return { id: "unit-search", title: "Единица - Поиск", menuItem: item };
  }
  return { id: item, title: item, menuItem: item };
}

// Открытые вкладки переживают перезагрузку страницы (F5). Окна подбора не
// сохраняются: они принадлежат вкладке и без неё не нужны.
const WORKSPACE_KEY = "wms.workspace";

function loadWorkspace(): { tabs: WorkspaceTab[]; activeTabId: string | null } {
  try {
    const raw = sessionStorage.getItem(WORKSPACE_KEY);
    if (!raw) return { tabs: [], activeTabId: null };
    const saved = JSON.parse(raw) as { tabs?: unknown; activeTabId?: unknown };
    if (!Array.isArray(saved.tabs)) return { tabs: [], activeTabId: null };
    const tabs: WorkspaceTab[] = [];
    for (const entry of saved.tabs) {
      if (!entry || typeof entry !== "object") continue;
      const item = entry as Record<string, unknown>;
      if (typeof item.id !== "string" || typeof item.title !== "string") continue;
      if (typeof item.menuItem !== "string") continue;
      tabs.push({
        id: item.id,
        title: item.title,
        menuItem: item.menuItem,
        productId: typeof item.productId === "number" ? item.productId : undefined,
        unitId: typeof item.unitId === "number" ? item.unitId : undefined,
      });
    }
    const activeTabId =
      typeof saved.activeTabId === "string" && tabs.some((tab) => tab.id === saved.activeTabId)
        ? saved.activeTabId
        : tabs[0]?.id ?? null;
    return { tabs, activeTabId };
  } catch {
    return { tabs: [], activeTabId: null };
  }
}

function saveWorkspace(tabs: WorkspaceTab[], activeTabId: string | null): void {
  try {
    const saved = tabs
      .filter((tab) => !tab.parentId)
      .map(({ id, title, menuItem, productId, unitId }) => ({ id, title, menuItem, productId, unitId }));
    sessionStorage.setItem(WORKSPACE_KEY, JSON.stringify({ tabs: saved, activeTabId }));
  } catch {
    // Приватный режим без sessionStorage — просто не сохраняем.
  }
}

export default function App() {
  const [user, setUser] = useState<LoginResponse | null>(null);
  const [checkingSession, setCheckingSession] = useState(true);
  const [workspace] = useState(loadWorkspace);
  const [tabs, setTabs] = useState<WorkspaceTab[]>(workspace.tabs);
  const [activeTabId, setActiveTabId] = useState<string | null>(workspace.activeTabId);
  const [serverOpen, setServerOpen] = useState(false);
  const [serverHost, setServerHost] = useState("");
  // Коды форм с правом чтения; null — ещё не загружены (меню целиком).
  const [forms, setForms] = useState<string[] | null>(null);

  useEffect(() => {
    if (!user) return;
    saveWorkspace(tabs, activeTabId);
  }, [user, tabs, activeTabId]);

  // После перезагрузки страницы вход восстанавливается по cookie сессии.
  useEffect(() => {
    let cancelled = false;
    fetchMe()
      .then((me) => {
        if (!cancelled) setUser(me);
      })
      .catch(() => {
        // Сессии нет или она истекла — покажем окно входа.
      })
      .finally(() => {
        if (!cancelled) setCheckingSession(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Права на формы: по ним Shell убирает пункты меню, которые не разрешены.
  useEffect(() => {
    if (!user) {
      setForms(null);
      return;
    }
    let cancelled = false;
    fetchReadableForms()
      .then((codes) => {
        if (!cancelled) setForms(codes);
      })
      .catch(() => {
        if (!cancelled) setForms(null);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  // IP сервера для строки состояния.
  useEffect(() => {
    if (!user) {
      setServerHost("");
      return;
    }
    let cancelled = false;
    fetchServerState()
      .then((state) => {
        if (!cancelled) setServerHost(state.current.host);
      })
      .catch(() => {
        // Строка состояния просто останется без адреса.
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  async function handleLogout() {
    try {
      await logout();
    } catch {
      // Сервер мог быть недоступен — локально выходим в любом случае.
    }
    setUser(null);
    setTabs([]);
    setActiveTabId(null);
    try {
      sessionStorage.removeItem(WORKSPACE_KEY);
    } catch {
      // Хранилище недоступно — очистим при следующем сохранении.
    }
  }

  // Двойной щелчок по списку «Единица» в окне 013 открывает карточку 021
  // вкладкой рабочей области (событие из ProductUnitForm).
  useEffect(() => {
    function onOpenUnit(event: Event) {
      const unit = (event as CustomEvent<UnitSearchRow>).detail;
      if (unit && unit.id > 0) handleOpenUnit(unit);
    }
    window.addEventListener(OPEN_UNIT_EVENT, onOpenUnit);
    return () => window.removeEventListener(OPEN_UNIT_EVENT, onOpenUnit);
  }, []);

  function handleSelectItem(item: string) {
    if (!user) return;
    const tab = makeTab(item);
    if (!tabs.some((t) => t.id === tab.id)) {
      setTabs([...tabs, tab]);
    }
    setActiveTabId(tab.id);
  }

  function handleCloseTab(id: string) {
    const index = tabs.findIndex((t) => t.id === id);
    if (index < 0) return;
    // Окна подбора закрываются вместе со своей вкладкой.
    const next = tabs.filter((t) => t.id !== id && t.parentId !== id);
    setTabs(next);
    if (activeTabId === id || tabs.some((t) => t.id === activeTabId && t.parentId === id)) {
      const neighbor = next[index] ?? next[index - 1] ?? null;
      setActiveTabId(neighbor ? neighbor.id : null);
    }
  }

  // Окно подбора (например, «Поставщики - Поиск») открывается вкладкой
  // рядом с вкладкой, из которой его вызвали, а не поверх таблицы.
  // Окно подбора привязано к вкладке экрана, из которого его открыли
  // (ownerId), а не к активной вкладке: иначе щелчок по полю при открытом
  // окне подбора создавал вторую вкладку с тем же заголовком.
  // Повторный вызов переходит на уже открытую вкладку. Проверка идёт внутри
  // setTabs, иначе два вызова за один щелчок (заголовок поля и само поле)
  // добавляют две вкладки с одним id.
  function handleOpenLookup(
    ownerId: string,
    title: string,
    content: (close: () => void) => ReactNode,
  ) {
    const parent = tabs.find((t) => t.id === ownerId);
    if (!parent) return;
    const id = `${parent.id}:lookup:${title}`;
    setTabs((current) =>
      current.some((t) => t.id === id)
        ? current
        : [
            ...current,
            { id, title, menuItem: parent.menuItem, parentId: parent.id, content },
          ],
    );
    setActiveTabId(id);
  }

  function handleOpenProduct(product: Product) {
    const id = `product-${product.prd_id}`;
    const parts = [product.primary_code, product.description].filter(
      (part): part is string => Boolean(part && part.trim())
    );
    const title = `Товар - Управление : ${parts.join(" - ") || `#${product.prd_id}`}`;
    setTabs((current) =>
      current.some((t) => t.id === id)
        ? current
        : [...current, { id, title, menuItem: "Товар", productId: product.prd_id }],
    );
    setActiveTabId(id);
  }

  function handleNewProduct() {
    const id = "product-new";
    setTabs((current) =>
      current.some((t) => t.id === id)
        ? current
        : [...current, { id, title: "Товар - Управление : новый", menuItem: "Товар", productId: 0 }],
    );
    setActiveTabId(id);
  }

  function handleOpenUnit(unit: UnitSearchRow) {
    const id = `unit-${unit.id}`;
    const parts = [unit.code, unit.description].filter(
      (part): part is string => Boolean(part && part.trim())
    );
    const title = `Единица - Управление : ${parts.join(" - ") || `#${unit.id}`}`;
    setTabs((current) =>
      current.some((t) => t.id === id)
        ? current
        : [...current, { id, title, menuItem: "Единицы измерения", unitId: unit.id }],
    );
    setActiveTabId(id);
  }

  function handleNewUnit() {
    const id = "unit-new";
    setTabs((current) =>
      current.some((t) => t.id === id)
        ? current
        : [...current, { id, title: "Единица - Управление : новый", menuItem: "Единицы измерения", unitId: 0 }],
    );
    setActiveTabId(id);
  }

  function renderTab(tab: WorkspaceTab) {
    if (tab.content) {
      return tab.content(() => handleCloseTab(tab.id));
    }
    if (tab.productId !== undefined) {
      return (
        <ProductCardScreen productId={tab.productId} onClose={() => handleCloseTab(tab.id)} />
      );
    }
    if (tab.unitId !== undefined) {
      return (
        <UnitCardScreen
          unitId={tab.unitId}
          onClose={() => handleCloseTab(tab.id)}
          onOpenSearch={() => handleSelectItem("Единицы измерения")}
        />
      );
    }
    if (tab.menuItem === "Товар") {
      return (
        <ProductsScreen
          active={tab.id === activeTabId}
          onClose={() => handleCloseTab(tab.id)}
          onOpenProduct={handleOpenProduct}
          onNewProduct={handleNewProduct}
          onOpenLookup={(title, content) => handleOpenLookup(tab.id, title, content)}
        />
      );
    }
    if (tab.menuItem === "Единицы измерения") {
      return (
        <UnitsScreen
          active={tab.id === activeTabId}
          onClose={() => handleCloseTab(tab.id)}
          onOpenUnit={handleOpenUnit}
          onNewUnit={handleNewUnit}
        />
      );
    }
    return <StubScreen title={tab.title} />;
  }

  const activeTab = tabs.find((t) => t.id === activeTabId) ?? null;

  return (
    <>
      <Shell
        user={user}
        activeItem={activeTab?.menuItem ?? null}
        onSelectItem={handleSelectItem}
        onLogout={handleLogout}
        onOpenServer={() => setServerOpen(true)}
        serverHost={serverHost}
        forms={forms}
      >
        {user && (
          <Workspace
            tabs={tabs}
            activeTabId={activeTabId}
            onActivate={setActiveTabId}
            onClose={handleCloseTab}
            renderContent={renderTab}
          />
        )}
      </Shell>
      {!user && !checkingSession && <LoginDialog onSuccess={setUser} />}
      {user && serverOpen && (
        <ServerConnectDialog
          onClose={() => setServerOpen(false)}
          onConnected={() => window.location.reload()}
        />
      )}
    </>
  );
}
