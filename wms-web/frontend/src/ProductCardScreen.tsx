import { useEffect, useMemo, useState } from "react";
import {
  createProduct,
  deleteProduct,
  deleteProductUnit,
  fetchDictionaries,
  fetchProductDetail,
  saveProduct,
  type DictionaryOption,
  type ProductDetail,
  type ProductDetailGeneral,
  type ProductDetailExtra,
  type ProductDictionaries,
  type ProductSavePayload,
  type ProductUnitRow,
} from "./api";
import {
  DeleteIcon,
  ExitIcon,
  HelpIcon,
  NewIcon,
  PrintIcon,
  ResetIcon,
} from "./ProductIcons";
import { Field, Flag, SelectField, errorText, text, toInteger, toNumber } from "./CardFields";
import ProductUnitForm from "./ProductUnitForm";
import { Toast, ToastStack } from "./Toasts";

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

// pls_RetentionPercentage — numeric(6,3): границы типа, иначе ошибка БД.
function toRetention(value: string): number | null {
  const parsed = toNumber(value);
  if (parsed === null) return null;
  return Math.min(999.999, Math.max(-999.999, parsed));
}

// Поля карточки: статусы взяты из docs/…/AGENT-EDITABLE-vs-DISPLAY.md, глава 1.
// edit / edit (FK) / edit (flag) / edit (таблица) — активные элементы ввода.
// create-only, computed, readonly — только показ или disabled.
// saving: PUT сохраняет карточку одной транзакцией (решение 2026-12-23).

function payloadFrom(detail: ProductDetail): ProductSavePayload {
  const g = detail.general;
  return {
    primary_code: g.primary_code,
    secondary_code: g.secondary_code,
    description: g.description,
    short_description: g.short_description,
    item_type_id: g.item_type_id,
    template_flag: g.template_flag,
    inactive: g.inactive,
    lot_controlled: g.lot_controlled,
    variant_controlled: g.variant_controlled,
    var_code_generate: g.var_code_generate,
    allow_free_stock_attr: g.allow_free_stock_attr,
    no_account_stock: g.no_account_stock,
    packing_material: g.packing_material,
    keep_kit_inv: g.keep_kit_inv,
    allocate_qc_stock: g.allocate_qc_stock,
    use_ext_inv: g.use_ext_inv,
    use_whole_unit: g.use_whole_unit,
    bond: g.bond,
    keep_pick_tasks_in_su: detail.extra.keep_pick_tasks_in_su,
    put_by_fifo: detail.extra.put_by_fifo,
    try_put_in_picking_sector: detail.extra.try_put_in_picking_sector,
    merge_dif_alt_qty: detail.extra.merge_dif_alt_qty,
    receipt_reserve_reason_id: detail.extra.receipt_reserve_reason_id,
    qty_per_order_label: detail.extra.qty_per_order_label,
    lot_formula: detail.formula.lot_formula,
    lot_last_seq_ref_val: detail.formula.lot_last_seq_ref_val,
    validation: detail.validation.script,
    use_local_validation: detail.validation.use_local,
    // «—» у владельца даёт 0 — такой владелец не отправляется (FK на LV_Depositor).
    owners: detail.owners.map((owner) => owner.depositor_id).filter((id) => id > 0),
    ls_rows: detail.ls_rows.map((row) => ({
      id: row.id > 0 ? row.id : null,
      logistic_site_id: row.logistic_site_id,
      track_serial: row.track_serial,
      sn_top_pack: row.sn_top_pack,
      sn_per_sscc: row.sn_per_sscc,
      safety_stock: row.safety_stock,
      retention_percent: row.retention_percent,
      ship_price: row.ship_price,
      reorder_review_period: row.reorder_review_period,
      po_lead_time: row.po_lead_time,
      replenishment_qty: row.replenishment_qty,
      replenishment_unit_id: row.replenishment_unit_id,
      default_lu_id: row.default_lu_id,
    })),
    store_sys_rows: detail.store_sys_rows.map((row) => ({
      id: row.id > 0 ? row.id : null,
      storage_system_id: row.storage_system_id,
      priority: row.priority,
    })),
    retain_rows: detail.retain_rows.map((row) => ({
      id: row.id > 0 ? row.id : null,
      attribute_id: row.attribute_id,
      code: row.code,
      value: row.value,
    })),
    attributes: detail.attributes.map((row) => ({
      id: row.id > 0 ? row.id : null,
      attribute_id: row.attribute_id,
      value: row.value,
      order: row.order,
      required_for_storage: row.required_for_storage,
      not_for_putting: row.not_for_putting,
    })),
    stock_attributes: detail.stock_attributes.map((row) => ({
      id: row.id > 0 ? row.id : null,
      attribute_id: row.attribute_id,
      multiple_values: row.multiple_values,
      unique_per_cu: row.unique_per_cu,
      use_in_variant: row.use_in_variant,
      use_in_lot: row.use_in_lot,
      use_in_inv: row.use_in_inv,
      use_in_extra_inv: row.use_in_extra_inv,
      order_preference: row.order_preference,
      policy_priority: row.policy_priority,
    })),
    barcodes: detail.barcodes.map((row) => ({
      id: row.id > 0 ? row.id : null,
      barcode: row.barcode,
      barcode_type_id: row.barcode_type_id,
      unit_id: row.unit_id,
      multiplier: row.multiplier,
      memo: row.memo,
      use_in_cont_label: row.use_in_cont_label,
    })),
    unit_conversion_rows: detail.unit_conversions
      .filter((row) => row.converted_unit_id !== null && row.reference_unit_id !== null)
      .map((row) => ({
        id: row.id > 0 ? row.id : null,
        converted_unit_id: row.converted_unit_id as number,
        reference_unit_id: row.reference_unit_id as number,
        conversion: row.conversion ?? 1,
        conv_exponent: row.conv_exponent,
      })),
  };
}

// Пустая карточка для режима создания (productId <= 0): «Сохранить» создаёт
// товар (POST), после успеха карточка становится обычной с настоящим prd_ID.
function emptyDetail(): ProductDetail {
  return {
    general: {
      prd_id: 0,
      primary_code: null,
      secondary_code: null,
      description: null,
      short_description: null,
      inactive: false,
      template_flag: false,
      template_id: null,
      product_template: null,
      item_template: null,
      item_type_id: null,
      item_type: null,
      packing_material: false,
      bond: false,
      allow_free_stock_attr: false,
      lot_controlled: false,
      variant_controlled: false,
      var_code_generate: false,
      variant_seq: null,
      use_whole_unit: false,
      use_ext_inv: false,
      // Как в оригинале: у всех 15476 товаров базы prd_AllocateQCStockLED=1,
      // default constraint в БД нет — отметка задаётся клиентом (2026-12-25).
      allocate_qc_stock: true,
      keep_kit_inv: false,
      no_account_stock: false,
    },
    extra: {
      keep_pick_tasks_in_su: false,
      put_by_fifo: false,
      try_put_in_picking_sector: false,
      merge_dif_alt_qty: false,
      receipt_reserve_reason_id: null,
      qty_per_order_label: null,
    },
    formula: { lot_formula: null, lot_seq: null, lot_last_seq_ref_val: null },
    validation: { script: null, use_local: false },
    owners: [],
    ls_rows: [],
    store_sys_rows: [],
    retain_rows: [],
    units: [],
    unit_conversions: [],
    attributes: [],
    stock_attributes: [],
    barcodes: [],
    suppliers: [],
    bonds: [],
    substitutes: [],
  };
}

// Экран «Товар - Управление»: карточка товара с восемью вкладками.
// Открывается двойным щелчком по строке поиска. Поля со статусом edit активны;
// кнопка «Сохранить» пишет карточку одной транзакцией.
export default function ProductCardScreen({
  productId,
  onClose,
}: {
  productId: number;
  onClose: () => void;
}) {
  const [activeTab, setActiveTab] = useState<CardTab>("general");
  const [detail, setDetail] = useState<ProductDetail | null>(null);
  const [dictionaries, setDictionaries] = useState<ProductDictionaries | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);
  const [dirty, setDirty] = useState(false);
  const [noChangesAsk, setNoChangesAsk] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  // После создания товара prop productId остаётся 0; reload должен идти по созданному id.
  const [createdId, setCreatedId] = useState(0);
  const [selectedUnitId, setSelectedUnitId] = useState<number | null>(null);
  // unitDialog: null — формы нет; 0 — новая единица; >0 — редактирование itu_ID.
  const [unitDialog, setUnitDialog] = useState<number | null>(null);
  const [dirtyNotice, setDirtyNotice] = useState(false);
  const [gridSel, setGridSel] = useState<{
    kind: "store_sys" | "retain" | "ls" | "conv";
    index: number;
  } | null>(null);

  useEffect(() => {
    setDirtyNotice(dirty);
  }, [dirty]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    const targetId = productId > 0 ? productId : createdId;
    const cardPromise =
      targetId > 0 ? fetchProductDetail(targetId) : Promise.resolve(emptyDetail());
    Promise.all([cardPromise, fetchDictionaries()])
      .then(([card, dicts]) => {
        if (cancelled) return;
        if (targetId <= 0) {
          // Как в оригинале: на новой карточке строки комплексов уже есть,
          // подразделение предзаполнено WMS-единицей комплекса (2026-12-28).
          card.ls_rows = dicts.logistic_sites.map((site, index) => ({
            id: -(index + 1),
            logistic_site_id: site.id,
            logistic_site: site.label,
            track_serial: false,
            sn_top_pack: false,
            sn_per_sscc: false,
            safety_stock: 0,
            retention_percent: 0,
            ship_price: 0,
            reorder_review_period: null,
            po_lead_time: null,
            replenishment_qty: null,
            replenishment_unit: null,
            replenishment_unit_id: null,
            default_lu_id: site.default_lu_id,
            default_lu:
              dicts.logistic_units.find((unit) => unit.id === site.default_lu_id)?.label ??
              null,
          }));
        }
        setDetail(card);
        setDictionaries(dicts);
        setDirty(false);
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
  }, [productId, createdId, reloadKey]);

  const unitOptions = useMemo<DictionaryOption[]>(
    () =>
      (detail?.units ?? []).map((unit) => ({
        id: unit.id,
        label: unit.label ? `${text(unit.code)} - ${unit.label}` : text(unit.code),
      })),
    [detail]
  );

  function updateGeneral<K extends keyof ProductDetailGeneral>(
    key: K,
    value: ProductDetailGeneral[K]
  ) {
    setDetail((current) =>
      current ? { ...current, general: { ...current.general, [key]: value } } : current
    );
    setDirty(true);
  }

  function updateExtra<K extends keyof ProductDetailExtra>(key: K, value: ProductDetailExtra[K]) {
    setDetail((current) =>
      current ? { ...current, extra: { ...current.extra, [key]: value } } : current
    );
    setDirty(true);
  }

  function updateLsRow(index: number, patch: Partial<ProductDetail["ls_rows"][number]>) {
    setDetail((current) => {
      if (!current) return current;
      const rows = current.ls_rows.map((row, rowIndex) =>
        rowIndex === index ? { ...row, ...patch } : row
      );
      if (index === current.ls_rows.length) {
        rows.push({
          id: -Date.now(),
          logistic_site_id: null,
          logistic_site: "",
          track_serial: false,
          sn_top_pack: false,
          sn_per_sscc: false,
          safety_stock: null,
          retention_percent: null,
          ship_price: null,
          reorder_review_period: null,
          po_lead_time: null,
          replenishment_qty: null,
          replenishment_unit: null,
          replenishment_unit_id: null,
          default_lu_id: null,
          default_lu: null,
          ...patch,
        });
      }
      return { ...current, ls_rows: rows };
    });
    setDirty(true);
  }

  function updateStoreSysRow(
    index: number,
    patch: Partial<ProductDetail["store_sys_rows"][number]>
  ) {
    setDetail((current) => {
      if (!current) return current;
      const rows = current.store_sys_rows.map((row, rowIndex) =>
        rowIndex === index ? { ...row, ...patch } : row
      );
      if (index === current.store_sys_rows.length) {
        rows.push({
          id: -Date.now(),
          storage_system_id: null,
          storage_system: null,
          priority: null,
          ...patch,
        });
      }
      return { ...current, store_sys_rows: rows };
    });
    setDirty(true);
  }

  function updateRetainRow(index: number, patch: Partial<ProductDetail["retain_rows"][number]>) {
    setDetail((current) => {
      if (!current) return current;
      const rows = current.retain_rows.map((row, rowIndex) =>
        rowIndex === index ? { ...row, ...patch } : row
      );
      if (index === current.retain_rows.length) {
        rows.push({
          id: -Date.now(),
          attribute_id: null,
          attribute: null,
          code: "",
          value: "",
          ...patch,
        });
      }
      return { ...current, retain_rows: rows };
    });
    setDirty(true);
  }

  function updateUnitConversionRow(
    index: number,
    patch: Partial<ProductDetail["unit_conversions"][number]>
  ) {
    setDetail((current) => {
      if (!current) return current;
      const rows = current.unit_conversions.map((row, rowIndex) =>
        rowIndex === index ? { ...row, ...patch } : row
      );
      if (index === current.unit_conversions.length) {
        const minimum = current.units.find((unit) => unit.is_minimum);
        rows.push({
          id: -Date.now(),
          converted_unit_id: null,
          converted_unit: null,
          reference_unit_id: minimum?.unit_id ?? null,
          reference_unit: minimum ? text(minimum.code) || text(minimum.label) : null,
          conversion: 1,
          conv_exponent: 0,
          ...patch,
        });
      }
      return { ...current, unit_conversions: rows };
    });
    setDirty(true);
  }

  function updateAttribute(
    index: number,
    patch: Partial<ProductDetail["attributes"][number]>
  ) {
    setDetail((current) => {
      if (!current) return current;
      const rows = current.attributes.map((row, rowIndex) =>
        rowIndex === index ? { ...row, ...patch } : row
      );
      return { ...current, attributes: rows };
    });
    setDirty(true);
  }

  function updateStockAttribute(
    index: number,
    patch: Partial<ProductDetail["stock_attributes"][number]>
  ) {
    setDetail((current) => {
      if (!current) return current;
      const rows = current.stock_attributes.map((row, rowIndex) =>
        rowIndex === index ? { ...row, ...patch } : row
      );
      return { ...current, stock_attributes: rows };
    });
    setDirty(true);
  }

  function updateBarcode(index: number, patch: Partial<ProductDetail["barcodes"][number]>) {
    setDetail((current) => {
      if (!current) return current;
      const rows = current.barcodes.map((row, rowIndex) =>
        rowIndex === index ? { ...row, ...patch } : row
      );
      return { ...current, barcodes: rows };
    });
    setDirty(true);
  }

  function addOwner() {
    const options = dictionaries?.depositors ?? [];
    if (options.length === 0) {
      setNotice("Справочник владельцев пуст");
      return;
    }
    const used = new Set((detail?.owners ?? []).map((owner) => owner.depositor_id));
    const free = options.find((option) => !used.has(option.id));
    if (!free) {
      setNotice("Все владельцы уже добавлены");
      return;
    }
    setDetail((current) =>
      current
        ? {
            ...current,
            owners: [
              ...current.owners,
              { id: -Date.now(), depositor_id: free.id, label: free.label },
            ],
          }
        : current
    );
    setDirty(true);
  }

  function changeOwner(index: number, depositorId: number | null) {
    const option = (dictionaries?.depositors ?? []).find((item) => item.id === depositorId);
    setDetail((current) => {
      if (!current) return current;
      const rows = current.owners.map((row, rowIndex) =>
        rowIndex === index
          ? { ...row, depositor_id: depositorId ?? 0, label: option?.label ?? "" }
          : row
      );
      return { ...current, owners: rows };
    });
    setDirty(true);
  }

  function removeOwner(index: number) {
    setDetail((current) =>
      current
        ? { ...current, owners: current.owners.filter((_, rowIndex) => rowIndex !== index) }
        : current
    );
    setDirty(true);
  }

  function addRow(kind: "attributes" | "stock_attributes" | "barcodes") {
    setDetail((current) => {
      if (!current) return current;
      const nextId = -Date.now();
      if (kind === "attributes") {
        const attribute = dictionaries?.product_attributes[0];
        return {
          ...current,
          attributes: [
            ...current.attributes,
            {
              id: nextId,
              attribute_id: attribute?.id ?? null,
              code: null,
              label: attribute?.label ?? null,
              value: "",
              value_label: null,
              order: null,
              required_for_storage: false,
              not_for_putting: false,
            },
          ],
        };
      }
      if (kind === "stock_attributes") {
        const attribute = dictionaries?.stock_attributes[0];
        return {
          ...current,
          stock_attributes: [
            ...current.stock_attributes,
            {
              id: nextId,
              attribute_id: attribute?.id ?? null,
              code: null,
              label: attribute?.label ?? null,
              multiple_values: false,
              unique_per_cu: false,
              use_in_variant: false,
              use_in_lot: false,
              use_in_inv: false,
              use_in_extra_inv: false,
              order_preference: false,
              policy_priority: null,
            },
          ],
        };
      }
      return {
        ...current,
        barcodes: [
          ...current.barcodes,
          {
            id: nextId,
            barcode: "",
            barcode_type_id: null,
            unit_id: null,
            unit: null,
            barcode_type: null,
            multiplier: 1,
            memo: null,
            use_in_cont_label: false,
          },
        ],
      };
    });
    setDirty(true);
  }

  function removeRow(
    kind:
      | "attributes"
      | "stock_attributes"
      | "barcodes"
      | "store_sys"
      | "retain"
      | "ls"
      | "conv",
    index: number
  ) {
    setDetail((current) => {
      if (!current) return current;
      if (kind === "attributes") {
        return { ...current, attributes: current.attributes.filter((_, i) => i !== index) };
      }
      if (kind === "stock_attributes") {
        return {
          ...current,
          stock_attributes: current.stock_attributes.filter((_, i) => i !== index),
        };
      }
      if (kind === "store_sys") {
        return {
          ...current,
          store_sys_rows: current.store_sys_rows.filter((_, i) => i !== index),
        };
      }
      if (kind === "retain") {
        return { ...current, retain_rows: current.retain_rows.filter((_, i) => i !== index) };
      }
      if (kind === "ls") {
        return { ...current, ls_rows: current.ls_rows.filter((_, i) => i !== index) };
      }
      if (kind === "conv") {
        return {
          ...current,
          unit_conversions: current.unit_conversions.filter((_, i) => i !== index),
        };
      }
      return { ...current, barcodes: current.barcodes.filter((_, i) => i !== index) };
    });
    setDirty(true);
  }

  async function handleSave() {
    if (!detail) return;
    if (!dirty) {
      setNoChangesAsk(true);
      return;
    }
    await performSave();
  }

  async function performSave() {
    if (!detail) return;
    if (detail.general.prd_id <= 0) {
      const code = (detail.general.primary_code ?? "").trim();
      if (!code) {
        setNotice("Укажите код товара — без него создание невозможно");
        return;
      }
      try {
        const created = await createProduct({
          ...payloadFrom(detail),
          primary_code: code,
          template_id: detail.general.template_id,
        });
        setDetail(created);
        setCreatedId(created.general.prd_id);
        setNotice("Товар создан");
        setDirty(false);
      } catch (err) {
        setNotice(errorText(err, "Не удалось создать товар"));
      }
      return;
    }
    try {
      const saved = await saveProduct(detail.general.prd_id, payloadFrom(detail));
      setDetail(saved);
      setNotice("Карточка сохранена");
      setDirty(false);
    } catch (err) {
      setNotice(errorText(err, "Не удалось сохранить карточку"));
    }
  }

  // Окно 013 открывается и на несохранённом товаре (как в оригинале 012):
  // сохранение единицы сначала создаёт товар, затем единицу товара.
  async function ensureProductForUnit(): Promise<number> {
    if (!detail) throw new Error("Карточка товара не загружена");
    if (detail.general.prd_id > 0) return detail.general.prd_id;
    const code = (detail.general.primary_code ?? "").trim();
    if (!code) throw new Error("Укажите код товара — без него создание невозможно");
    const created = await createProduct({
      ...payloadFrom(detail),
      primary_code: code,
      template_id: detail.general.template_id,
    });
    setDetail(created);
    setCreatedId(created.general.prd_id);
    setDirty(false);
    return created.general.prd_id;
  }

  async function handleDelete() {
    if (!detail) return;
    if (detail.general.prd_id <= 0) {
      onClose();
      return;
    }
    const label = detail.general.primary_code ?? `#${detail.general.prd_id}`;
    if (!window.confirm(`Удалить товар «${label}»?`)) return;
    try {
      await deleteProduct(detail.general.prd_id);
      onClose();
    } catch (err) {
      setNotice(errorText(err, "Не удалось удалить товар"));
    }
  }

  function handleReset() {
    setReloadKey((key) => key + 1);
    setNotice(null);
  }

  function renderGeneral() {
    if (!detail) return null;
    const general = detail.general;
    const depositorOptions = dictionaries?.depositors ?? [];
    return (
      <div className="pc-tab-body">
        <div className="pc-grid-3">
          <Field
            label="Код"
            value={general.primary_code}
            width={200}
            onChange={(value) => updateGeneral("primary_code", value || null)}
          />
          <Field
            label="Альтернативный код"
            value={general.secondary_code}
            width={200}
            onChange={(value) => updateGeneral("secondary_code", value || null)}
          />
          <SelectField
            label="Шаблон товара"
            value={general.template_id}
            options={dictionaries?.templates ?? []}
            disabled={general.prd_id > 0}
            hint="Используется только при создании записи"
            onChange={(value) => updateGeneral("template_id", value)}
          />
        </div>
        <div className="pc-grid-2">
          <Field
            label="Описание"
            value={general.description}
            width={280}
            onChange={(value) => updateGeneral("description", value || null)}
          />
          <div className="pc-inline">
            <Flag
              label="Товарный шаблон"
              checked={general.template_flag}
              onChange={(checked) => updateGeneral("template_flag", checked)}
            />
            <input
              className="ps-input pc-wide"
              value={text(general.product_template)}
              readOnly
              tabIndex={-1}
            />
          </div>
        </div>
        <div className="pc-grid-2">
          <Field
            label="Краткое описание"
            value={general.short_description}
            width={280}
            onChange={(value) => updateGeneral("short_description", value || null)}
          />
          <div />
        </div>
        <div className="pc-grid-3 pc-grid-3--top">
          <div className="pc-column">
            <SelectField
              label="Тип товара"
              value={general.item_type_id}
              options={dictionaries?.item_types ?? []}
              width={280}
              onChange={(value) => updateGeneral("item_type_id", value)}
            />
            <Flag
              label="Детальный уровень запаса"
              checked={general.use_whole_unit}
              onChange={(checked) => updateGeneral("use_whole_unit", checked)}
            />
            <Flag
              label="Контроль по аналитическому представлению"
              checked={general.use_ext_inv}
              onChange={(checked) => updateGeneral("use_ext_inv", checked)}
            />
            <Flag
              label="Не резервировать товар на контроль качества"
              checked={general.allocate_qc_stock}
              onChange={(checked) => updateGeneral("allocate_qc_stock", checked)}
            />
            <Flag
              label="Комплекты товаров (наборы)"
              checked={general.keep_kit_inv}
              onChange={(checked) => updateGeneral("keep_kit_inv", checked)}
            />
            <Flag
              label="Исключить из учтенного запаса"
              checked={general.no_account_stock}
              onChange={(checked) => updateGeneral("no_account_stock", checked)}
            />
          </div>
          <div className="pc-column">
            <Flag
              label="Упаковочный материал"
              checked={general.packing_material}
              onChange={(checked) => updateGeneral("packing_material", checked)}
            />
            <Flag
              label="Неактивный"
              checked={general.inactive}
              onChange={(checked) => updateGeneral("inactive", checked)}
            />
            <Flag
              label="Возвращаемый"
              checked={general.bond}
              onChange={(checked) => updateGeneral("bond", checked)}
            />
            <Flag
              label="Разрешить свободные атрибуты"
              checked={general.allow_free_stock_attr}
              onChange={(checked) => updateGeneral("allow_free_stock_attr", checked)}
            />
            <Flag
              label="Контроль номеров партий"
              checked={general.lot_controlled}
              onChange={(checked) => updateGeneral("lot_controlled", checked)}
            />
            <Flag
              label="Контроль вариантов"
              checked={general.variant_controlled}
              onChange={(checked) => updateGeneral("variant_controlled", checked)}
            />
            <Flag
              label="Автоматически генерировать код вариантов"
              checked={general.var_code_generate}
              onChange={(checked) => updateGeneral("var_code_generate", checked)}
            />
            <Field label="Счетчик вариантов" value={general.variant_seq} width={200} readOnly onChange={() => undefined} />
          </div>
        </div>
        <div className="pc-section">
          <div className="pc-section__title">Владельцы товара</div>
          <div className="pc-inline pc-inline--gap">
            <button type="button" className="pc-button" onClick={addOwner}>
              Добавить владельца
            </button>
          </div>
          <div className="pc-table-wrap">
            <table className="pc-table" aria-label="Владельцы товара">
              <thead>
                <tr>
                  <th>Владельцы товара</th>
                  <th className="pc-table__num">&nbsp;</th>
                </tr>
              </thead>
              <tbody>
                {detail.owners.length === 0 && (
                  <tr>
                    <td className="pc-table__empty" colSpan={2}>
                      Нет записей
                    </td>
                  </tr>
                )}
                {detail.owners.map((owner, index) => (
                  <tr key={owner.id}>
                    <td>
                      <select
                        className="ps-input"
                        value={owner.depositor_id}
                        onChange={(event) => changeOwner(index, Number(event.target.value))}
                      >
                        <option value="">—</option>
                        {depositorOptions.map((option) => (
                          <option key={option.id} value={option.id}>
                            {option.label}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className="pc-table__num">
                      <button
                        type="button"
                        className="pc-button"
                        onClick={() => removeOwner(index)}
                        aria-label="Удалить владельца"
                      >
                        ×
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  function markerCell(
    kind: "store_sys" | "retain" | "ls" | "conv",
    index: number,
    isDraft: boolean
  ) {
    const selected =
      !isDraft && gridSel !== null && gridSel.kind === kind && gridSel.index === index;
    return (
      <td
        className="pc-table__marker"
        tabIndex={isDraft ? -1 : 0}
        aria-label={isDraft ? "Новая строка" : "Маркер строки"}
        onClick={() => {
          if (!isDraft) setGridSel({ kind, index });
        }}
        onKeyDown={(event) => {
          if (!isDraft && event.key === "Delete") {
            event.preventDefault();
            removeRow(kind, index);
            setGridSel(null);
          }
        }}
      >
        {isDraft ? "*" : selected ? "▶" : ""}
      </td>
    );
  }

  function renderExtra() {
    if (!detail) return null;
    const extra = detail.extra;
    const storeSysDraft: ProductDetail["store_sys_rows"][number] = {
      id: 0,
      storage_system_id: null,
      storage_system: null,
      priority: null,
    };
    const retainDraft: ProductDetail["retain_rows"][number] = {
      id: 0,
      attribute_id: null,
      attribute: null,
      code: "",
      value: "",
    };
    const lsDraft: ProductDetail["ls_rows"][number] = {
      id: 0,
      logistic_site_id: null,
      logistic_site: "",
      track_serial: false,
      sn_top_pack: false,
      sn_per_sscc: false,
      safety_stock: null,
      retention_percent: null,
      ship_price: null,
      reorder_review_period: null,
      po_lead_time: null,
      replenishment_qty: null,
      replenishment_unit: null,
      replenishment_unit_id: null,
      default_lu_id: null,
      default_lu: null,
    };
    return (
      <div className="pc-tab-body">
        <div className="pc-grid-2 pc-grid-2--wide">
          <div className="pc-column">
            <SelectField
              label="Причина блокировки прихода"
              value={extra.receipt_reserve_reason_id}
              options={dictionaries?.reserve_reasons ?? []}
              onChange={(value) => updateExtra("receipt_reserve_reason_id", value)}
            />
            <Field
              label="Количество на этикетку отгрузки"
              value={extra.qty_per_order_label}
              onChange={(value) => updateExtra("qty_per_order_label", toNumber(value))}
            />
          </div>
          <div className="pc-column">
            <Flag
              label="Сохранять задания отбора в единицах отгрузки (SU)"
              checked={extra.keep_pick_tasks_in_su}
              onChange={(checked) => updateExtra("keep_pick_tasks_in_su", checked)}
            />
            <Flag
              label="Размещать с учетом FIFO"
              checked={extra.put_by_fifo}
              onChange={(checked) => updateExtra("put_by_fifo", checked)}
            />
            <Flag
              label="Размещать в зону ячеек отбора"
              checked={extra.try_put_in_picking_sector}
              onChange={(checked) => updateExtra("try_put_in_picking_sector", checked)}
            />
            <Flag
              label="Игнорировать альтернативные единицы при слиянии запаса"
              checked={extra.merge_dif_alt_qty}
              onChange={(checked) => updateExtra("merge_dif_alt_qty", checked)}
            />
          </div>
        </div>
        <div className="pc-extra-groups">
          <fieldset className="pc-group">
            <legend className="pc-group__title">Приоритет типов ячеек</legend>
            <div className="pc-table-wrap">
              <table className="pc-table" aria-label="Приоритет типов ячеек">
                <thead>
                  <tr>
                    <th className="pc-table__marker"></th>
                    <th>Тип ячейки</th>
                    <th>Приоритеты</th>
                  </tr>
                </thead>
                <tbody>
                  {[...detail.store_sys_rows, storeSysDraft].map((row, index) => {
                    const isDraft = index === detail.store_sys_rows.length;
                    return (
                      <tr
                        key={index}
                        onClick={
                          isDraft ? undefined : () => setGridSel({ kind: "store_sys", index })
                        }
                      >
                        {markerCell("store_sys", index, isDraft)}
                        <td>
                          <select
                            className="ps-input"
                            value={row.storage_system_id ?? ""}
                            onChange={(event) => {
                              const id = event.target.value ? Number(event.target.value) : null;
                              updateStoreSysRow(index, {
                                storage_system_id: id,
                                storage_system:
                                  (dictionaries?.storage_systems ?? []).find((o) => o.id === id)
                                    ?.label ?? null,
                              });
                            }}
                          >
                            <option value="">—</option>
                            {(dictionaries?.storage_systems ?? []).map((option) => (
                              <option key={option.id} value={option.id}>
                                {option.label}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td>
                          <input
                            className="ps-input"
                            type="number"
                            step={1}
                            min={0}
                            value={text(row.priority)}
                            onChange={(event) =>
                              updateStoreSysRow(index, { priority: toInteger(event.target.value) })
                            }
                          />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </fieldset>
          <fieldset className="pc-group">
            <legend className="pc-group__title">
              Значения атрибутов для блокировки товарного запаса
            </legend>
            <div className="pc-table-wrap">
              <table
                className="pc-table"
                aria-label="Значения атрибутов для блокировки товарного запаса"
              >
                <thead>
                  <tr>
                    <th className="pc-table__marker"></th>
                    <th>Атрибут</th>
                    <th>Код</th>
                    <th>Значение</th>
                  </tr>
                </thead>
                <tbody>
                  {[...detail.retain_rows, retainDraft].map((row, index) => {
                    const isDraft = index === detail.retain_rows.length;
                    return (
                      <tr
                        key={index}
                        onClick={isDraft ? undefined : () => setGridSel({ kind: "retain", index })}
                      >
                        {markerCell("retain", index, isDraft)}
                        <td>
                          <select
                            className="ps-input"
                            value={row.attribute_id ?? ""}
                            onChange={(event) => {
                              const id = event.target.value ? Number(event.target.value) : null;
                              updateRetainRow(index, {
                                attribute_id: id,
                                attribute:
                                  (dictionaries?.stock_attributes ?? []).find((o) => o.id === id)
                                    ?.label ?? null,
                              });
                            }}
                          >
                            <option value="">—</option>
                            {(dictionaries?.stock_attributes ?? []).map((option) => (
                              <option key={option.id} value={option.id}>
                                {option.label}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td>
                          <input
                            className="ps-input"
                            maxLength={10}
                            value={text(row.code)}
                            onChange={(event) =>
                              updateRetainRow(index, { code: event.target.value })
                            }
                          />
                        </td>
                        <td>
                          <input
                            className="ps-input"
                            maxLength={64}
                            value={text(row.value)}
                            onChange={(event) =>
                              updateRetainRow(index, { value: event.target.value })
                            }
                          />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </fieldset>
        </div>
        <fieldset className="pc-group">
          <legend className="pc-group__title">Складские комплексы</legend>
          <div className="pc-table-wrap">
            <table className="pc-table" aria-label="Складские комплексы">
              <thead>
                <tr>
                  <th className="pc-table__marker"></th>
                  <th>Складской комплекс</th>
                  <th>Подразделение</th>
                  <th>Отслеживание Сер. Номера</th>
                  <th>SN по верхнему типу упаковки</th>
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
                {[...detail.ls_rows, lsDraft].map((row, index) => {
                  const isDraft = index === detail.ls_rows.length;
                  return (
                  <tr
                    key={index}
                    onClick={isDraft ? undefined : () => setGridSel({ kind: "ls", index })}
                  >
                    {markerCell("ls", index, isDraft)}
                    <td>
                      <select
                        className="ps-input"
                        value={row.logistic_site_id ?? ""}
                        onChange={(event) => {
                          const siteId = event.target.value ? Number(event.target.value) : null;
                          if (isDraft) {
                            const site = (dictionaries?.logistic_sites ?? []).find(
                              (o) => o.id === siteId
                            );
                            const luId = site?.default_lu_id ?? null;
                            updateLsRow(index, {
                              logistic_site_id: siteId,
                              default_lu_id: luId,
                              default_lu:
                                (dictionaries?.logistic_units ?? []).find((o) => o.id === luId)
                                  ?.label ?? null,
                            });
                            return;
                          }
                          const lu = (dictionaries?.logistic_units ?? []).find(
                            (o) => o.id === row.default_lu_id
                          );
                          const keepLu = lu && (siteId === null || lu.site_id === siteId);
                          updateLsRow(index, {
                            logistic_site_id: siteId,
                            ...(keepLu ? {} : { default_lu_id: null, default_lu: null }),
                          });
                        }}
                      >
                        <option value="">—</option>
                        {(dictionaries?.logistic_sites ?? []).map((option) => (
                          <option key={option.id} value={option.id}>
                            {option.label}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <select
                        className="ps-input"
                        disabled={isDraft}
                        value={row.default_lu_id ?? ""}
                        onChange={(event) => {
                          const id = event.target.value ? Number(event.target.value) : null;
                          updateLsRow(index, {
                            default_lu_id: id,
                            default_lu:
                              (dictionaries?.logistic_units ?? []).find((o) => o.id === id)
                                ?.label ?? null,
                          });
                        }}
                      >
                        <option value="">—</option>
                        {(dictionaries?.logistic_units ?? [])
                          .filter(
                            (option) =>
                              row.logistic_site_id === null ||
                              option.site_id === row.logistic_site_id
                          )
                          .map((option) => (
                            <option key={option.id} value={option.id}>
                              {option.label}
                            </option>
                          ))}
                      </select>
                    </td>
                    <td className="pc-table__center">
                      <input
                        type="checkbox"
                        disabled={isDraft}
                        checked={row.track_serial}
                        onChange={(event) =>
                          updateLsRow(index, { track_serial: event.target.checked })
                        }
                      />
                    </td>
                    <td className="pc-table__center">
                      <input
                        type="checkbox"
                        disabled={isDraft}
                        checked={row.sn_top_pack}
                        onChange={(event) =>
                          updateLsRow(index, { sn_top_pack: event.target.checked })
                        }
                      />
                    </td>
                    <td className="pc-table__center">
                      <input
                        type="checkbox"
                        disabled={isDraft}
                        checked={row.sn_per_sscc}
                        onChange={(event) =>
                          updateLsRow(index, { sn_per_sscc: event.target.checked })
                        }
                      />
                    </td>
                    <td>
                      <input
                        className="ps-input"
                        type="number"
                        disabled={isDraft}
                        value={text(row.safety_stock)}
                        onChange={(event) =>
                          updateLsRow(index, { safety_stock: toNumber(event.target.value) })
                        }
                      />
                    </td>
                    <td>
                      <input
                        className="ps-input"
                        type="number"
                        step={0.001}
                        min={-999.999}
                        max={999.999}
                        disabled={isDraft}
                        value={text(row.retention_percent)}
                        onChange={(event) =>
                          updateLsRow(index, { retention_percent: toRetention(event.target.value) })
                        }
                      />
                    </td>
                    <td>
                      <input
                        className="ps-input"
                        type="number"
                        disabled={isDraft}
                        value={text(row.ship_price)}
                        onChange={(event) =>
                          updateLsRow(index, { ship_price: toNumber(event.target.value) })
                        }
                      />
                    </td>
                    <td>
                      <input
                        className="ps-input"
                        type="number"
                        step={1}
                        disabled={isDraft}
                        value={text(row.reorder_review_period)}
                        onChange={(event) =>
                          updateLsRow(index, {
                            reorder_review_period: toInteger(event.target.value),
                          })
                        }
                      />
                    </td>
                    <td>
                      <input
                        className="ps-input"
                        type="number"
                        step={1}
                        disabled={isDraft}
                        value={text(row.po_lead_time)}
                        onChange={(event) =>
                          updateLsRow(index, { po_lead_time: toInteger(event.target.value) })
                        }
                      />
                    </td>
                    <td>
                      <select
                        className="ps-input"
                        disabled={isDraft}
                        value={row.replenishment_unit_id ?? ""}
                        onChange={(event) =>
                          updateLsRow(index, {
                            replenishment_unit_id: event.target.value
                              ? Number(event.target.value)
                              : null,
                          })
                        }
                      >
                        <option value="">—</option>
                        {unitOptions.map((option) => (
                          <option key={option.id} value={option.id}>
                            {option.label}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <input
                        className="ps-input"
                        type="number"
                        disabled={isDraft}
                        value={text(row.replenishment_qty)}
                        onChange={(event) =>
                          updateLsRow(index, { replenishment_qty: toNumber(event.target.value) })
                        }
                      />
                    </td>
                  </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </fieldset>
      </div>
    );
  }

  function openUnitForm(unitId: number) {
    if (!detail) return;
    setUnitDialog(unitId);
  }

  function handleEditUnit() {
    if (selectedUnitId === null) {
      setNotice("Выберите единицу в таблице");
      return;
    }
    openUnitForm(selectedUnitId);
  }

  async function handleDeleteUnit() {
    if (!detail || detail.general.prd_id <= 0) return;
    if (selectedUnitId === null) {
      setNotice("Выберите единицу в таблице");
      return;
    }
    const unit = detail.units.find((item) => item.id === selectedUnitId);
    const label = unit?.code ?? unit?.label ?? `#${selectedUnitId}`;
    if (!window.confirm(`Удалить единицу «${label}»?`)) return;
    try {
      await deleteProductUnit(detail.general.prd_id, selectedUnitId);
      setSelectedUnitId(null);
      setNotice(`Единица «${label}» удалена.`);
      setReloadKey((key) => key + 1);
    } catch (err) {
      setNotice(errorText(err, "Не удалось удалить единицу товара"));
    }
  }

  function handleUnitSaved(message: string) {
    setUnitDialog(null);
    setNotice(message);
    setReloadKey((key) => key + 1);
  }

  function renderUnits() {
    if (!detail) return null;
    const byParent = new Map<number | null, ProductUnitRow[]>();
    for (const unit of detail.units) {
      const key = unit.parent_id ?? null;
      const bucket = byParent.get(key);
      if (bucket) bucket.push(unit);
      else byParent.set(key, [unit]);
    }
    const treeRows: Array<{ unit: ProductUnitRow; depth: number }> = [];
    const visited = new Set<number>();
    const walk = (parentId: number | null, depth: number) => {
      for (const unit of byParent.get(parentId) ?? []) {
        if (visited.has(unit.id)) continue;
        visited.add(unit.id);
        treeRows.push({ unit, depth });
        walk(unit.id, depth + 1);
      }
    };
    walk(null, 0);
    const unitOptions = detail.units
      .filter((unit) => unit.unit_id !== null)
      .map((unit) => ({
        id: unit.unit_id as number,
        label: text(unit.code) || text(unit.label) || `#${unit.id}`,
      }));
    const baseOptions = dictionaries?.units ?? [];
    const convDraft: ProductDetail["unit_conversions"][number] = {
      id: 0,
      converted_unit_id: null,
      converted_unit: null,
      reference_unit_id: null,
      reference_unit: null,
      conversion: null,
      conv_exponent: null,
    };
    const convRows = [...detail.unit_conversions, convDraft];
    const fillerCount = Math.max(0, 12 - detail.units.length);
    return (
      <div className="pc-tab-body pc-units">
        <div className="ps-toolbar" role="toolbar" aria-label="Команды единиц измерения">
          <button type="button" className="pc-button" onClick={() => openUnitForm(0)}>
            Новый
          </button>
          <button
            type="button"
            className="pc-button"
            disabled={selectedUnitId === null}
            onClick={handleEditUnit}
          >
            Изменить
          </button>
          <button
            type="button"
            className="pc-button"
            disabled={selectedUnitId === null}
            onClick={handleDeleteUnit}
          >
            Удалить
          </button>
        </div>
        <div className="pc-units__split">
          <div className="pc-tree pc-units__tree">
            <div className="pc-tree__title">Иерархия типов упаковки</div>
            <div className="pc-tree__item">
              {detail.general.primary_code ??
                (detail.general.prd_id > 0 ? `#${detail.general.prd_id}` : "Новый товар")}
            </div>
            {treeRows.map(({ unit, depth }) => (
              <div
                key={unit.id}
                className={`pc-tree__item${
                  unit.id === selectedUnitId ? " pc-tree__item--active" : ""
                }`}
                style={{ paddingLeft: 14 + depth * 14 }}
                title={
                  unit.parent_quantity !== null
                    ? `Количество в упаковке: ${unit.parent_quantity}`
                    : undefined
                }
                onClick={() => setSelectedUnitId(unit.id)}
                onDoubleClick={() => openUnitForm(unit.id)}
              >
                {text(unit.code) || text(unit.label) || `#${unit.id}`}
              </div>
            ))}
          </div>
          <div className="pc-units__right">
            <div className="pc-table-wrap pc-units__grid">
              <table className="pc-table pc-table--select" aria-label="Единицы измерения товара">
                <thead>
                  <tr>
                    <th>Код</th>
                    <th>Описание</th>
                    <th>Способ использования единицы</th>
                    <th>Минимальная единица</th>
                  </tr>
                </thead>
                <tbody>
                  {detail.units.map((unit) => (
                    <tr
                      key={unit.id}
                      className={
                        unit.id === selectedUnitId ? "pc-table__row--selected" : undefined
                      }
                      onClick={() => setSelectedUnitId(unit.id)}
                      onDoubleClick={() => openUnitForm(unit.id)}
                    >
                      <td>{text(unit.code)}</td>
                      <td>{text(unit.label)}</td>
                      <td>{text(unit.use_level)}</td>
                      <td>{unit.is_minimum ? "Минимальная единица" : ""}</td>
                    </tr>
                  ))}
                  {Array.from({ length: fillerCount }, (_, index) => (
                    <tr key={`filler-${index}`} className="pc-table__filler" aria-hidden="true">
                      <td>&nbsp;</td>
                      <td></td>
                      <td></td>
                      <td></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="uc-conv__bar pc-units__conv-bar">Преобразование единиц</div>
            <div className="uc-conv__wrap pc-units__conv">
              <table className="pc-table uc-conv__table" aria-label="Преобразование единиц товара">
                <thead>
                  <tr>
                    <th className="pc-table__marker" aria-label="Маркер строки" />
                    <th>Единица</th>
                    <th>Базовая единица</th>
                    <th>Фактор преобраз</th>
                    <th>Степень 10</th>
                  </tr>
                </thead>
                <tbody>
                  {convRows.map((row, index) => {
                    const isDraft = index === detail.unit_conversions.length;
                    return (
                      <tr
                        key={index}
                        onClick={() => {
                          if (!isDraft) setGridSel({ kind: "conv", index });
                        }}
                      >
                        {markerCell("conv", index, isDraft)}
                        <td>
                          <select
                            className="ps-grid-select"
                            aria-label="Единица"
                            value={row.converted_unit_id ?? ""}
                            onChange={(event) =>
                              updateUnitConversionRow(index, {
                                converted_unit_id: event.target.value
                                  ? Number(event.target.value)
                                  : null,
                                converted_unit:
                                  unitOptions.find(
                                    (unit) => unit.id === Number(event.target.value)
                                  )?.label ?? null,
                              })
                            }
                          >
                            <option value="" />
                            {unitOptions.map((unit) => (
                              <option key={unit.id} value={unit.id}>
                                {unit.label}
                              </option>
                            ))}
                            {row.converted_unit_id !== null &&
                              !unitOptions.some((unit) => unit.id === row.converted_unit_id) && (
                                <option value={row.converted_unit_id}>
                                  #{row.converted_unit_id}
                                </option>
                              )}
                          </select>
                        </td>
                        <td>
                          <select
                            className="ps-grid-select"
                            aria-label="Базовая единица"
                            value={row.reference_unit_id ?? ""}
                            onChange={(event) =>
                              updateUnitConversionRow(index, {
                                reference_unit_id: event.target.value
                                  ? Number(event.target.value)
                                  : null,
                                reference_unit:
                                  baseOptions.find(
                                    (unit) => unit.id === Number(event.target.value)
                                  )?.label ?? null,
                              })
                            }
                          >
                            <option value="" />
                            {baseOptions.map((unit) => (
                              <option key={unit.id} value={unit.id}>
                                {unit.label}
                              </option>
                            ))}
                            {row.reference_unit_id !== null &&
                              !baseOptions.some((unit) => unit.id === row.reference_unit_id) && (
                                <option value={row.reference_unit_id}>
                                  #{row.reference_unit_id}
                                </option>
                              )}
                          </select>
                        </td>
                        <td>
                          <input
                            className="ps-grid-input uc-conv__num"
                            aria-label="Фактор преобразования"
                            inputMode="decimal"
                            value={row.conversion ?? ""}
                            onChange={(event) =>
                              updateUnitConversionRow(index, {
                                conversion: toNumber(event.target.value),
                              })
                            }
                          />
                        </td>
                        <td>
                          <input
                            className="ps-grid-input uc-conv__num"
                            aria-label="Степень 10"
                            inputMode="numeric"
                            value={row.conv_exponent ?? ""}
                            onChange={(event) =>
                              updateUnitConversionRow(index, {
                                conv_exponent: toInteger(event.target.value),
                              })
                            }
                          />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    );
  }

  function renderAttributes() {
    if (!detail) return null;
    const attributeOptions = dictionaries?.product_attributes ?? [];
    const attributeCounts = new Map<number, number>();
    for (const row of detail.attributes) {
      if (row.attribute_id !== null) {
        attributeCounts.set(row.attribute_id, (attributeCounts.get(row.attribute_id) ?? 0) + 1);
      }
    }
    return (
      <div className="pc-tab-body">
        <div className="pc-section">
          <div className="pc-section__title">Атрибуты</div>
          <div className="pc-inline pc-inline--gap">
            <button type="button" className="pc-button" onClick={() => addRow("attributes")}>
              Добавить атрибут
            </button>
          </div>
          <div className="pc-table-wrap">
            <table className="pc-table" aria-label="Атрибуты товара">
              <thead>
                <tr>
                  <th>Название атрибута</th>
                  <th>Код</th>
                  <th>Значение</th>
                  <th>Приоритеты</th>
                  <th>Требуется для хранения</th>
                  <th>Не использовать при размещении</th>
                  <th>&nbsp;</th>
                </tr>
              </thead>
              <tbody>
                {detail.attributes.length === 0 && (
                  <tr>
                    <td className="pc-table__empty" colSpan={7}>
                      Нет записей
                    </td>
                  </tr>
                )}
                {detail.attributes.map((row, index) => {
                  const option = attributeOptions.find((item) => item.id === row.attribute_id);
                  return (
                    <tr key={row.id}>
                      <td>
                        <select
                          className="ps-input"
                          value={row.attribute_id ?? ""}
                          onChange={(event) =>
                            updateAttribute(index, {
                              attribute_id: event.target.value
                                ? Number(event.target.value)
                                : null,
                            })
                          }
                        >
                          <option value="">—</option>
                          {attributeOptions.map((item) => (
                            <option key={item.id} value={item.id}>
                              {item.label}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td>{text(row.code)}</td>
                      <td>
                        {option && option.options.length > 0 ? (
                          <select
                            className="ps-input"
                            value={text(row.value)}
                            onChange={(event) =>
                              updateAttribute(index, { value: event.target.value || null })
                            }
                          >
                            <option value="">—</option>
                            {option.options.map((item) => (
                              <option key={item.value} value={item.value}>
                                {item.label}
                              </option>
                            ))}
                          </select>
                        ) : (
                          <input
                            className="ps-input"
                            value={text(row.value)}
                            onChange={(event) =>
                              updateAttribute(index, { value: event.target.value || null })
                            }
                          />
                        )}
                      </td>
                      <td>
                        <input
                          className="ps-input"
                          type="number"
                          step={1}
                          value={text(row.order)}
                          disabled={
                            row.attribute_id === null ||
                            (attributeCounts.get(row.attribute_id) ?? 0) < 2
                          }
                          title="Приоритет задаётся, когда у атрибута больше одного значения"
                          onChange={(event) =>
                            updateAttribute(index, { order: toInteger(event.target.value) })
                          }
                        />
                      </td>
                      <td className="pc-table__center">
                        <input
                          type="checkbox"
                          checked={row.required_for_storage}
                          onChange={(event) =>
                            updateAttribute(index, {
                              required_for_storage: event.target.checked,
                            })
                          }
                        />
                      </td>
                      <td className="pc-table__center">
                        <input
                          type="checkbox"
                          checked={row.not_for_putting}
                          onChange={(event) =>
                            updateAttribute(index, { not_for_putting: event.target.checked })
                          }
                        />
                      </td>
                      <td className="pc-table__num">
                        <button
                          type="button"
                          className="pc-button"
                          onClick={() => removeRow("attributes", index)}
                          aria-label="Удалить атрибут"
                        >
                          ×
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
        <div className="pc-section">
          <div className="pc-section__title">Атрибуты хранения</div>
          <div className="pc-inline pc-inline--gap">
            <button
              type="button"
              className="pc-button"
              onClick={() => addRow("stock_attributes")}
            >
              Добавить атрибут хранения
            </button>
          </div>
          <div className="pc-table-wrap">
            <table className="pc-table" aria-label="Атрибуты хранения товара">
              <thead>
                <tr>
                  <th>Название атрибута</th>
                  <th>Код</th>
                  <th>Допускается несколько значений</th>
                  <th>Уникальное для единицы</th>
                  <th>Использовать в вариантах</th>
                  <th>Использовать в партиях</th>
                  <th>Использовать в учёте запаса</th>
                  <th>Использовать в расширенном учёте</th>
                  <th>Только предпочтение в расходных заказах</th>
                  <th>Приоритеты</th>
                  <th>&nbsp;</th>
                </tr>
              </thead>
              <tbody>
                {detail.stock_attributes.length === 0 && (
                  <tr>
                    <td className="pc-table__empty" colSpan={11}>
                      Нет записей
                    </td>
                  </tr>
                )}
                {detail.stock_attributes.map((row, index) => (
                  <tr key={row.id}>
                    <td>
                      <select
                        className="ps-input"
                        value={row.attribute_id ?? ""}
                        onChange={(event) =>
                          updateStockAttribute(index, {
                            attribute_id: event.target.value
                              ? Number(event.target.value)
                              : null,
                          })
                        }
                      >
                        <option value="">—</option>
                        {(dictionaries?.stock_attributes ?? []).map((item) => (
                          <option key={item.id} value={item.id}>
                            {item.label}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>{text(row.code)}</td>
                    <td className="pc-table__center">
                      <input
                        type="checkbox"
                        checked={row.multiple_values}
                        onChange={(event) =>
                          updateStockAttribute(index, { multiple_values: event.target.checked })
                        }
                      />
                    </td>
                    <td className="pc-table__center">
                      <input
                        type="checkbox"
                        checked={row.unique_per_cu}
                        onChange={(event) =>
                          updateStockAttribute(index, { unique_per_cu: event.target.checked })
                        }
                      />
                    </td>
                    <td className="pc-table__center">
                      <input
                        type="checkbox"
                        checked={row.use_in_variant}
                        onChange={(event) =>
                          updateStockAttribute(index, { use_in_variant: event.target.checked })
                        }
                      />
                    </td>
                    <td className="pc-table__center">
                      <input
                        type="checkbox"
                        checked={row.use_in_lot}
                        onChange={(event) =>
                          updateStockAttribute(index, { use_in_lot: event.target.checked })
                        }
                      />
                    </td>
                    <td className="pc-table__center">
                      <input
                        type="checkbox"
                        checked={row.use_in_inv}
                        title="Взаимоисключает «Использовать в расширенном учёте» (014)"
                        onChange={(event) =>
                          updateStockAttribute(index, {
                            use_in_inv: event.target.checked,
                            ...(event.target.checked ? { use_in_extra_inv: false } : {}),
                          })
                        }
                      />
                    </td>
                    <td className="pc-table__center">
                      <input
                        type="checkbox"
                        checked={row.use_in_extra_inv}
                        title="Взаимоисключает «Использовать в учёте запаса» (014)"
                        onChange={(event) =>
                          updateStockAttribute(index, {
                            use_in_extra_inv: event.target.checked,
                            ...(event.target.checked ? { use_in_inv: false } : {}),
                          })
                        }
                      />
                    </td>
                    <td className="pc-table__center">
                      <input
                        type="checkbox"
                        checked={row.order_preference}
                        onChange={(event) =>
                          updateStockAttribute(index, { order_preference: event.target.checked })
                        }
                      />
                    </td>
                    <td>
                      <input
                        className="ps-input"
                        type="number"
                        step={1}
                        value={text(row.policy_priority)}
                        onChange={(event) =>
                          updateStockAttribute(index, {
                            policy_priority: toInteger(event.target.value),
                          })
                        }
                      />
                    </td>
                    <td className="pc-table__num">
                      <button
                        type="button"
                        className="pc-button"
                        onClick={() => removeRow("stock_attributes", index)}
                        aria-label="Удалить атрибут хранения"
                      >
                        ×
                      </button>
                    </td>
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
          <div className="pc-inline pc-inline--gap">
            <button type="button" className="pc-button" onClick={() => addRow("barcodes")}>
              Добавить штрихкод
            </button>
          </div>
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
                  <th>&nbsp;</th>
                </tr>
              </thead>
              <tbody>
                {detail.barcodes.length === 0 && (
                  <tr>
                    <td className="pc-table__empty" colSpan={7}>
                      Нет записей
                    </td>
                  </tr>
                )}
                {detail.barcodes.map((row, index) => (
                  <tr key={row.id}>
                    <td>
                      <input
                        className="ps-input"
                        value={text(row.barcode)}
                        onChange={(event) =>
                          updateBarcode(index, { barcode: event.target.value || null })
                        }
                      />
                    </td>
                    <td>
                      <select
                        className="ps-input"
                        value={row.barcode_type_id ?? ""}
                        onChange={(event) =>
                          updateBarcode(index, {
                            barcode_type_id: event.target.value
                              ? Number(event.target.value)
                              : null,
                          })
                        }
                      >
                        <option value="">—</option>
                        {(dictionaries?.barcode_types ?? []).map((option) => (
                          <option key={option.id} value={option.id}>
                            {option.label}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <select
                        className="ps-input"
                        value={row.unit_id ?? ""}
                        onChange={(event) =>
                          updateBarcode(index, {
                            unit_id: event.target.value ? Number(event.target.value) : null,
                          })
                        }
                      >
                        <option value="">—</option>
                        {unitOptions.map((option) => (
                          <option key={option.id} value={option.id}>
                            {option.label}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <input
                        className="ps-input"
                        type="number"
                        step={1}
                        value={text(row.multiplier)}
                        onChange={(event) =>
                          updateBarcode(index, { multiplier: toInteger(event.target.value) })
                        }
                      />
                    </td>
                    <td>
                      <input
                        className="ps-input"
                        value={text(row.memo)}
                        onChange={(event) =>
                          updateBarcode(index, { memo: event.target.value || null })
                        }
                      />
                    </td>
                    <td className="pc-table__center">
                      <input
                        type="checkbox"
                        checked={row.use_in_cont_label}
                        onChange={(event) =>
                          updateBarcode(index, { use_in_cont_label: event.target.checked })
                        }
                      />
                    </td>
                    <td className="pc-table__num">
                      <button
                        type="button"
                        className="pc-button"
                        onClick={() => removeRow("barcodes", index)}
                        aria-label="Удалить штрихкод"
                      >
                        ×
                      </button>
                    </td>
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
          <p className="pc-hint">
            Карточки поставщиков товара в руководстве (глава 1) нет: таблица только для чтения.
          </p>
        </div>
      </div>
    );
  }

  function renderValidation() {
    if (!detail) return null;
    return (
      <div className="pc-tab-body">
        <div className="pc-inline pc-inline--gap">
          <Flag
            label="Использовать локальные установки"
            checked={detail.validation.use_local}
            onChange={(checked) => {
              setDetail((current) =>
                current
                  ? { ...current, validation: { ...current.validation, use_local: checked } }
                  : current
              );
              setDirty(true);
            }}
          />
        </div>
        <textarea
          className="pc-textarea"
          aria-label="Скрипт проверки товара"
          value={text(detail.validation.script)}
          onChange={(event) => {
            setDetail((current) =>
              current
                ? { ...current, validation: { ...current.validation, script: event.target.value } }
                : current
            );
            setDirty(true);
          }}
        />
        <p className="pc-hint">
          Поля скрипта в руководстве (016) не описаны: связь со столбцами prd_Validation и
          prd_UseLocalValidationLED — INFERRED.
        </p>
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
          <p className="pc-hint">
            Поля вкладки в руководстве (017) не описаны: таблицы только для чтения, TODO.
          </p>
        </div>
      </div>
    );
  }

  function renderFormula() {
    if (!detail) return null;
    return (
      <div className="pc-tab-body">
        <div className="pc-grid-3">
          <Field
            label="Формула"
            value={detail.formula.lot_formula}
            onChange={(value) => {
              setDetail((current) =>
                current
                  ? { ...current, formula: { ...current.formula, lot_formula: value || null } }
                  : current
              );
              setDirty(true);
            }}
          />
          <Field
            label="Счетчик"
            value={detail.formula.lot_seq}
            readOnly
            hint="Системный счётчик последнего значения (018), только просмотр"
            onChange={() => undefined}
          />
          <Field
            label="Справочное значение счетчика"
            value={detail.formula.lot_last_seq_ref_val}
            onChange={(value) => {
              setDetail((current) =>
                current
                  ? {
                      ...current,
                      formula: { ...current.formula, lot_last_seq_ref_val: value || null },
                    }
                  : current
              );
              setDirty(true);
            }}
          />
        </div>
        <p className="pc-hint">
          Поля вкладки в руководстве (018) не описаны: связь со столбцами prd_LotFormula,
          prd_LotSeq, prd_LotLastSeqRefVal — INFERRED.
        </p>
      </div>
    );
  }

  function renderTab() {
    if (loading && !detail) return <div className="pc-message">Загрузка…</div>;
    if (error) return <div className="pc-message pc-message--error">{error}</div>;
    if (!detail) return null;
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
        <button type="button" className="ps-tool" onClick={handleSave}>
          <NewIcon />
          <span>Сохранить</span>
        </button>
        <button type="button" className="ps-tool" onClick={handleReset}>
          <ResetIcon />
          <span>Сброс</span>
        </button>
        <button type="button" className="ps-tool" onClick={() => window.print()}>
          <PrintIcon />
          <span>Печать</span>
        </button>
        <button
          type="button"
          className="ps-tool"
          onClick={() => setNotice("Справка по карточке товара: docs/modules/01-product.md")}
        >
          <HelpIcon />
          <span>Помощь</span>
        </button>
        <button type="button" className="ps-tool" onClick={onClose}>
          <ExitIcon />
          <span>Выход</span>
        </button>
        <button type="button" className="ps-tool ps-tool--icon" onClick={handleDelete}>
          <DeleteIcon />
          <span className="visually-hidden">Удалить</span>
          <span className="ps-caret" aria-hidden="true" />
        </button>
      </div>

      <ToastStack>
        {notice && <Toast text={notice} onClose={() => setNotice(null)} />}
        {dirtyNotice && (
          <Toast
            text="Есть несохранённые изменения."
            onClose={() => setDirtyNotice(false)}
          />
        )}
      </ToastStack>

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

      {unitDialog !== null && detail && dictionaries && (
        <ProductUnitForm
          productId={detail.general.prd_id}
          unitId={unitDialog}
          units={detail.units}
          dictionaries={dictionaries}
          ensureProductId={ensureProductForUnit}
          onNavigate={(id) => setUnitDialog(id)}
          onClose={() => setUnitDialog(null)}
          onSaved={handleUnitSaved}
        />
      )}

      {noChangesAsk && (
        <div className="ps-modal">
          <div
            className="ps-modal__dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="pc-nochanges-title"
          >
            <div className="ps-modal__title" id="pc-nochanges-title">
              Изменений не было
            </div>
            <p className="ps-modal__text">
              Запись не менялась. Сохранить без изменений или выйти?
            </p>
            <div className="ps-modal__actions">
              <button
                type="button"
                className="ps-modal__button ps-modal__button--yes"
                onClick={() => {
                  setNoChangesAsk(false);
                  void performSave();
                }}
              >
                Сохранить
              </button>
              <button
                type="button"
                className="ps-modal__button"
                onClick={() => {
                  setNoChangesAsk(false);
                  onClose();
                }}
              >
                Выйти
              </button>
              <button
                type="button"
                className="ps-modal__button"
                autoFocus
                onClick={() => setNoChangesAsk(false)}
              >
                Отмена
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
