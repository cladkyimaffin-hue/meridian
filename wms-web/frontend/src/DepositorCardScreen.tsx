import { useEffect, useState } from "react";
import {
  fetchDepositorDetail,
  type DepositorDetail,
  type DictionaryOption,
} from "./api";
import { Field, Flag, SelectField, errorText } from "./CardFields";
import {
  DeleteIcon,
  ExitIcon,
  HelpIcon,
  PrintIcon,
  ResetIcon,
  SaveIcon,
} from "./ProductIcons";
import { Toast, ToastStack } from "./Toasts";

// «Владельцы товара - Управление»: карточка владельца товара по образцу
// серверного клиента (скриншот LVision). Верхний ряд вкладок — группы
// атрибутов владельца, второй — вкладки раздела «Расход». Заполнена только
// вкладка «Общие сведения»: код, компания, тип расходного заказа, признаки,
// памятка и таблица размещения. База LV_MERIDIAN читается, поэтому
// «Сохранить» пока только сообщает об этом.

const VARIANTS = [
  "Общие сведения",
  "Атрибуты хранения",
  "Атрибуты расходного заказа",
  "Атрибуты прихода",
  "Атрибуты возврата товара",
  "Атрибуты заказа на поставку",
  "Атрибуты товара",
];

const GROUPS = [
  "Задержка исполнения",
  "Маршрутизация",
  "Формат штрих кода",
  "Шаблоны штрихкодов SSCC",
  "Скрипт проверки",
  "Атрибуты контейнера",
  "Атрибуты",
  "Расход",
];

const FLAGS: Array<{ key: string; label: string }> = [
  { key: "generate_sscc", label: "Автоматически генерировать номер SSCC" },
  { key: "forbid_new_receipt_lines", label: "Запретить прием новых товаров в ожидаемых приходах" },
  { key: "print_pallet_label", label: "Напечатать паллетную этикетку" },
  { key: "forbid_new_return_lines", label: "Forbid receipt of new items in returns" },
  { key: "create_putaway_task", label: "Создать задания на размещение при приеме товара" },
  { key: "allow_duplicate_barcodes", label: "Разрешить повторение штрих-кодов товаров" },
  { key: "find_put_location_on_creation", label: "Создавать задания размещения с ячейкой назначения" },
  { key: "use_order_line_in_return", label: "Копировать строку заказа в строку возврата" },
  { key: "check_sn_quantity", label: "Проверка количества серийных номеров" },
  { key: "check_sn_quantity_out", label: "Проверка количества ушедших серийных номеров" },
  { key: "retain_mixed_by_content", label: "Оставлять смешанные паллеты на контроль качества" },
  { key: "propose_receipt_alt_unit", label: "Использовать приемку в альтернативных единицах по умолчанию" },
  { key: "forbid_transfer_reserved", label: "Prohibit transfer of reserved stock" },
  { key: "confirm_backorder", label: "Разрешить перемещение товарного запаса в зарезерв. палл" },
  { key: "confirm_new_shipment", label: "Подтверждать новый расходный заказ" },
  { key: "receipt_retention", label: "Оставлять приемку на контроле качества" },
];

const LOCATION_COLUMNS = [
  "Складской комплекс",
  "Зона приемки товара",
  "Место возвратов",
  "Место отбора",
  "Сценарий размещения",
  "Приоритет ячейки как приоритет задания отбора",
];

function emptyDetail(): DepositorDetail {
  const flags: Record<string, boolean> = {};
  for (const flag of FLAGS) flags[flag.key] = false;
  return {
    id: 0,
    code: null,
    company_id: null,
    company: null,
    order_type_id: null,
    order_type: null,
    memo: null,
    validation: null,
    flags,
    companies: [],
    order_types: [],
  };
}

export default function DepositorCardScreen({
  depositorId,
  onClose,
}: {
  depositorId: number;
  onClose: () => void;
}) {
  // Активна ровно одна вкладка: верхний и нижний ряды не связаны друг с другом.
  const [activeTab, setActiveTab] = useState<string>(VARIANTS[0]);
  const [detail, setDetail] = useState<DepositorDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetchDepositorDetail(depositorId > 0 ? depositorId : 0)
      .then((card) => {
        if (cancelled) return;
        setDetail(card);
        setDirty(false);
      })
      .catch((err) => {
        if (!cancelled) setError(errorText(err, "Не удалось загрузить карточку владельца товара"));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [depositorId]);

  function update<K extends keyof DepositorDetail>(key: K, value: DepositorDetail[K]) {
    setDetail((current) => (current ? { ...current, [key]: value } : current));
    setDirty(true);
  }

  function updateFlag(key: string, value: boolean) {
    setDetail((current) =>
      current ? { ...current, flags: { ...current.flags, [key]: value } } : current,
    );
    setDirty(true);
  }

  function companyOptions(): DictionaryOption[] {
    return detail?.companies ?? [];
  }

  function renderGeneral() {
    if (!detail) return null;
    const orderTypes = detail.order_types ?? [];
    return (
      <div className="dc-page">
        <div className="pc-grid-3">
          <Field
            label="Код"
            value={detail.code}
            onChange={(value) => update("code", value)}
          />
          <label className="pc-field" title="dep_CompanyID">
            <span className="ps-label">Компания</span>
            <div className="dc-link">
              {detail.company_id === null ? (
                <input
                  className="ps-input"
                  value=""
                  readOnly
                  aria-label="Компания"
                />
              ) : (
                <select
                  className="ps-input"
                  aria-label="Компания"
                  value={String(detail.company_id)}
                  onChange={(event) => {
                    const id = event.target.value ? Number(event.target.value) : null;
                    const found = companyOptions().find((option) => option.id === id);
                    setDetail((current) =>
                      current
                        ? { ...current, company_id: id, company: found?.label ?? null }
                        : current,
                    );
                    setDirty(true);
                  }}
                >
                  {companyOptions().map((option) => (
                    <option key={option.id} value={option.id}>
                      {option.label}
                    </option>
                  ))}
                </select>
              )}
              <button
                type="button"
                className="dc-link__arrow"
                aria-label="Очистить компанию"
                onClick={() => {
                  update("company_id", null);
                  update("company", null);
                }}
              >
                ×
              </button>
            </div>
          </label>
          <SelectField
            label="Тип расходного заказа"
            value={detail.order_type_id}
            options={orderTypes}
            onChange={(value) => update("order_type_id", value)}
          />
        </div>

        <div className="dc-checks">
          {FLAGS.map((flag) => (
            <Flag
              key={flag.key}
              label={flag.label}
              checked={Boolean(detail.flags[flag.key])}
              onChange={(checked) => updateFlag(flag.key, checked)}
            />
          ))}
        </div>

        <label className="pc-field dc-memo">
          <span className="ps-label">Памятка/заметки</span>
          <textarea
            className="ps-input"
            rows={4}
            value={detail.memo ?? ""}
            onChange={(event) => update("memo", event.target.value)}
          />
        </label>

        <div className="dc-locations">
          <table className="pc-table" aria-label="Размещение товара владельца">
            <thead>
              <tr>
                {LOCATION_COLUMNS.map((column) => (
                  <th key={column}>{column}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr>
                <td className="dc-locations__marker">*</td>
                {LOCATION_COLUMNS.slice(1).map((column) => (
                  <td key={column} />
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  const general = activeTab === VARIANTS[0];

  return (
    <section className="product-card dc-screen" aria-label="Владельцы товара - Управление">
      <div className="ps-toolbar" role="toolbar" aria-label="Команды окна Владельцы товара - Управление">
        <button
          type="button"
          className="ps-tool"
          onClick={() => {
            if (!dirty) {
              setNotice("Изменений нет — сохранять нечего.");
              return;
            }
            setNotice("Сохранение владельца товара пока не реализовано: база справочника доступна только на чтение.");
          }}
        >
          <SaveIcon />
          <span>Сохранить</span>
          <span className="ps-caret" aria-hidden="true" />
        </button>
        <button
          type="button"
          className="ps-tool"
          onClick={() => setNotice("Удаление записи пока не реализовано: база справочника доступна только на чтение.")}
        >
          <DeleteIcon />
          <span>Удалить</span>
        </button>
        <button
          type="button"
          className="ps-tool"
          onClick={() => {
            setDirty(false);
            setNotice("Изменения сброшены.");
          }}
        >
          <ResetIcon />
          <span>Сброс</span>
        </button>
        <button
          type="button"
          className="ps-tool"
          onClick={() => setNotice("Справка по справочнику владельцев товара: docs/modules/00-shell-login.md")}
        >
          <HelpIcon />
          <span>Помощь</span>
        </button>
        <button type="button" className="ps-tool" onClick={onClose}>
          <ExitIcon />
          <span>Выход</span>
        </button>
        <button type="button" className="ps-tool ps-tool--icon" aria-label="Печать">
          <PrintIcon />
          <span className="visually-hidden">Печать</span>
          <span className="ps-caret" aria-hidden="true" />
        </button>
      </div>

      <ToastStack>
        {notice && <Toast text={notice} onClose={() => setNotice(null)} />}
      </ToastStack>

      <div className="dc-tabs" role="tablist" aria-label="Группы атрибутов владельца">
        {GROUPS.map((label) => (
          <button
            key={label}
            type="button"
            role="tab"
            aria-selected={label === activeTab}
            className={`ps-filter-tab${label === activeTab ? " ps-filter-tab--active" : ""}`}
            onClick={() => setActiveTab(label)}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="dc-tabs dc-tabs--sub" role="tablist" aria-label="Разделы владельца товара">
        {VARIANTS.map((label) => (
          <button
            key={label}
            type="button"
            role="tab"
            aria-selected={label === activeTab}
            className={`ps-filter-tab${label === activeTab ? " ps-filter-tab--active" : ""}`}
            onClick={() => setActiveTab(label)}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="pc-panel" role="tabpanel" aria-label="Раздел карточки владельца товара">
        {loading && <p className="dc-empty">Загрузка…</p>}
        {!loading && error && <p className="dc-empty dc-empty--error">{error}</p>}
        {!loading && !error && general && renderGeneral()}
        {!loading && !error && !general && (
          <p className="dc-empty">Раздел в разработке.</p>
        )}
      </div>
    </section>
  );
}
