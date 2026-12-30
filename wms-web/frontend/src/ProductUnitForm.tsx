import { useEffect, useRef, useState } from "react";
import {
  createProductUnit,
  fetchProductUnit,
  fetchUnitDetail,
  saveProductUnit,
  type DictionaryOption,
  OPEN_UNIT_EVENT,
  type ProductDictionaries,
  type ProductUnitDetail,
  type ProductUnitExtra,
  type ProductUnitGeneral,
  type ProductUnitHierarchyRow,
  type ProductUnitPackType,
  type ProductUnitRow,
  type ProductUnitSavePayload,
} from "./api";
import { Field, Flag, SelectField, errorText, text, toInteger, toNumber } from "./CardFields";
import { ExitIcon, HelpIcon, NewIcon, ResetIcon } from "./ProductIcons";
import { Toast, ToastStack } from "./Toasts";

type UnitTab = "general" | "extra" | "pack";

const UNIT_TABS: Array<{ id: UnitTab; label: string }> = [
  { id: "general", label: "Общие сведения" },
  { id: "extra", label: "Дополнительно" },
  { id: "pack", label: "Параметры типа упаковки" },
];

function emptyUnit(): ProductUnitDetail {
  return {
    general: {
      itu_id: 0,
      unit_id: null,
      unit: null,
      use_level_id: null,
      use_level: null,
      alternate_stock: false,
      is_minimum: false,
      is_ship: false,
      is_order_default: false,
      is_receiving_default: false,
      is_balance: false,
      is_porder_default: false,
      is_min_receiving: false,
      is_input: false,
      record_per_unit: false,
      record_in_trans_type_id: null,
      record_in_trans_type: null,
    },
    extra: {
      pick_whole: false,
      pick_from_stock: false,
      qty_not_defaulted: false,
      stock_control: false,
      var_upper_limit: null,
      var_lower_limit: null,
      var_percent: false,
      use_as_net_weight: false,
      variable_dead_weight: false,
      exceed_order_limit: null,
    },
    pack_type: {
      container: false,
      sscc_code: null,
      stowage_factor: null,
      length: null,
      width: null,
      height: null,
      length_unit_id: null,
      volume: null,
      volume_unit_id: null,
      geometry_id: null,
      empty_dimensions: false,
      dead_weight: null,
      net_weight: null,
      weight_unit_id: null,
    },
    hierarchy: [],
  };
}

// Форма «Единицы измерения - Управление» (013): три вкладки, иерархия
// типов упаковки. Сохранение — одна транзакция (LV_ItemUnit + LV_ItemPackType
// + LV_ItemPackTypeHierarchy), решение о записи 2026-12-23/24.
export default function ProductUnitForm({
  productId,
  unitId,
  units,
  dictionaries,
  ensureProductId,
  onNavigate,
  onClose,
  onSaved,
}: {
  productId: number;
  unitId: number;
  units: ProductUnitRow[];
  dictionaries: ProductDictionaries;
  ensureProductId: () => Promise<number>;
  onNavigate: (unitId: number) => void;
  onClose: () => void;
  onSaved: (notice: string) => void;
}) {
  const [activeTab, setActiveTab] = useState<UnitTab>("general");
  const [form, setForm] = useState<ProductUnitDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [dirty, setDirty] = useState(false);
  const [hierSel, setHierSel] = useState<number | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [exitMenu, setExitMenu] = useState(false);
  const exitRef = useRef<HTMLDivElement | null>(null);
  const unitFillToken = useRef(0);
  const unitInfo = useRef(new Map<number, { code: string | null; description: string | null }>());

  useEffect(() => {
    if (!exitMenu) return;
    function onDocMouseDown(event: MouseEvent) {
      if (exitRef.current && !exitRef.current.contains(event.target as Node)) {
        setExitMenu(false);
      }
    }
    document.addEventListener("mousedown", onDocMouseDown);
    return () => document.removeEventListener("mousedown", onDocMouseDown);
  }, [exitMenu]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    const promise =
      unitId > 0 ? fetchProductUnit(productId, unitId) : Promise.resolve(emptyUnit());
    promise
      .then((unit) => {
        if (cancelled) return;
        setForm(unit);
        setDirty(false);
        setHierSel(null);
      })
      .catch((err) => {
        if (!cancelled) setError(errorText(err, "Не удалось загрузить единицу товара"));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [productId, unitId, reloadKey]);

  function updateGeneral<K extends keyof ProductUnitGeneral>(key: K, value: ProductUnitGeneral[K]) {
    setForm((current) =>
      current ? { ...current, general: { ...current.general, [key]: value } } : current
    );
    setDirty(true);
  }

  function updateExtra<K extends keyof ProductUnitExtra>(key: K, value: ProductUnitExtra[K]) {
    setForm((current) =>
      current ? { ...current, extra: { ...current.extra, [key]: value } } : current
    );
    setDirty(true);
  }

  function updatePack<K extends keyof ProductUnitPackType>(key: K, value: ProductUnitPackType[K]) {
    setForm((current) =>
      current ? { ...current, pack_type: { ...current.pack_type, [key]: value } } : current
    );
    setDirty(true);
  }

  // Выбор единицы в 013 автоподставляет способ использования и признаки
  // хранения из справочника (VERIFIED 2026-12-29): все вендорские строки
  // LV_ItemUnit.itu_UseLevelID = 1 («Иерархия типов упаковки»); «Единица
  // хранения» и номер SSCC берутся из LV_StandardPackType выбранной единицы
  // (BOX: SSCC 2, PCS: кода нет — признак снимается). Только при выборе
  // пользователем, не при загрузке сохранённой единицы товара.
  async function handleUnitChange(value: number | null) {
    updateGeneral("unit_id", value);
    const token = ++unitFillToken.current;
    if (value === null) {
      updateGeneral("use_level_id", null);
      updatePack("container", false);
      updatePack("sscc_code", null);
      return;
    }
    try {
      const unit = await fetchUnitDetail(value);
      if (unitFillToken.current !== token) return;
      unitInfo.current.set(value, {
        code: unit.general.code,
        description: unit.general.description,
      });
      const hasSscc = unit.pack_type.container && unit.pack_type.sscc_code !== null;
      setForm((current) =>
        current
          ? {
              ...current,
              general: { ...current.general, use_level_id: 1, alternate_stock: false },
              pack_type: {
                ...current.pack_type,
                container: hasSscc,
                sscc_code: hasSscc ? unit.pack_type.sscc_code : null,
              },
            }
          : current
      );
      setDirty(true);
    } catch (err) {
      if (unitFillToken.current === token) {
        setNotice(errorText(err, "Не удалось прочитать единицу измерения"));
      }
    }
  }

  // Двойной щелчок по списку «Единица» открывает собственное окно единицы
  // (021) вкладкой рабочей области — как в оригинале (INFERRED 2026-12-29).
  function openUnitCard() {
    if (!form || form.general.unit_id === null) return;
    const id = form.general.unit_id;
    const info = unitInfo.current.get(id);
    const option = dictionaries.units.find((unit) => unit.id === id);
    window.dispatchEvent(
      new CustomEvent(OPEN_UNIT_EVENT, {
        detail: {
          id,
          code: info?.code ?? null,
          description: info?.description ?? option?.label ?? null,
        },
      })
    );
  }

  // *-строка иерархии материализуется при выборе единицы; ключ строки — index,
  // чтобы DOM-инпут и фокус сохранялись при превращении черновика в строку.
  function updateHierarchy(index: number, patch: Partial<ProductUnitHierarchyRow>) {
    setForm((current) => {
      if (!current) return current;
      const rows = current.hierarchy.map((row, rowIndex) =>
        rowIndex === index ? { ...row, ...patch } : row
      );
      if (index === current.hierarchy.length) {
        rows.push({
          id: -Date.now(),
          child_item_unit_id: null,
          child: null,
          quantity: 1,
          layers: null,
          ...patch,
        });
      }
      return { ...current, hierarchy: rows };
    });
    setDirty(true);
  }

  function childOptions(rowIndex: number): DictionaryOption[] {
    if (!form) return [];
    return units
      .filter(
        (unit) =>
          unit.id !== unitId &&
          !form.hierarchy.some(
            (row, index) => index !== rowIndex && row.child_item_unit_id === unit.id
          )
      )
      .map((unit) => ({
        id: unit.id,
        label: unit.label ? `${text(unit.code)} - ${unit.label}` : text(unit.code),
      }));
  }

  function removeHierarchy(index: number) {
    setForm((current) =>
      current
        ? { ...current, hierarchy: current.hierarchy.filter((_, i) => i !== index) }
        : current
    );
    setDirty(true);
  }

  async function handleSave() {
    if (!form) return;
    const general = form.general;
    if (general.unit_id === null) {
      setNotice("Выберите единицу");
      return;
    }
    if (general.use_level_id === null) {
      setNotice("Выберите способ использования единицы");
      return;
    }
    for (const row of form.hierarchy) {
      if (row.child_item_unit_id === null || row.quantity === null || row.quantity <= 0) {
        setNotice("Заполните единицу и количество в иерархии типов упаковки");
        return;
      }
    }
    const payload: ProductUnitSavePayload = {
      unit_id: general.unit_id,
      use_level_id: general.use_level_id,
      alternate_stock: general.alternate_stock,
      is_minimum: general.is_minimum,
      is_ship: general.is_ship,
      is_order_default: general.is_order_default,
      is_receiving_default: general.is_receiving_default,
      is_balance: general.is_balance,
      is_porder_default: general.is_porder_default,
      is_min_receiving: general.is_min_receiving,
      is_input: general.is_input,
      record_per_unit: general.record_per_unit,
      record_in_trans_type_id: general.record_per_unit ? general.record_in_trans_type_id : null,
      pick_whole: form.extra.pick_whole,
      pick_from_stock: form.extra.pick_from_stock,
      qty_not_defaulted: form.extra.qty_not_defaulted,
      stock_control: form.extra.stock_control,
      var_upper_limit: form.extra.var_upper_limit,
      var_lower_limit: form.extra.var_lower_limit,
      var_percent: form.extra.var_percent,
      use_as_net_weight: form.extra.use_as_net_weight,
      variable_dead_weight: form.extra.variable_dead_weight,
      exceed_order_limit: form.extra.exceed_order_limit,
      pack_type: form.pack_type,
      hierarchy: form.hierarchy.map((row) => ({
        child_item_unit_id: row.child_item_unit_id as number,
        quantity: row.quantity as number,
        layers: row.layers,
      })),
    };
    try {
      if (unitId > 0) {
        await saveProductUnit(productId, unitId, payload);
        onSaved("Единица сохранена");
      } else {
        // На несохранённом товаре окно открыто сразу (как в оригинале):
        // сначала создаётся товар, затем его единица.
        let targetProductId = productId;
        let productCreated = false;
        if (targetProductId <= 0) {
          try {
            targetProductId = await ensureProductId();
            productCreated = true;
          } catch (err) {
            setNotice(errorText(err, "Не удалось создать товар"));
            return;
          }
        }
        await createProductUnit(targetProductId, payload);
        onSaved(productCreated ? "Товар создан, единица добавлена" : "Единица создана");
      }
    } catch (err) {
      setNotice(errorText(err, "Не удалось сохранить единицу товара"));
    }
  }

  const unitIndex = units.findIndex((unit) => unit.id === unitId);
  const canNavigate = unitId > 0 && unitIndex >= 0 && units.length > 1;

  function navigateTo(index: number) {
    if (!canNavigate || index < 0 || index >= units.length || index === unitIndex) return;
    if (dirty && !window.confirm("Закрыть форму без сохранения?")) return;
    onNavigate(units[index].id);
  }

  function handleReset() {
    setReloadKey((key) => key + 1);
  }

  function handleClose() {
    if (dirty && !window.confirm("Закрыть форму без сохранения?")) return;
    onClose();
  }

  function renderGeneral() {
    if (!form) return null;
    const general = form.general;
    const pack = form.pack_type;
    // Синяя полоса иерархии: «Иерархия типов упаковки - <имя единицы>»
    // (скриншот оригинала 013 с выбранной BOX, VERIFIED 2026-12-29).
    const unitOption =
      general.unit_id !== null
        ? dictionaries.units.find((unit) => unit.id === general.unit_id)
        : undefined;
    const unitName = unitOption?.label?.trim() ?? "";
    const barText = unitOption
      ? unitName
        ? `Иерархия типов упаковки - ${unitName}`
        : "Иерархия типов упаковки"
      : "";
    const hierarchyDraft: ProductUnitHierarchyRow = {
      id: 0,
      child_item_unit_id: null,
      child: null,
      quantity: null,
      layers: null,
    };
    const hierarchyRows = [...form.hierarchy, hierarchyDraft];
    return (
      <div className="pc-tab-body">
        <div className="pu-general">
          <div className="pu-general__left">
            <div onDoubleClick={openUnitCard}>
              <SelectField
                label="Единица"
                value={general.unit_id}
                options={dictionaries.units}
                width={170}
                hint="Двойной щелчок открывает карточку единицы (021)"
                onChange={handleUnitChange}
              />
            </div>
            <SelectField
              label="Способ использования единицы измерения"
              value={general.use_level_id}
              options={dictionaries.unit_use_levels}
              width={170}
              onChange={(value) => updateGeneral("use_level_id", value)}
            />
            <Flag
              label="Держать на складе"
              checked={general.alternate_stock}
              disabled={general.use_level_id === 1}
              hint="Недоступно при способе использования «Иерархия типов упаковки» (013)"
              onChange={(checked) => updateGeneral("alternate_stock", checked)}
            />
            <fieldset className="pc-group pu-group">
              <legend className="pc-group__title">
                <Flag
                  label="Ввести на единицу"
                  checked={general.record_per_unit}
                  onChange={(checked) => updateGeneral("record_per_unit", checked)}
                />
              </legend>
              <SelectField
                label="Тип складской операции"
                value={general.record_in_trans_type_id}
                options={dictionaries.transaction_types}
                width={170}
                disabled={!general.record_per_unit}
                hint="Доступно только при признаке «Ввести на единицу» (013)"
                onChange={(value) => updateGeneral("record_in_trans_type_id", value)}
              />
            </fieldset>
          </div>
          <fieldset className="pc-group pu-flags">
            <Flag
              label="Минимальная единица"
              checked={general.is_minimum}
              onChange={(checked) => updateGeneral("is_minimum", checked)}
            />
            <Flag
              label="Единица отгрузки"
              checked={general.is_ship}
              onChange={(checked) => updateGeneral("is_ship", checked)}
            />
            <Flag
              label="По умолчанию в расходном зак"
              checked={general.is_order_default}
              onChange={(checked) => updateGeneral("is_order_default", checked)}
            />
            <Flag
              label="По умолчанию в приходе"
              checked={general.is_receiving_default}
              onChange={(checked) => updateGeneral("is_receiving_default", checked)}
            />
            <Flag
              label="Единица баланса склада"
              checked={general.is_balance}
              onChange={(checked) => updateGeneral("is_balance", checked)}
            />
            <Flag
              label="По умолчанию в заказе на пост"
              checked={general.is_porder_default}
              onChange={(checked) => updateGeneral("is_porder_default", checked)}
            />
            <Flag
              label="Наименьшая единица в приход"
              checked={general.is_min_receiving}
              onChange={(checked) => updateGeneral("is_min_receiving", checked)}
            />
            <Flag
              label="Входной тип упаковки"
              checked={general.is_input}
              onChange={(checked) => updateGeneral("is_input", checked)}
            />
          </fieldset>
        </div>
        <fieldset className="pc-group pu-storage">
          <legend className="pc-group__title">
            <Flag
              label="Единица хранения"
              checked={pack.container}
              onChange={(checked) => updatePack("container", checked)}
            />
          </legend>
          <div className="pu-storage__row">
            <Field
              label="Номер SSCC"
              value={pack.sscc_code}
              width={150}
              disabled={!pack.container}
              hint="Доступно только при признаке «Единица хранения» (013)"
              onChange={(value) => updatePack("sscc_code", toInteger(value))}
            />
            <Field
              label="Коэффициент укладки"
              value={pack.stowage_factor}
              width={150}
              disabled={!pack.container}
              hint="Доступно только при признаке «Единица хранения» (013)"
              onChange={(value) => updatePack("stowage_factor", toInteger(value))}
            />
          </div>
        </fieldset>
        <div className="pu-hierarchy">
          <div className="uc-conv__bar pu-hierarchy__bar">{barText}</div>
          <div className="uc-conv__wrap pu-hierarchy__wrap">
            <table className="pc-table uc-conv__table" aria-label="Иерархия типов упаковки">
              <thead>
                <tr>
                  <th className="pc-table__marker" aria-label="Маркер строки" />
                  <th>Единица</th>
                  <th>Количество</th>
                  <th>Уровни</th>
                </tr>
              </thead>
              <tbody>
                {hierarchyRows.map((row, index) => {
                  const isDraft = index === form.hierarchy.length;
                  return (
                    <tr
                      key={index}
                      onClick={() => {
                        if (!isDraft) setHierSel(index);
                      }}
                    >
                      <td
                        className="pc-table__marker"
                        tabIndex={isDraft ? -1 : 0}
                        aria-label={isDraft ? "Новая строка" : "Маркер строки"}
                        onClick={() => {
                          if (!isDraft) setHierSel(index);
                        }}
                        onKeyDown={(event) => {
                          if (!isDraft && event.key === "Delete") {
                            event.preventDefault();
                            removeHierarchy(index);
                            setHierSel(null);
                          }
                        }}
                      >
                        {isDraft ? "*" : hierSel === index ? "▶" : ""}
                      </td>
                      <td>
                        <select
                          className="ps-grid-select"
                          aria-label="Единица"
                          value={row.child_item_unit_id ?? ""}
                          onChange={(event) => {
                            const childId = event.target.value
                              ? Number(event.target.value)
                              : null;
                            const option = childOptions(index).find((o) => o.id === childId);
                            updateHierarchy(index, {
                              child_item_unit_id: childId,
                              child: option?.label ?? null,
                            });
                          }}
                        >
                          <option value="" />
                          {childOptions(index).map((option) => (
                            <option key={option.id} value={option.id}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td>
                        <input
                          className="ps-grid-input uc-conv__num"
                          aria-label="Количество"
                          inputMode="decimal"
                          value={row.quantity ?? ""}
                          onChange={(event) =>
                            updateHierarchy(index, { quantity: toNumber(event.target.value) })
                          }
                        />
                      </td>
                      <td>
                        <input
                          className="ps-grid-input uc-conv__num"
                          aria-label="Уровни"
                          inputMode="numeric"
                          value={row.layers ?? ""}
                          onChange={(event) =>
                            updateHierarchy(index, { layers: toInteger(event.target.value) })
                          }
                        />
                      </td>
                    </tr>
                  );
                })}
                {[0, 1].map((filler) => (
                  <tr key={`filler-${filler}`} className="pc-table__filler" aria-hidden="true">
                    <td className="pc-table__marker">&nbsp;</td>
                    <td>&nbsp;</td>
                    <td>&nbsp;</td>
                    <td>&nbsp;</td>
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
    if (!form) return null;
    const extra = form.extra;
    return (
      <div className="pc-tab-body">
        <div className="pc-grid-3 pc-grid-3--top">
          <div className="pc-column">
            <Flag
              label="Отбирать целыми упаковками"
              checked={extra.pick_whole}
              onChange={(checked) => updateExtra("pick_whole", checked)}
            />
            <Flag
              label="Отбор из ячеек хранения"
              checked={extra.pick_from_stock}
              onChange={(checked) => updateExtra("pick_from_stock", checked)}
            />
            <Flag
              label="Не отображать количество по умолчанию в RF"
              checked={extra.qty_not_defaulted}
              onChange={(checked) => updateExtra("qty_not_defaulted", checked)}
            />
            <Flag
              label="Использовать как вес нетто"
              checked={extra.use_as_net_weight}
              onChange={(checked) => updateExtra("use_as_net_weight", checked)}
            />
            <Flag
              label="Нестандартная тара"
              checked={extra.variable_dead_weight}
              onChange={(checked) => updateExtra("variable_dead_weight", checked)}
            />
          </div>
          <div className="pc-column">
            <Flag
              label="Использовать для управления запасом"
              checked={extra.stock_control}
              onChange={(checked) => updateExtra("stock_control", checked)}
            />
            <Field
              label="Верхний предел отклонения"
              value={extra.var_upper_limit}
              width={180}
              disabled={!extra.stock_control}
              onChange={(value) => updateExtra("var_upper_limit", toNumber(value))}
            />
            <Field
              label="Нижний предел отклонения"
              value={extra.var_lower_limit}
              width={180}
              disabled={!extra.stock_control}
              onChange={(value) => updateExtra("var_lower_limit", toNumber(value))}
            />
            <Flag
              label="Отклонение в процентах"
              checked={extra.var_percent}
              disabled={!extra.stock_control}
              onChange={(checked) => updateExtra("var_percent", checked)}
            />
            <Field
              label="Ограничение на превышение количества в расходном заказе"
              value={extra.exceed_order_limit}
              width={180}
              onChange={(value) => updateExtra("exceed_order_limit", toNumber(value))}
            />
          </div>
        </div>
      </div>
    );
  }

  function renderPack() {
    if (!form) return null;
    const pack = form.pack_type;
    return (
      <div className="pc-tab-body">
        <div className="pc-grid-3">
          <Field
            label="Длина"
            value={pack.length}
            width={110}
            onChange={(value) => updatePack("length", toNumber(value))}
          />
          <Field
            label="Ширина"
            value={pack.width}
            width={110}
            onChange={(value) => updatePack("width", toNumber(value))}
          />
          <Field
            label="Высота"
            value={pack.height}
            width={110}
            onChange={(value) => updatePack("height", toNumber(value))}
          />
          <SelectField
            label="Единица длины"
            value={pack.length_unit_id}
            options={dictionaries.length_units}
            width={160}
            onChange={(value) => updatePack("length_unit_id", value)}
          />
        </div>
        <div className="pc-grid-3">
          <Field
            label="Объем"
            value={pack.volume}
            width={110}
            onChange={(value) => updatePack("volume", toNumber(value))}
          />
          <SelectField
            label="Единица объема"
            value={pack.volume_unit_id}
            options={dictionaries.volume_units}
            width={160}
            onChange={(value) => updatePack("volume_unit_id", value)}
          />
          <SelectField
            label="Форма"
            value={pack.geometry_id}
            options={dictionaries.geometries}
            width={200}
            onChange={(value) => updatePack("geometry_id", value)}
          />
        </div>
        <div className="pc-grid-3">
          <Field
            label="Вес нетто"
            value={pack.net_weight}
            width={110}
            onChange={(value) => updatePack("net_weight", toNumber(value))}
          />
          <Field
            label="Вес упаковки"
            value={pack.dead_weight}
            width={110}
            onChange={(value) => updatePack("dead_weight", toNumber(value))}
          />
          <SelectField
            label="Единица веса"
            value={pack.weight_unit_id}
            options={dictionaries.weight_units}
            width={160}
            onChange={(value) => updatePack("weight_unit_id", value)}
          />
        </div>
        <Flag
          label="Размеры пустой упаковки"
          checked={pack.empty_dimensions}
          onChange={(checked) => updatePack("empty_dimensions", checked)}
        />
      </div>
    );
  }

  function renderTab() {
    if (loading && !form) return <div className="pc-message">Загрузка…</div>;
    if (error) return <div className="pc-message pc-message--error">{error}</div>;
    if (!form) return null;
    switch (activeTab) {
      case "general":
        return renderGeneral();
      case "extra":
        return renderExtra();
      default:
        return renderPack();
    }
  }

  const title = "Единицы измерения - Управление";

  return (
    <div className="lk-overlay">
      <section
        className="lk-window pu-window"
        role="dialog"
        aria-modal="true"
        aria-label="Единицы измерения - Управление"
      >
        <div className="lk-title">
          <span className="lk-title__text">{title}</span>
          <button
            type="button"
            className="lk-title__close"
            aria-label="Закрыть"
            onClick={handleClose}
          >
            ×
          </button>
        </div>
        <div className="ps-toolbar" role="toolbar" aria-label="Команды формы единицы">
          <button type="button" className="ps-tool" onClick={handleSave}>
            <NewIcon />
            <span>Сохранить</span>
          </button>
          <button type="button" className="ps-tool" onClick={handleReset}>
            <ResetIcon />
            <span>Сброс</span>
          </button>
          <button
            type="button"
            className="ps-tool"
            onClick={() =>
              setNotice("Справка по единицам измерения товара: docs/modules/01-product.md")
            }
          >
            <HelpIcon />
            <span>Помощь</span>
          </button>
          <div className="pu-exit" ref={exitRef}>
            <button type="button" className="ps-tool" onClick={handleClose}>
              <ExitIcon />
              <span>Выход</span>
            </button>
            <button
              type="button"
              className="ps-tool pu-exit__arrow"
              aria-label="Варианты выхода"
              aria-expanded={exitMenu}
              onClick={() => setExitMenu((open) => !open)}
            >
              ▾
            </button>
            {exitMenu && (
              <div className="pu-exit__menu" role="menu" aria-label="Варианты выхода">
                <button
                  type="button"
                  role="menuitem"
                  onClick={() => {
                    setExitMenu(false);
                    void handleSave();
                  }}
                >
                  Сохранить и выйти
                </button>
                <button
                  type="button"
                  role="menuitem"
                  onClick={() => {
                    setExitMenu(false);
                    onClose();
                  }}
                >
                  Выход без сохранения
                </button>
              </div>
            )}
          </div>
          <div className="pu-nav" role="group" aria-label="Навигация по единицам товара">
            <button
              type="button"
              className="ps-tool pu-nav__btn"
              aria-label="Первая единица"
              disabled={!canNavigate || unitIndex <= 0}
              onClick={() => navigateTo(0)}
            >
              |◀
            </button>
            <button
              type="button"
              className="ps-tool pu-nav__btn"
              aria-label="Предыдущая единица"
              disabled={!canNavigate || unitIndex <= 0}
              onClick={() => navigateTo(unitIndex - 1)}
            >
              ◀
            </button>
            <button
              type="button"
              className="ps-tool pu-nav__btn"
              aria-label="Следующая единица"
              disabled={!canNavigate || unitIndex >= units.length - 1}
              onClick={() => navigateTo(unitIndex + 1)}
            >
              ▶
            </button>
            <button
              type="button"
              className="ps-tool pu-nav__btn"
              aria-label="Последняя единица"
              disabled={!canNavigate || unitIndex >= units.length - 1}
              onClick={() => navigateTo(units.length - 1)}
            >
              ▶|
            </button>
          </div>
        </div>
        <ToastStack>
          {notice && <Toast text={notice} onClose={() => setNotice(null)} />}
        </ToastStack>
        <div className="ps-tabs-row">
          <div className="ps-filter-tabs" role="tablist" aria-label="Разделы единицы товара">
            {UNIT_TABS.map((tab) => {
              const active = tab.id === activeTab;
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  className={`ps-filter-tab${active ? " ps-filter-tab--active" : ""}`}
                  onClick={() => setActiveTab(tab.id)}
                >
                  {tab.label}
                </button>
              );
            })}
          </div>
        </div>
        <div className="pc-panel pu-panel" role="tabpanel">
          {renderTab()}
        </div>
      </section>
    </div>
  );
}