import { useEffect, useState } from "react";
import {
  createDepositor,
  deleteDepositor,
  fetchDepositorDetail,
  saveDepositor,
  type DepositorDetail,
  type DepositorLocationRow,
  type DepositorSavePayload,
  type DepositorOrderAttributeRow,
  type DepositorStockAttributeRow,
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
// памятка и таблица размещения. Вкладка «Атрибуты хранения» — список
// атрибутов хранения владельца (LV_DepositorStockAttribute), «Атрибуты
// расходного заказа» — те же атрибуты с признаками «Обязательный» и
// «Использовать значение по умолчанию» (LV_DepositorOrderAttribute).
// «Сохранить» пишет LV_Depositor и строки этих таблиц одной транзакцией.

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

type LocationRow = DepositorLocationRow & { key: number };

let locationRowKey = 0;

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
    location_rows: [],
    stock_attribute_rows: [],
    stock_attributes: [],
    order_attribute_rows: [],
    logistic_sites: [],
    receipt_locations: [],
    return_locations: [],
    picking_locations: [],
    putaway_scenarios: [],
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
  const [rows, setRows] = useState<LocationRow[]>([]);
  const [saving, setSaving] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetchDepositorDetail(depositorId > 0 ? depositorId : 0)
      .then((card) => {
        if (cancelled) return;
        setDetail(card);
        setRows((card.location_rows ?? []).map((row) => ({ ...row, key: ++locationRowKey })));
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
  }, [depositorId, reloadKey]);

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

  // Таблица размещения: строка со звёздочкой добавляет пустую строку со списками.
  function addLocationRow() {
    setRows((current) => [
      ...current,
      {
        key: ++locationRowKey,
        id: 0,
        logistic_site_id: null,
        logistic_site: null,
        receipt_location_id: null,
        receipt_location: null,
        return_location_id: null,
        return_location: null,
        picking_location_id: null,
        picking_location: null,
        putaway_scenario_id: null,
        putaway_scenario: null,
        leave_picking_priority: false,
      },
    ]);
    setDirty(true);
  }

  function updateRow(key: number, patch: Partial<LocationRow>) {
    setRows((current) =>
      current.map((row) => (row.key === key ? { ...row, ...patch } : row)),
    );
    setDirty(true);
  }

  function payloadFrom(card: DepositorDetail): DepositorSavePayload {
    return {
      code: card.code,
      company_id: card.company_id,
      order_type_id: card.order_type_id,
      memo: card.memo,
      validation: card.validation,
      flags: card.flags,
      location_rows: rows.map((row) => ({
        id: row.id > 0 ? row.id : null,
        logistic_site_id: row.logistic_site_id,
        receipt_location_id: row.receipt_location_id,
        return_location_id: row.return_location_id,
        picking_location_id: row.picking_location_id,
        putaway_scenario_id: row.putaway_scenario_id,
        leave_picking_priority: row.leave_picking_priority,
      })),
      stock_attribute_rows: (card.stock_attribute_rows ?? []).map((row) => ({
        id: row.id > 0 ? row.id : null,
        attribute_id: row.attribute_id,
      })),
      order_attribute_rows: (card.order_attribute_rows ?? []).map((row) => ({
        id: row.id > 0 ? row.id : null,
        attribute_id: row.attribute_id,
        required: row.required,
        use_default_value: row.use_default_value,
      })),
    };
  }

  function applyCard(card: DepositorDetail) {
    setDetail(card);
    setRows((card.location_rows ?? []).map((row) => ({ ...row, key: ++locationRowKey })));
  }

  async function handleSave() {
    if (!detail || saving) return;
    if (!dirty) {
      setNotice("Изменений нет — сохранять нечего.");
      return;
    }
    const code = (detail.code ?? "").trim();
    if (!code) {
      setNotice("Укажите код владельца товара — без него сохранение невозможно.");
      return;
    }
    setSaving(true);
    try {
      if (detail.id > 0) {
        applyCard(await saveDepositor(detail.id, payloadFrom(detail)));
        setNotice("Карточка сохранена.");
      } else {
        applyCard(await createDepositor(payloadFrom(detail)));
        setNotice("Владелец товара создан.");
      }
      setDirty(false);
    } catch (err) {
      setNotice(errorText(err, "Не удалось сохранить владельца товара"));
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete() {
    if (!detail || saving) return;
    if (detail.id <= 0) {
      onClose();
      return;
    }
    const label = detail.code ?? `#${detail.id}`;
    if (!window.confirm(`Удалить владельца товара «${label}»?`)) return;
    setSaving(true);
    try {
      await deleteDepositor(detail.id);
      onClose();
    } catch (err) {
      setNotice(errorText(err, "Не удалось удалить владельца товара"));
    } finally {
      setSaving(false);
    }
  }

  // Вкладка «Атрибуты хранения»: строки списка и звёздочка для новой строки.
  function setStockAttributeRows(next: DepositorStockAttributeRow[]) {
    setDetail((current) =>
      current ? { ...current, stock_attribute_rows: next } : current,
    );
    setDirty(true);
  }

  function addStockAttributeRow() {
    if (!detail) return;
    setStockAttributeRows([
      ...detail.stock_attribute_rows,
      { id: 0, attribute_id: null, label: null },
    ]);
  }

  // Вкладка «Атрибуты расходного заказа»: атрибут и два признака.
  function setOrderAttributeRows(next: DepositorOrderAttributeRow[]) {
    setDetail((current) =>
      current ? { ...current, order_attribute_rows: next } : current,
    );
    setDirty(true);
  }

  function addOrderAttributeRow() {
    if (!detail) return;
    setOrderAttributeRows([
      ...detail.order_attribute_rows,
      {
        id: 0,
        attribute_id: null,
        label: null,
        required: false,
        use_default_value: false,
      },
    ]);
  }

  function locationSelect(
    key: number,
    label: string,
    value: number | null,
    options: DictionaryOption[],
    patch: (value: number | null) => Partial<LocationRow>,
  ) {
    return (
      <td>
        <select
          className="ps-input dc-locations__select"
          aria-label={label}
          value={value === null ? "" : String(value)}
          onChange={(event) => {
            const next = event.target.value ? Number(event.target.value) : null;
            updateRow(key, patch(next));
          }}
        >
          <option value="">—</option>
          {options.map((option) => (
            <option key={option.id} value={option.id}>
              {option.label}
            </option>
          ))}
        </select>
      </td>
    );
  }

  function companyOptions(): DictionaryOption[] {
    return detail?.companies ?? [];
  }

  function renderGeneral() {
    if (!detail) return null;
    const orderTypes = detail.order_types ?? [];
    const logisticSites = detail.logistic_sites ?? [];
    const receiptLocations = detail.receipt_locations ?? [];
    const returnLocations = detail.return_locations ?? [];
    const pickingLocations = detail.picking_locations ?? [];
    const putawayScenarios = detail.putaway_scenarios ?? [];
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
                <th className="dc-locations__marker" aria-label="Строка" />
                {LOCATION_COLUMNS.map((column) => (
                  <th key={column}>{column}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.key}>
                  <td className="dc-locations__marker" />
                  {locationSelect(row.key, "Складской комплекс", row.logistic_site_id, logisticSites, (id) => ({ logistic_site_id: id }))}
                  {locationSelect(row.key, "Зона приемки товара", row.receipt_location_id, receiptLocations, (id) => ({ receipt_location_id: id }))}
                  {locationSelect(row.key, "Место возвратов", row.return_location_id, returnLocations, (id) => ({ return_location_id: id }))}
                  {locationSelect(row.key, "Место отбора", row.picking_location_id, pickingLocations, (id) => ({ picking_location_id: id }))}
                  {locationSelect(row.key, "Сценарий размещения", row.putaway_scenario_id, putawayScenarios, (id) => ({ putaway_scenario_id: id }))}
                  <td className="dc-locations__marker">
                    <input
                      type="checkbox"
                      aria-label="Приоритет ячейки как приоритет задания отбора"
                      checked={row.leave_picking_priority}
                      onChange={(event) =>
                        updateRow(row.key, { leave_picking_priority: event.target.checked })
                      }
                    />
                  </td>
                </tr>
              ))}
              <tr>
                <td className="dc-locations__marker">
                  <button
                    type="button"
                    className="dc-locations__add"
                    aria-label="Добавить строку размещения"
                    title="Добавить строку"
                    onClick={addLocationRow}
                  >
                    *
                  </button>
                </td>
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

  function renderStockAttributes() {
    if (!detail) return null;
    const options = detail.stock_attributes ?? [];
    const stockRows = detail.stock_attribute_rows ?? [];
    return (
      <div className="dc-page">
        <div className="dc-locations">
          <table className="pc-table" aria-label="Атрибуты хранения владельца">
            <thead>
              <tr>
                <th className="dc-locations__marker" aria-label="Строка" />
                <th>Атрибут хранения</th>
                <th className="dc-locations__marker" aria-label="Удаление строки" />
              </tr>
            </thead>
            <tbody>
              {stockRows.map((row, index) => (
                <tr key={row.id > 0 ? `id-${row.id}` : `new-${index}`}>
                  <td className="dc-locations__marker" />
                  <td>
                    <select
                      className="ps-input dc-locations__select"
                      aria-label="Атрибут хранения"
                      value={row.attribute_id === null ? "" : String(row.attribute_id)}
                      onChange={(event) => {
                        const id = event.target.value ? Number(event.target.value) : null;
                        const found = options.find((option) => option.id === id);
                        setStockAttributeRows(
                          stockRows.map((item, itemIndex) =>
                            itemIndex === index
                              ? { ...item, attribute_id: id, label: found?.label ?? null }
                              : item,
                          ),
                        );
                      }}
                    >
                      <option value="">—</option>
                      {options.map((option) => (
                        <option key={option.id} value={option.id}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="dc-locations__marker">
                    <button
                      type="button"
                      className="dc-locations__add"
                      aria-label="Удалить атрибут хранения"
                      title="Удалить строку"
                      onClick={() =>
                        setStockAttributeRows(stockRows.filter((_, itemIndex) => itemIndex !== index))
                      }
                    >
                      ×
                    </button>
                  </td>
                </tr>
              ))}
              <tr>
                <td className="dc-locations__marker">
                  <button
                    type="button"
                    className="dc-locations__add"
                    aria-label="Добавить атрибут хранения"
                    title="Добавить строку"
                    onClick={addStockAttributeRow}
                  >
                    *
                  </button>
                </td>
                <td />
                <td className="dc-locations__marker" />
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  function renderOrderAttributes() {
    if (!detail) return null;
    const options = detail.stock_attributes ?? [];
    const orderRows = detail.order_attribute_rows ?? [];
    const stockRows = detail.stock_attribute_rows ?? [];
    const updateOrder = (
      index: number,
      patch: Partial<DepositorOrderAttributeRow>,
    ) =>
      setOrderAttributeRows(
        orderRows.map((item, itemIndex) =>
          itemIndex === index ? { ...item, ...patch } : item,
        ),
      );
    return (
      <div className="dc-page">
        <section className="dc-level" aria-label="Уровень заголовка">
          <div className="dc-level__title">Уровень заголовка</div>
          <div className="dc-level__tables">
            <div className="dc-locations">
              <table
                className="pc-table"
                aria-label="Атрибуты расходного заказа, уровень заголовка"
              >
                <thead>
                  <tr>
                    <th className="dc-locations__marker" aria-label="Строка" />
                    <th>Атрибуты расходного заказа</th>
                    <th>Обязательный для заказа</th>
                    <th className="dc-locations__marker" aria-label="Удаление строки" />
                  </tr>
                </thead>
                <tbody>
                  {orderRows.map((row, index) => (
                    <tr key={row.id > 0 ? `h-${row.id}` : `h-new-${index}`}>
                      <td className="dc-locations__marker" />
                      <td>
                        <select
                          className="ps-input dc-locations__select"
                          aria-label="Атрибут расходного заказа"
                          value={row.attribute_id === null ? "" : String(row.attribute_id)}
                          onChange={(event) => {
                            const id = event.target.value ? Number(event.target.value) : null;
                            const found = options.find((option) => option.id === id);
                            updateOrder(index, { attribute_id: id, label: found?.label ?? null });
                          }}
                        >
                          <option value="">—</option>
                          {options.map((option) => (
                            <option key={option.id} value={option.id}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td className="dc-locations__marker">
                        <input
                          type="checkbox"
                          aria-label="Обязательный для заказа"
                          checked={row.required}
                          onChange={(event) => updateOrder(index, { required: event.target.checked })}
                        />
                      </td>
                      <td className="dc-locations__marker">
                        <button
                          type="button"
                          className="dc-locations__add"
                          aria-label="Удалить атрибут расходного заказа"
                          title="Удалить строку"
                          onClick={() =>
                            setOrderAttributeRows(orderRows.filter((_, itemIndex) => itemIndex !== index))
                          }
                        >
                          ×
                        </button>
                      </td>
                    </tr>
                  ))}
                  <tr>
                    <td className="dc-locations__marker">
                      <button
                        type="button"
                        className="dc-locations__add"
                        aria-label="Добавить атрибут расходного заказа"
                        title="Добавить строку"
                        onClick={addOrderAttributeRow}
                      >
                        *
                      </button>
                    </td>
                    <td />
                    <td />
                    <td className="dc-locations__marker" />
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <section className="dc-level" aria-label="Детальный уровень">
          <div className="dc-level__title">Детальный уровень</div>
          <div className="dc-level__tables">
            <div className="dc-locations">
              <table
                className="pc-table"
                aria-label="Атрибуты хранения, детальный уровень"
              >
                <thead>
                  <tr>
                    <th className="dc-locations__marker" aria-label="Строка" />
                    <th>Атрибуты хранения</th>
                    <th className="dc-locations__marker" aria-label="Удаление строки" />
                  </tr>
                </thead>
                <tbody>
                  {stockRows.map((row, index) => (
                    <tr key={row.id > 0 ? `d-${row.id}` : `d-new-${index}`}>
                      <td className="dc-locations__marker" />
                      <td>
                        <select
                          className="ps-input dc-locations__select"
                          aria-label="Атрибут хранения"
                          value={row.attribute_id === null ? "" : String(row.attribute_id)}
                          onChange={(event) => {
                            const id = event.target.value ? Number(event.target.value) : null;
                            const found = options.find((option) => option.id === id);
                            setStockAttributeRows(
                              stockRows.map((item, itemIndex) =>
                                itemIndex === index
                                  ? { ...item, attribute_id: id, label: found?.label ?? null }
                                  : item,
                              ),
                            );
                          }}
                        >
                          <option value="">—</option>
                          {options.map((option) => (
                            <option key={option.id} value={option.id}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td className="dc-locations__marker">
                        <button
                          type="button"
                          className="dc-locations__add"
                          aria-label="Удалить атрибут хранения"
                          title="Удалить строку"
                          onClick={() =>
                            setStockAttributeRows(stockRows.filter((_, itemIndex) => itemIndex !== index))
                          }
                        >
                          ×
                        </button>
                      </td>
                    </tr>
                  ))}
                  <tr>
                    <td className="dc-locations__marker">
                      <button
                        type="button"
                        className="dc-locations__add"
                        aria-label="Добавить атрибут хранения"
                        title="Добавить строку"
                        onClick={addStockAttributeRow}
                      >
                        *
                      </button>
                    </td>
                    <td />
                    <td className="dc-locations__marker" />
                  </tr>
                </tbody>
              </table>
            </div>

            <div className="dc-locations">
              <table
                className="pc-table"
                aria-label="Атрибуты расходного заказа, детальный уровень"
              >
                <thead>
                  <tr>
                    <th className="dc-locations__marker" aria-label="Строка" />
                    <th>Атрибуты расходного заказа</th>
                    <th>Обязательный для заказа</th>
                    <th>Значение по умолчанию</th>
                    <th className="dc-locations__marker" aria-label="Удаление строки" />
                  </tr>
                </thead>
                <tbody>
                  {orderRows.map((row, index) => (
                    <tr key={row.id > 0 ? `d-${row.id}` : `d-new-${index}`}>
                      <td className="dc-locations__marker" />
                      <td>
                        <select
                          className="ps-input dc-locations__select"
                          aria-label="Атрибут расходного заказа"
                          value={row.attribute_id === null ? "" : String(row.attribute_id)}
                          onChange={(event) => {
                            const id = event.target.value ? Number(event.target.value) : null;
                            const found = options.find((option) => option.id === id);
                            updateOrder(index, { attribute_id: id, label: found?.label ?? null });
                          }}
                        >
                          <option value="">—</option>
                          {options.map((option) => (
                            <option key={option.id} value={option.id}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td className="dc-locations__marker">
                        <input
                          type="checkbox"
                          aria-label="Обязательный для заказа"
                          checked={row.required}
                          onChange={(event) => updateOrder(index, { required: event.target.checked })}
                        />
                      </td>
                      <td className="dc-locations__marker">
                        <input
                          type="checkbox"
                          aria-label="Значение по умолчанию"
                          checked={row.use_default_value}
                          onChange={(event) =>
                            updateOrder(index, { use_default_value: event.target.checked })
                          }
                        />
                      </td>
                      <td className="dc-locations__marker">
                        <button
                          type="button"
                          className="dc-locations__add"
                          aria-label="Удалить атрибут расходного заказа"
                          title="Удалить строку"
                          onClick={() =>
                            setOrderAttributeRows(orderRows.filter((_, itemIndex) => itemIndex !== index))
                          }
                        >
                          ×
                        </button>
                      </td>
                    </tr>
                  ))}
                  <tr>
                    <td className="dc-locations__marker">
                      <button
                        type="button"
                        className="dc-locations__add"
                        aria-label="Добавить атрибут расходного заказа"
                        title="Добавить строку"
                        onClick={addOrderAttributeRow}
                      >
                        *
                      </button>
                    </td>
                    <td />
                    <td />
                    <td />
                    <td className="dc-locations__marker" />
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </section>
      </div>
    );
  }

  const general = activeTab === VARIANTS[0];
  const stockAttributes = activeTab === VARIANTS[1];
  const orderAttributes = activeTab === VARIANTS[2];

  return (
    <section className="product-card dc-screen" aria-label="Владельцы товара - Управление">
      <div className="ps-toolbar" role="toolbar" aria-label="Команды окна Владельцы товара - Управление">
        <button
          type="button"
          className="ps-tool"
          onClick={handleSave}
        >
          <SaveIcon />
          <span>Сохранить</span>
          <span className="ps-caret" aria-hidden="true" />
        </button>
        <button
          type="button"
          className="ps-tool"
          onClick={handleDelete}
        >
          <DeleteIcon />
          <span>Удалить</span>
        </button>
        <button
          type="button"
          className="ps-tool"
          onClick={() => {
            setReloadKey((key) => key + 1);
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
        {!loading && !error && stockAttributes && renderStockAttributes()}
        {!loading && !error && orderAttributes && renderOrderAttributes()}
        {!loading && !error && !general && !stockAttributes && !orderAttributes && (
          <p className="dc-empty">Раздел в разработке.</p>
        )}
      </div>
    </section>
  );
}
