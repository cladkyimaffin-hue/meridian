import { useEffect, useState } from "react";
import { fetchMe, fetchServerState, logout, type LoginResponse } from "./api";
import LoginDialog from "./LoginDialog";
import ProductCardScreen from "./ProductCardScreen";
import ProductsScreen from "./ProductsScreen";
import ServerConnectDialog from "./ServerConnectDialog";
import Shell from "./Shell";
import type { Product } from "./api";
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
  return { id: item, title: item, menuItem: item };
}

export default function App() {
  const [user, setUser] = useState<LoginResponse | null>(null);
  const [checkingSession, setCheckingSession] = useState(true);
  const [tabs, setTabs] = useState<WorkspaceTab[]>([]);
  const [activeTabId, setActiveTabId] = useState<string | null>(null);
  const [serverOpen, setServerOpen] = useState(false);
  const [serverHost, setServerHost] = useState("");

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
  }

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
    const next = tabs.filter((t) => t.id !== id);
    setTabs(next);
    if (activeTabId === id) {
      const neighbor = next[index] ?? next[index - 1] ?? null;
      setActiveTabId(neighbor ? neighbor.id : null);
    }
  }

  function handleOpenProduct(product: Product) {
    const id = `product-${product.prd_id}`;
    const parts = [product.primary_code, product.description].filter(
      (part): part is string => Boolean(part && part.trim())
    );
    const title = `Товар - Управление : ${parts.join(" - ") || `#${product.prd_id}`}`;
    if (!tabs.some((t) => t.id === id)) {
      setTabs([...tabs, { id, title, menuItem: "Товар", productId: product.prd_id }]);
    }
    setActiveTabId(id);
  }

  function renderTab(tab: WorkspaceTab) {
    if (tab.productId !== undefined) {
      return (
        <ProductCardScreen productId={tab.productId} onClose={() => handleCloseTab(tab.id)} />
      );
    }
    if (tab.menuItem === "Товар") {
      return (
        <ProductsScreen
          onClose={() => handleCloseTab(tab.id)}
          onOpenProduct={handleOpenProduct}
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
