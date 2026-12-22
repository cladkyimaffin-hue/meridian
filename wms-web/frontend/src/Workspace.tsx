import type { ReactNode } from "react";

export interface WorkspaceTab {
  id: string;
  title: string;
  menuItem: string;
  productId?: number;
  /** Окно подбора живёт вкладкой внутри своей основной вкладки. */
  parentId?: string;
  content?: (close: () => void) => ReactNode;
}

// Рабочее поле главного окна: полоса вкладок и области открытых окон.
// Неактивные вкладки остаются смонтированными (скрыты через hidden), чтобы
// при переключении не терять введённые фильтры и позицию в прокрутке.
export default function Workspace({
  tabs,
  activeTabId,
  onActivate,
  onClose,
  renderContent,
}: {
  tabs: WorkspaceTab[];
  activeTabId: string | null;
  onActivate: (id: string) => void;
  onClose: (id: string) => void;
  renderContent: (tab: WorkspaceTab) => ReactNode;
}) {
  return (
    <div className="workspace">
      <div className="workspace__tabs" role="tablist" aria-label="Открытые окна">
        {tabs.map((tab, index) => {
          const active = tab.id === activeTabId;
          return (
            <div
              key={tab.id}
              role="presentation"
              className={`workspace-tab${active ? " workspace-tab--active" : ""}`}
            >
              <button
                type="button"
                role="tab"
                id={`workspace-tab-${index}`}
                aria-selected={active}
                aria-controls={`workspace-panel-${index}`}
                className="workspace-tab__label"
                title={tab.title}
                onClick={() => onActivate(tab.id)}
              >
                <span className="workspace-tab__icon" aria-hidden="true" />
                <span className="workspace-tab__title">{tab.title}</span>
              </button>
              <button
                type="button"
                className="workspace-tab__close"
                title={`Закрыть «${tab.title}»`}
                aria-label={`Закрыть «${tab.title}»`}
                onClick={() => onClose(tab.id)}
              >
                ×
              </button>
            </div>
          );
        })}
        <span className="workspace__tabs-spacer" />
        {tabs.length > 0 && (
          <button
            type="button"
            className="workspace__close"
            title="Закрыть активное окно"
            aria-label="Закрыть активное окно"
            onClick={() => {
              if (activeTabId) onClose(activeTabId);
            }}
          >
            ×
          </button>
        )}
      </div>
      <div className="workspace__body">
        {tabs.map((tab, index) => {
          const active = tab.id === activeTabId;
          return (
            <div
              key={tab.id}
              id={`workspace-panel-${index}`}
              role="tabpanel"
              aria-labelledby={`workspace-tab-${index}`}
              className="workspace__panel"
              hidden={!active}
            >
              {renderContent(tab)}
            </div>
          );
        })}
      </div>
    </div>
  );
}
