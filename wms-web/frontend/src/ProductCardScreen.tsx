import { useEffect, useState } from "react";
import { fetchProductDetail, type ProductDetail } from "./api";
import {
  DeleteIcon,
  ExitIcon,
  HelpIcon,
  NewIcon,
  PrintIcon,
  ResetIcon,
} from "./ProductIcons";

type CardTab =
  | "general"
  | "extra"
  | "units"
  | "attributes"
  | "barcodes"
  | "validation"
  | "bond"
  | "formula";

const CARD_TABS: Array<{ id: CardTab; label: string }> = [
  { id: "general", label: "Общие сведения" },
  { id: "extra", label: "Дополнительно" },
  { id: "units", label: "Единицы измерения" },
  { id: "attributes", label: "Атрибуты" },
  { id: "barcodes", label: "Штрихкоды" },
  { id: "validation", label: "Скрипт проверки" },
  { id: "bond", label: "Возвратные товары/тара" },
  { id: "formula", label: "Формула" },
];

function errorText(err: unknown, fallback: string): string {
  return err instanceof Error ? err.message : fallback;
}

function text(value: string | number | null | undefined): string {
  return value === null || value === undefined ? "" : String(value);
}

function Row({
  label,
  value,
  width,
}: {
  label: string;
  value: string | number | null | undefined;
  width?: number;
}) {
  return (
    <label className="pc-field" style={width ? { width } : undefined}>
      <span className="ps-label">{label}</span>
      <input className="ps-input" value={text(value)} readOnly tabIndex={-1} />
    </label>
  );
}

function Flag({ label, checked }: { label: string; checked: boolean }) {
  return (
    <label className="ps-check pc-flag">
      <input type="checkbox" checked={checked} readOnly disabled tabIndex={-1} />
      <span>{label}</span>
    </label>
  );
}

// Экран «Товар - Управление» (только чтение): карточка товара с восемью
// вкладками, как в LVision. Открывается двойным щелчком по строке поиска.
export default function ProductCardScreen({
  productId,
  onClose,
}: {
  productId: number;
  onClose: () => void;
}) {
  const [activeTab, setActiveTab] = useState<CardTab>("general");
  const [detail, setDetail] = useState<ProductDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetchProductDetail(productId)
      .then((data) => {
        if (!cancelled) setDetail(data);
      })
      .catch((err) => {
        if (!cancelled) setError(errorText(err, "Не удалось загрузить карточку товара"));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [productId]);

  const general = detail?.general;

  function explainReadOnly(action: string) {
    setNotice(`«${action}»: изменение товара в wms-web недоступно — база только для чтения.`);
  }

  function renderGeneral() {
    if (!general) return null;
    return (
      <div className="pc-tab-body">
        <div className="pc-grid-3">
          <Row label="Код" value={general.primary_code} width={200} />
          <Row label="Альтернативный код" value={general.secondary_code} width={200} />
          <label className="pc-field pc-field--grow">
            <span className="ps-label">Шаблон товара</span>
            <input className="ps-input" value={text(general.item_template)} readOnly tabIndex={-1} />
          </label>
        </div>
        <div className="pc-grid-2">
          <Row label="Описание" value={general.description} width={280} />
          <div className="pc-inline">
            <label className="ps-check pc-flag">
              <input type="checkbox" checked={general.template_flag} readOnly disabled tabIndex={-1} />
              <span>Товарный шаблон</span>
            </label>
            <input className="ps-input pc-wide" value={text(general.product_template)} readOnly tabIndex={-1} />
          </div>
        </div>
        <div className="pc-grid-2">
          <Row label="Краткое описание" value={general.short_description} width={280} />
          <div />
        </div>
        <div className="pc-grid-3 pc-grid-3--top">
          <div className="pc-column">
            <Row label="Тип товара" value={general.item_type} width={280} />
            {/* Сверено с LVision по товару PRDTEST004 (prd_ID=5, те же данные):
                «Только детальное представление» — не отдельная колонка, а состояние,
                когда оба уровня (prd_UseWholeUnitLED и prd_UseExtInvLED) выключены
                (руководство, гл. 1 и гл. 4). «Контроль по аналитическому представлению»
                = prd_UseExtInvLED. «Не резервировать товар на контроль качества» в
                LVision отмечен при prd_AllocateQCStockLED = 1 — значит значение
                колонки в этой базе хранится в смысле «не резервировать». */}
            <Flag
              label="Только детальное представление"
              checked={!general.use_whole_unit && !general.use_ext_inv}
            />
            <Flag label="Контроль по аналитическому представлению" checked={general.use_ext_inv} />
            <Flag label="Не резервировать товар на контроль качества" checked={general.allocate_qc_stock} />
            <Flag label="Комплекты товаров (наборы)" checked={general.keep_kit_inv} />
            <Flag label="Исключить из учтенного запаса" checked={general.no_account_stock} />
          </div>
          <div className="pc-column">
            <span className="ps-label">&nbsp;</span>
            <Flag label="Упаковочный материал" checked={general.packing_material} />
            <Flag label="Неактивный" checked={general.inactive} />
            <Flag label="Возвращаемый" checked={general.bond} />
            <Flag label="Разрешить свободные атрибуты" checked={general.allow_free_stock_attr} />
            <Flag label="Контроль номеров партий" checked={general.lot_controlled} />
            <Flag label="Контроль вариантов" checked={general.variant_controlled} />
            <Flag label="Автоматически генерировать код вариантов" checked={general.var_code_generate} />
            <Row label="Счетчик вариантов" value={general.variant_seq} width={200} />
          </div>
        </div>
        <div className="pc-section">
          <div className="pc-section__title">Владельцы товара</div>
          <div className="pc-table-wrap">
            <table className="pc-table" aria-label="Владельцы товара">
              <thead>
                <tr>
                  <th>Владельцы товара</th>
                </tr>
              </thead>
              <tbody>
                {detail.owners.length === 0 && (
                  <tr>
                    <td className="pc-table__empty">Нет записей</td>
                  </tr>
                )}
                {detail.owners.map((owner) => (
                  <tr key={owner.id}>
                    <td>{owner.label}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  function renderExtra() {
    if (!detail) return null;
    const extra = detail.extra;
    return (
      <div className="pc-tab-body">
        <div className="pc-grid-2 pc-grid-2--wide">
          <div className="pc-column">
            <Flag label="Сохранять задания отбора в единицах отгрузки (SU)" checked={extra.keep_pick_tasks_in_su} />
            <Flag label="Размещать с учетом FIFO" checked={extra.put_by_fifo} />
            <Flag label="Размещать в зону ячеек отбора" checked={extra.try_put_in_picking_sector} />
            <Flag label="Игнорировать альтернативные единицы при слиянии запаса" checked={extra.merge_dif_alt_qty} />
          </div>
        </div>
        <div className="pc-section">
          <div className="pc-section__title">Складские комплексы</div>
          <div className="pc-table-wrap">
            <table className="pc-table" aria-label="Складские комплексы">
              <thead>
                <tr>
                  <th>Складской комплекс</th>
                  <th>Отслеживание Сер. Номера</th>
                  <th>Количество SN по верхнему типу упаковки</th>
                  <th>Track SN by SSCC</th>
                  <th>Резервный запас</th>
                  <th>Процент блокирования</th>
                  <th>Цена единицы отгрузки</th>
                  <th>Период пересмотра повторных заказов</th>
                  <th>Ожидаемое время поступления прихода</th>
                  <th>Единица пополнения</th>
                  <th>Мин. количество пополнения</th>
                </tr>
              </thead>
              <tbody>
                {detail.ls_rows.length === 0 && (
                  <tr>
                    <td className="pc-table__empty" colSpan={11}>
                      Нет записей
                    </td>
                  </tr>
                )}
                {detail.ls_rows.map((row) => (
                  <tr key={row.id}>
                    <td>{row.logistic_site}</td>
                    <td className="pc-table__center">{row.track_serial ? "☑" : "☐"}</td>
                    <td className="pc-table__center">{row.sn_top_pack ? "☑" : "☐"}</td>
                    <td className="pc-table__center">{row.sn_per_sscc ? "☑" : "☐"}</td>
                    <td className="pc-table__num">{text(row.safety_stock)}</td>
                    <td className="pc-table__num">{text(row.retention_percent)}</td>
                    <td className="pc-table__num">{text(row.ship_price)}</td>
                    <td className="pc-table__num">{text(row.reorder_review_period)}</td>
                    <td className="pc-table__num">{text(row.po_lead_time)}</td>
                    <td>{text(row.replenishment_unit)}</td>
                    <td className="pc-table__num">{text(row.replenishment_qty)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  function renderUnits() {
    if (!detail) return null;
    return (
      <div className="pc-tab-body pc-tab-body--split">
        <div className="pc-tree">
          <div className="pc-tree__title">Иерархия типов упаковки</div>
          <div className="pc-tree__item">{general?.primary_code ?? `#${productId}`}</div>
        </div>
        <div className="pc-table-wrap pc-table-wrap--grow">
          <table className="pc-table" aria-label="Единицы измерения товара">
            <thead>
              <tr>
                <th>Код</th>
                <th>Описание</th>
                <th>Способ использования единицы</th>
                <th>Минимальная единица</th>
              </tr>
            </thead>
            <tbody>
              {detail.units.length === 0 && (
                <tr>
                  <td className="pc-table__empty" colSpan={4}>
                    Нет записей
                  </td>
                </tr>
              )}
              {detail.units.map((unit) => (
                <tr key={unit.id}>
                  <td>{text(unit.code)}</td>
                  <td>{text(unit.label)}</td>
                  <td>{text(unit.use_level)}</td>
                  <td>{unit.is_minimum ? "Минимальная единица" : ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  function renderAttributes() {
    if (!detail) return null;
    return (
      <div className="pc-tab-body">
        <div className="pc-section">
          <div className="pc-section__title">Атрибуты</div>
          <div className="pc-table-wrap">
            <table className="pc-table" aria-label="Атрибуты товара">
              <thead>
                <tr>
                  <th>Код</th>
                  <th>Описание</th>
                  <th>Значение</th>
                  <th>Приоритеты</th>
                  <th>Обязательный для хранения</th>
                  <th>Не использовать для размещения</th>
                </tr>
              </thead>
              <tbody>
                {detail.attributes.length === 0 && (
                  <tr>
                    <td className="pc-table__empty" colSpan={6}>
                      Нет записей
                    </td>
                  </tr>
                )}
                {detail.attributes.map((row) => (
                  <tr key={row.id}>
                    <td>{text(row.code)}</td>
                    <td>{text(row.label)}</td>
                    <td>{row.value_label ? `${text(row.value)} - ${row.value_label}` : text(row.value)}</td>
                    <td className="pc-table__num">{text(row.order)}</td>
                    <td className="pc-table__center">{row.required_for_storage ? "☑" : "☐"}</td>
                    <td className="pc-table__center">{row.not_for_putting ? "☑" : "☐"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div className="pc-section">
          <div className="pc-section__title">Атрибуты хранения</div>
          <div className="pc-table-wrap">
            <table className="pc-table" aria-label="Атрибуты хранения товара">
              <thead>
                <tr>
                  <th>Код</th>
                  <th>Описание</th>
                  <th>Допускается несколько значений</th>
                  <th>Уникальное для единицы</th>
                  <th>Использовать в вариантах</th>
                  <th>Использовать в партиях</th>
                  <th>Использовать в учёте запаса</th>
                  <th>Использовать в расширенном учёте</th>
                  <th>Приоритеты</th>
                </tr>
              </thead>
              <tbody>
                {detail.stock_attributes.length === 0 && (
                  <tr>
                    <td className="pc-table__empty" colSpan={9}>
                      Нет записей
                    </td>
                  </tr>
                )}
                {detail.stock_attributes.map((row) => (
                  <tr key={row.id}>
                    <td>{text(row.code)}</td>
                    <td>{text(row.label)}</td>
                    <td className="pc-table__center">{row.multiple_values ? "☑" : "☐"}</td>
                    <td className="pc-table__center">{row.unique_per_cu ? "☑" : "☐"}</td>
                    <td className="pc-table__center">{row.use_in_variant ? "☑" : "☐"}</td>
                    <td className="pc-table__center">{row.use_in_lot ? "☑" : "☐"}</td>
                    <td className="pc-table__center">{row.use_in_inv ? "☑" : "☐"}</td>
                    <td className="pc-table__center">{row.use_in_extra_inv ? "☑" : "☐"}</td>
                    <td className="pc-table__num">{text(row.policy_priority)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  function renderBarcodes() {
    if (!detail) return null;
    return (
      <div className="pc-tab-body">
        <div className="pc-section">
          <div className="pc-section__title">Штрихкоды</div>
          <div className="pc-table-wrap">
            <table className="pc-table" aria-label="Штрихкоды товара">
              <thead>
                <tr>
                  <th>Штрихкод</th>
                  <th>Тип штрихкода</th>
                  <th>Тип упаковки товара</th>
                  <th>Коэффициент</th>
                  <th>Примечание</th>
                  <th>Использовать в контейнере</th>
                </tr>
              </thead>
              <tbody>
                {detail.barcodes.length === 0 && (
                  <tr>
                    <td className="pc-table__empty" colSpan={6}>
                      Нет записей
                    </td>
                  </tr>
                )}
                {detail.barcodes.map((row) => (
                  <tr key={row.id}>
                    <td>{text(row.barcode)}</td>
                    <td>{text(row.barcode_type)}</td>
                    <td>{text(row.unit)}</td>
                    <td className="pc-table__num">{text(row.multiplier)}</td>
                    <td>{text(row.memo)}</td>
                    <td className="pc-table__center">{row.use_in_cont_label ? "☑" : "☐"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div className="pc-section">
          <div className="pc-section__title">Поставщики</div>
          <div className="pc-table-wrap">
            <table className="pc-table" aria-label="Поставщики товара">
              <thead>
                <tr>
                  <th>Поставщики</th>
                  <th>Код</th>
                  <th>Описание товара</th>
                </tr>
              </thead>
              <tbody>
                {detail.suppliers.length === 0 && (
                  <tr>
                    <td className="pc-table__empty" colSpan={3}>
                      Нет записей
                    </td>
                  </tr>
                )}
                {detail.suppliers.map((row) => (
                  <tr key={row.id}>
                    <td>{row.supplier}</td>
                    <td>{text(row.product_code)}</td>
                    <td>{text(row.product_description)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  function renderValidation() {
    if (!detail) return null;
    return (
      <div className="pc-tab-body">
        <div className="pc-inline pc-inline--gap">
          <button type="button" className="pc-button" onClick={() => explainReadOnly("Сброс")}>
            Сброс
          </button>
          <button type="button" className="pc-button" disabled>
            Утверждение
          </button>
          <Flag label="Использовать локальные установки" checked={detail.validation.use_local} />
        </div>
        <textarea
          className="pc-textarea"
          aria-label="Скрипт проверки товара"
          value={text(detail.validation.script)}
          readOnly
        />
      </div>
    );
  }

  function renderBond() {
    if (!detail) return null;
    return (
      <div className="pc-tab-body">
        <div className="pc-section">
          <div className="pc-section__title">Возвратные товары/тара</div>
          <div className="pc-table-wrap">
            <table className="pc-table" aria-label="Возвратные товары и тара">
              <thead>
                <tr>
                  <th>Товар</th>
                  <th>Количество</th>
                  <th>Количество тары</th>
                  <th>Тип упаковки</th>
                </tr>
              </thead>
              <tbody>
                {detail.bonds.length === 0 && (
                  <tr>
                    <td className="pc-table__empty" colSpan={4}>
                      Нет записей
                    </td>
                  </tr>
                )}
                {detail.bonds.map((row) => (
                  <tr key={row.id}>
                    <td>{row.product}</td>
                    <td className="pc-table__num">{text(row.quantity)}</td>
                    <td className="pc-table__num">{text(row.bond_quantity)}</td>
                    <td>{text(row.unit)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div className="pc-section">
          <div className="pc-section__title">Заменители товаров</div>
          <div className="pc-table-wrap">
            <table className="pc-table" aria-label="Заменители товаров">
              <thead>
                <tr>
                  <th>Товар</th>
                  <th>Количество заменяемого товара</th>
                  <th>Количество товара замены</th>
                  <th>Приоритеты</th>
                  <th>Use attributes</th>
                </tr>
              </thead>
              <tbody>
                {detail.substitutes.length === 0 && (
                  <tr>
                    <td className="pc-table__empty" colSpan={5}>
                      Нет записей
                    </td>
                  </tr>
                )}
                {detail.substitutes.map((row) => (
                  <tr key={row.id}>
                    <td>{row.product}</td>
                    <td className="pc-table__num">{text(row.replaced_qty)}</td>
                    <td className="pc-table__num">{text(row.substitute_qty)}</td>
                    <td className="pc-table__num">{text(row.priority)}</td>
                    <td className="pc-table__center">{row.use_attributes ? "☑" : "☐"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  function renderFormula() {
    if (!detail) return null;
    return (
      <div className="pc-tab-body">
        <Row label="Формула" value={detail.formula.lot_formula} />
        <Row label="Счетчик" value={detail.formula.lot_seq} />
        <Row label="Справочное значение счетчика" value={detail.formula.lot_last_seq_ref_val} />
      </div>
    );
  }

  function renderTab() {
    if (loading && !detail) return <div className="pc-message">Загрузка…</div>;
    if (error) return <div className="pc-message pc-message--error">{error}</div>;
    switch (activeTab) {
      case "general":
        return renderGeneral();
      case "extra":
        return renderExtra();
      case "units":
        return renderUnits();
      case "attributes":
        return renderAttributes();
      case "barcodes":
        return renderBarcodes();
      case "validation":
        return renderValidation();
      case "bond":
        return renderBond();
      default:
        return renderFormula();
    }
  }

  return (
    <section className="product-card" aria-label="Товар - Управление">
      <div className="ps-toolbar" role="toolbar" aria-label="Команды экрана Товар - Управление">
        <button type="button" className="ps-tool" onClick={() => explainReadOnly("Внести изменения")}>
          <NewIcon />
          <span>Внести изменения</span>
        </button>
        <button type="button" className="ps-tool" onClick={() => explainReadOnly("Сброс")}>
          <ResetIcon />
          <span>Сброс</span>
        </button>
        <button type="button" className="ps-tool" onClick={() => explainReadOnly("Печать")}>
          <PrintIcon />
          <span>Печать</span>
        </button>
        <button type="button" className="ps-tool" onClick={() => explainReadOnly("Помощь")}>
          <HelpIcon />
          <span>Помощь</span>
        </button>
        <button type="button" className="ps-tool" onClick={onClose}>
          <ExitIcon />
          <span>Выход</span>
        </button>
        <button type="button" className="ps-tool ps-tool--icon" onClick={() => explainReadOnly("Удалить")}>
          <DeleteIcon />
          <span className="visually-hidden">Удалить</span>
          <span className="ps-caret" aria-hidden="true" />
        </button>
      </div>

      {notice && (
        <div className="ps-notice ps-notice--info" role="status">
          <span className="ps-notice__text">{notice}</span>
          <button
            type="button"
            className="ps-notice__close"
            aria-label="Скрыть сообщение"
            onClick={() => setNotice(null)}
          >
            ×
          </button>
        </div>
      )}

      <div className="ps-tabs-row">
        <div className="ps-filter-tabs" role="tablist" aria-label="Разделы карточки товара">
          {CARD_TABS.map((tab) => {
            const active = tab.id === activeTab;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                id={`pc-tab-${tab.id}`}
                aria-selected={active}
                aria-controls="pc-panel"
                className={`ps-filter-tab${active ? " ps-filter-tab--active" : ""}`}
                onClick={() => setActiveTab(tab.id)}
              >
                {tab.label}
              </button>
            );
          })}
        </div>
      </div>

      <div
        className="pc-panel"
        id="pc-panel"
        role="tabpanel"
        aria-labelledby={`pc-tab-${activeTab}`}
      >
        {renderTab()}
      </div>
    </section>
  );
}
