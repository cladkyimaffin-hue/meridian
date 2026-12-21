import { useState } from "react";
import { logout, type LoginResponse } from "./api";
import LoginDialog from "./LoginDialog";
import ProductsScreen from "./ProductsScreen";
import Shell from "./Shell";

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

export default function App() {
  const [user, setUser] = useState<LoginResponse | null>(null);
  const [activeItem, setActiveItem] = useState<string | null>(null);

  async function handleLogout() {
    try {
      await logout();
    } catch {
      // Сервер мог быть недоступен — локально выходим в любом случае.
    }
    setUser(null);
    setActiveItem(null);
  }

  function handleSelectItem(item: string) {
    if (!user) return;
    setActiveItem(item);
  }

  return (
    <>
      <Shell
        user={user}
        activeItem={activeItem}
        onSelectItem={handleSelectItem}
        onLogout={handleLogout}
      >
        {user && activeItem === "Товар" && <ProductsScreen />}
        {user && activeItem && activeItem !== "Товар" && <StubScreen title={activeItem} />}
      </Shell>
      {!user && <LoginDialog onSuccess={setUser} />}
    </>
  );
}
