import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type PointerEvent as ReactPointerEvent,
  type ReactNode,
} from "react";
import {
  deleteProduct,
  fetchDictionaries,
  fetchDepositors,
  fetchProducts,
  fetchSupplierAttributeCodes,
  fetchSupplierAttributeOptions,
  fetchSupplierAttributes,
  fetchSuppliers,
  fetchUnits,
  UNITS_CHANGED_EVENT,
  type Product,
  type ProductDictionaries,
  type ProductFilters,
  type ProductSortKey,
  type SortDirection,
} from "./api";
import LookupDialog, {
  LookupCombo,
  type LookupColumn,
  type LookupPage,
  type LookupRecord,
} from "./LookupDialog";
import DepositorCardScreen from "./DepositorCardScreen";
import ProductLookupWindow from "./ProductLookupWindow";
import UnitCardScreen from "./UnitCardScreen";
import {
  DeleteIcon,
  EditIcon,
  ExitIcon,
  HelpIcon,
  NewIcon,
  PrintIcon,
  ResetIcon,
  SearchIcon,
  WindowViewIcon,
} from "./ProductIcons";
import { Toast, ToastStack } from "./Toasts";

type FilterTab = "general" | "extra" | "attributes" | "stock";
type ColumnKey =
  | "primary_code"
  | "description"
  | "short_description"
  | "product_template"
  | "item_template"
  | "prd_id";
type StubAction = "edit" | "print" | "help";
type NoticeTone = "info" | "warn" | "error";

interface Notice {
  tone: NoticeTone;
  text: string;
}

interface FormState {
  description: string;
  code: string;
  shortDescription: string;
  secondaryCode: string;
  barcode: string;
  templateId: string;
  logisticSiteId: string;
  trackSerial: boolean;
  shipPrice: string;
  retentionPercent: string;
  safetyFrom: string;
  safetyTo: string;
  itemTypeId: string;
  itemInactive: boolean;
  bond: boolean;
  keepKitInv: boolean;
  lotControlled: boolean;
  notInStock: boolean;
}

interface AttributeRowState {
  key: number;
  attributeId: string;
  value: string;
  include: boolean;
}

interface StockAttributeRowState {
  key: number;
  attributeId: string;
  include: boolean;
}

const FILTER_TABS: Array<{ id: FilterTab; label: string }> = [
  { id: "general", label: "Общие сведения" },
  { id: "extra", label: "Дополнительно" },
  { id: "attributes", label: "Атрибуты" },
  { id: "stock", label: "Атрибуты хранения" },
];

// Начальная ширина столбцов в пикселях. Ширину можно менять, потянув
// за границу заголовка; двойной щелчок по границе возвращает начальную.
// Таблица растягивается на всю область, а если сумма ширин больше —
// появляется горизонтальная прокрутка (текст не режется).
const COLUMNS: Array<{ key: ColumnKey; label: string; width: number; title?: string }> = [
  { key: "primary_code", label: "Код", width: 120 },
  { key: "description", label: "Описание", width: 380 },
  { key: "short_description", label: "Краткое описание", width: 170 },
  {
    key: "product_template",
    label: "Шаблон товара",
    width: 180,
    title: "Шаблон товара (назначен товару в поле «Шаблон товара»)",
  },
  {
    key: "item_template",
    label: "Товарный шаблон",
    width: 200,
    title: "Товарный шаблон (наименование товара в справочнике шаблонов)",
  },
  { key: "prd_id", label: "prd_ID", width: 80 },
];

const DEFAULT_WIDTHS: Record<ColumnKey, number> = {
  primary_code: 120,
  description: 380,
  short_description: 170,
  product_template: 180,
  item_template: 200,
  prd_id: 80,
};

const MIN_COLUMN_WIDTH = 60;

const ALL_COLUMNS_VISIBLE: Record<ColumnKey, boolean> = {
  primary_code: true,
  description: true,
  short_description: true,
  product_template: true,
  item_template: true,
  prd_id: true,
};

const PAGE_SIZES = [25, 50, 100, 200];

const EMPTY_FORM: FormState = {
  description: "",
  code: "",
  shortDescription: "",
  secondaryCode: "",
  barcode: "",
  templateId: "",
  logisticSiteId: "",
  trackSerial: false,
  shipPrice: "",
  retentionPercent: "",
  safetyFrom: "",
  safetyTo: "",
  itemTypeId: "",
  itemInactive: false,
  bond: false,
  keepKitInv: false,
  lotControlled: false,
  notInStock: false,
};

function optionalNumber(raw: string, label: string, errors: string[]): number | undefined {
  const text = raw.trim().replace(",", ".");
  if (!text) return undefined;
  const value = Number(text);
  if (!Number.isFinite(value)) {
    errors.push(label);
    return undefined;
  }
  return value;
}

function errorText(err: unknown, fallback: string): string {
  return err instanceof Error ? err.message : fallback;
}

// Выбранная запись справочника в поле формы: код и подпись для показа.
interface LookupOption {
  id: number;
  label: string;
}

function optionLabel(row: LookupRecord, ...keys: string[]): string {
  const parts = keys
    .map((key) => row[key])
    .filter((part): part is string | number => part !== null && part !== undefined && String(part).trim() !== "")
    .map((part) => String(part).trim());
  return parts.join(" - ") || `#${row.id}`;
}

// Окна подбора: поля условий и колонки таблиц — по виду серверного клиента.
// У владельцев полей условий нет (в оригинале панель команд и сразу таблица).
const DEPOSITOR_COLUMNS: LookupColumn[] = [
  { key: "code", label: "Код", width: 120 },
  { key: "name", label: "Краткое наименование", width: 240 },
  { key: "address", label: "Адрес", width: 260 },
  { key: "area", label: "Область/Район", width: 170 },
  { key: "city", label: "Город", width: 160 },
  { key: "id", label: "dep_ID", width: 80 },
];

const SUPPLIER_COLUMNS: LookupColumn[] = [
  { key: "code", label: "Код", width: 120 },
  { key: "name", label: "Краткое наименование", width: 240 },
  { key: "address", label: "Адрес", width: 260 },
  { key: "area", label: "Область/Район", width: 170 },
  { key: "city", label: "Город", width: 160 },
];

const UNIT_COLUMNS: LookupColumn[] = [
  { key: "code", label: "Код", width: 100 },
  { key: "description", label: "Описание", width: 240 },
  { key: "short_description", label: "Краткое описание", width: 140 },
  { key: "type", label: "Тип", width: 140 },
  { key: "dimension", label: "Размеры", width: 140 },
  { key: "conversion", label: "Коэффициент пересчёта", width: 160 },
  { key: "conv_exponent", label: "Степень 10", width: 90 },
  { key: "type_code", label: "utp_Code", width: 90 },
  { key: "dimension_code", label: "dim_Code", width: 90 },
  { key: "id", label: "unt_ID", width: 90 },
];

// Загрузчики строк окон подбора: отдают записи окну LookupDialog.
async function loadDepositors(params: Record<string, string>, limit: number, offset: number) {
  const page = await fetchDepositors(params.name ?? params.code ?? "", limit, offset);
  return {
    items: page.items.map((row) => ({
      id: row.id,
      code: row.code,
      name: row.name,
      address: row.address ?? null,
      area: row.area ?? null,
      city: row.city ?? null,
    })),
    total: page.total,
  };
}

async function loadSuppliers(params: Record<string, string>, limit: number, offset: number) {
  const page = await fetchSuppliers(
    {
      q: params.q,
      code: params.code,
      description: params.description,
      depositor_id: params.depositor_id,
    },
    limit,
    offset,
  );
  return {
    items: page.items.map((row) => ({
      id: row.id,
      code: row.code,
      name: row.name,
      address: row.address ?? null,
      area: row.area ?? null,
      city: row.city ?? null,
    })),
    total: page.total,
  };
}

async function loadUnits(params: Record<string, string>, limit: number, offset: number) {
  const page = await fetchUnits(
    {
      q: params.q,
      code: params.code,
      description: params.description,
      type_id: params.type_id ? Number(params.type_id) : undefined,
      dimension_id: params.dimension_id ? Number(params.dimension_id) : undefined,
    },
    limit,
    offset,
  );
  return {
    items: page.items.map((row) => ({
      id: row.id,
      code: row.code,
      description: row.description,
      short_description: row.short_description,
      type: row.type,
      dimension: row.dimension,
      conversion: row.conversion,
      conv_exponent: row.conv_exponent,
      type_code: row.type_code,
      dimension_code: row.dimension_code,
    })),
    total: page.total,
  };
}

async function loadProductRows(params: Record<string, string>, limit: number, offset: number) {
  const page = await fetchProducts(
    { code: params.code, description: params.description },
    limit,
    offset,
  );
  return {
    items: page.items.map((row) => ({
      id: row.prd_id,
      code: row.primary_code,
      description: row.description,
      short_description: row.short_description,
      template: row.product_template,
      prd_id: row.prd_id,
    })),
    total: page.total,
  };
}

// Условия и вид таблицы переживают F5: открытая вкладка после
// перезагрузки показывает те же строки, которые были на экране.
const STATE_KEY = "wms.products.state";

interface SavedState {
  activeTab?: FilterTab;
  form?: FormState;
  depositor?: LookupOption | null;
  supplier?: LookupOption | null;
  unit?: LookupOption | null;
  quickSearch?: string;
  applied?: ProductFilters;
  limit?: number;
  offset?: number;
  sort?: { key: ProductSortKey; dir: SortDirection } | null;
  attrRows?: AttributeRowState[];
  stockRows?: StockAttributeRowState[];
  visibleColumns?: Record<ColumnKey, boolean>;
  colWidths?: Record<ColumnKey, number>;
  dirty?: boolean;
}

function loadState(): SavedState | null {
  try {
    const raw = sessionStorage.getItem(STATE_KEY);
    if (!raw) return null;
    const saved = JSON.parse(raw) as SavedState;
    if (!saved || typeof saved !== "object") return null;
    return saved;
  } catch {
    return null;
  }
}

function productLabel(product: Product): string {
  return product.primary_code || `#${product.prd_id}`;
}

function cellText(product: Product, key: ColumnKey): string {
  switch (key) {
    case "primary_code":
      return product.primary_code ?? "";
    case "description":
      return product.description ?? "";
    case "short_description":
      return product.short_description ?? "";
    case "product_template":
      return product.product_template ?? "";
    case "item_template":
      return product.item_template ?? "";
    case "prd_id":
      return String(product.prd_id);
  }
}

// Экран «Товар - Поиск»: панель команд, вкладки условий
// («Общие сведения», «Дополнительно», «Атрибуты», «Атрибуты хранения»),
// таблица результатов с закреплённой шапкой и серверной пагинацией.
export default function ProductsScreen({
  active,
  onClose,
  onOpenProduct,
  onNewProduct,
  onOpenLookup,
}: {
  /** Вкладка видима: только она загружает и обновляет таблицу. */
  active: boolean;
  onClose: () => void;
  onOpenProduct: (product: Product) => void;
  /** Открыть карточку нового товара отдельной вкладкой. */
  onNewProduct: () => void;
  /** Открыть окно подбора отдельной вкладкой рабочей области. */
  onOpenLookup: (title: string, content: (close: () => void) => ReactNode) => void;
}) {
  const [saved] = useState(loadState);
  const [activeTab, setActiveTab] = useState<FilterTab>(saved?.activeTab ?? "general");
  const [form, setForm] = useState<FormState>({ ...EMPTY_FORM, ...(saved?.form ?? {}) });
  const [depositor, setDepositor] = useState<LookupOption | null>(saved?.depositor ?? null);
  const [supplier, setSupplier] = useState<LookupOption | null>(saved?.supplier ?? null);
  const [unit, setUnit] = useState<LookupOption | null>(saved?.unit ?? null);
  const [attrRows, setAttrRows] = useState<AttributeRowState[]>(saved?.attrRows ?? []);
  const [stockRows, setStockRows] = useState<StockAttributeRowState[]>(saved?.stockRows ?? []);
  const [activeAttrKey, setActiveAttrKey] = useState<number | null>(null);
  const [activeStockKey, setActiveStockKey] = useState<number | null>(null);
  const [quickSearch, setQuickSearch] = useState(saved?.quickSearch ?? "");
  const [applied, setApplied] = useState<ProductFilters>(saved?.applied ?? {});
  const [limit, setLimit] = useState(saved?.limit ?? 50);
  const [offset, setOffset] = useState(saved?.offset ?? 0);
  const [items, setItems] = useState<Product[]>([]);
  const [total, setTotal] = useState(0);
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [dictionaries, setDictionaries] = useState<ProductDictionaries | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [columnsOpen, setColumnsOpen] = useState(false);
  const [visibleColumns, setVisibleColumns] = useState<Record<ColumnKey, boolean>>({
    ...ALL_COLUMNS_VISIBLE,
    ...(saved?.visibleColumns ?? {}),
  });
  const [colWidths, setColWidths] = useState<Record<ColumnKey, number>>({
    ...DEFAULT_WIDTHS,
    ...(saved?.colWidths ?? {}),
  });
  const [sort, setSort] = useState<{ key: ProductSortKey; dir: SortDirection } | null>(
    saved?.sort ?? null,
  );
  // «Грязная» форма: условия меняли, но «Поиск» или «Сброс» не нажимали.
  const [dirty, setDirty] = useState(saved?.dirty ?? false);
  const [exitAsk, setExitAsk] = useState(false);
  const [productLookupOpen, setProductLookupOpen] = useState(false);
  // Перезагрузка списка после удаления товара.
  const [refreshKey, setRefreshKey] = useState(0);
  const nextKeyRef = useRef(1);
  const columnsRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    try {
      sessionStorage.setItem(
        STATE_KEY,
        JSON.stringify({
          activeTab,
          form,
          depositor,
          supplier,
          unit,
          quickSearch,
          applied,
          limit,
          offset,
          sort,
          attrRows,
          stockRows,
          visibleColumns,
          colWidths,
          dirty,
        } satisfies SavedState),
      );
    } catch {
      // Приватный режим без sessionStorage — просто не сохраняем.
    }
  }, [
    activeTab,
    form,
    depositor,
    supplier,
    unit,
    quickSearch,
    applied,
    limit,
    offset,
    sort,
    attrRows,
    stockRows,
    visibleColumns,
    colWidths,
    dirty,
  ]);

  useEffect(() => {
    let cancelled = false;
    fetchDictionaries()
      .then((data) => {
        if (!cancelled) setDictionaries(data);
      })
      .catch((err) => {
        if (cancelled) return;
        setNotice({
          tone: "error",
          text: `Не удалось загрузить справочники: ${errorText(err, "ошибка сети")}.`,
        });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!active) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetchProducts(applied, limit, offset, sort?.key, sort?.dir)
      .then((data) => {
        if (cancelled) return;
        setItems(data.items);
        setTotal(data.total);
      })
      .catch((err) => {
        if (cancelled) return;
        setItems([]);
        setTotal(0);
        setError(errorText(err, "Не удалось загрузить товары"));
      })
      .finally(() => {
        if (cancelled) return;
        setLoading(false);
        setLoaded(true);
      });
    return () => {
      cancelled = true;
    };
  }, [active, applied, limit, offset, sort, refreshKey]);

  useEffect(() => {
    if (!columnsOpen) return;
    function handleOutside(event: MouseEvent) {
      if (columnsRef.current && !columnsRef.current.contains(event.target as Node)) {
        setColumnsOpen(false);
      }
    }
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") setColumnsOpen(false);
    }
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("keydown", handleKey);
    };
  }, [columnsOpen]);

  const visibleCols = COLUMNS.filter((column) => visibleColumns[column.key]);
  const totalWidth = visibleCols.reduce((sum, column) => sum + colWidths[column.key], 0);
  const selectedProduct =
    selectedId === null ? null : items.find((item) => item.prd_id === selectedId) ?? null;
  const pages = Math.max(1, Math.ceil(total / limit));
  const page = Math.floor(offset / limit) + 1;
  const canPrev = !loading && offset > 0;
  const canNext = !loading && offset + limit < total;

  function setField<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((current) => ({ ...current, [key]: value }));
    setDirty(true);
  }

  function handleApply() {
    const errors: string[] = [];
    const filters: ProductFilters = {
      search: quickSearch.trim() || undefined,
      depositor_id: depositor?.id,
      supplier_id: supplier?.id,
      description: form.description.trim() || undefined,
      code: form.code.trim() || undefined,
      short_description: form.shortDescription.trim() || undefined,
      secondary_code: form.secondaryCode.trim() || undefined,
      barcode: form.barcode.trim() || undefined,
      unit_id: unit?.id,
      template_id: form.templateId ? Number(form.templateId) : undefined,
      logistic_site_id: form.logisticSiteId ? Number(form.logisticSiteId) : undefined,
      track_serial: form.trackSerial || undefined,
      ship_price: optionalNumber(form.shipPrice, "Цена единицы отгрузки", errors),
      retention_percent: optionalNumber(form.retentionPercent, "Процент блокирования", errors),
      safety_stock_from: optionalNumber(form.safetyFrom, "Резервный запас «От»", errors),
      safety_stock_to: optionalNumber(form.safetyTo, "Резервный запас «До»", errors),
      item_type_id: form.itemTypeId ? Number(form.itemTypeId) : undefined,
      item_inactive: form.itemInactive || undefined,
      bond: form.bond || undefined,
      keep_kit_inv: form.keepKitInv || undefined,
      lot_controlled: form.lotControlled || undefined,
      not_in_stock: form.notInStock || undefined,
      attributes: attrRows
        .filter((row) => row.attributeId)
        .map((row) => ({
          attribute_id: Number(row.attributeId),
          value: row.value.trim(),
          include: row.include,
        })),
      stock_attributes: stockRows
        .filter((row) => row.attributeId)
        .map((row) => ({
          attribute_id: Number(row.attributeId),
          include: row.include,
        })),
    };
    if (errors.length > 0) {
      setNotice({
        tone: "error",
        text: `Проверьте числовые поля: ${errors.join(", ")}.`,
      });
      return;
    }
    setNotice(null);
    setSelectedId(null);
    setOffset(0);
    setDirty(false);
    setApplied(filters);
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    handleApply();
  }

  function handleReset() {
    setForm(EMPTY_FORM);
    setDepositor(null);
    setSupplier(null);
    setUnit(null);
    setAttrRows([]);
    setStockRows([]);
    setActiveAttrKey(null);
    setActiveStockKey(null);
    setQuickSearch("");
    setActiveTab("general");
    setSelectedId(null);
    setNotice(null);
    setOffset(0);
    setDirty(false);
    setApplied({});
  }

  function handlePageSize(value: number) {
    setSelectedId(null);
    setLimit(value);
    setOffset(0);
  }

  function goPrev() {
    if (!canPrev) return;
    setSelectedId(null);
    setOffset(Math.max(0, offset - limit));
  }

  function goNext() {
    if (!canNext) return;
    setSelectedId(null);
    setOffset(offset + limit);
  }

  async function handleDeleteSelected() {
    if (!selectedProduct) {
      setNotice({ tone: "warn", text: "«Удалить»: сначала выберите строку в таблице результатов." });
      return;
    }
    if (!window.confirm(`Удалить товар «${productLabel(selectedProduct)}»?`)) return;
    try {
      await deleteProduct(selectedProduct.prd_id);
      setNotice({ tone: "info", text: `Товар «${productLabel(selectedProduct)}» удалён.` });
      setSelectedId(null);
      setRefreshKey((key) => key + 1);
    } catch (err) {
      setNotice({
        tone: "error",
        text: errorText(err, "Не удалось удалить товар"),
      });
    }
  }

  function explainStub(action: StubAction) {
    if (action === "edit") {
      setNotice({ tone: "warn", text: "«Изменить»: сначала выберите строку в таблице результатов." });
    } else if (action === "print") {
      setNotice({
        tone: "info",
        text: "«Печать»: печать этикеток товара в разработке; данные не изменяются.",
      });
    } else if (action === "help") {
      setNotice({
        tone: "info",
        text: "Справка: задайте условия на вкладках и нажмите «Поиск». Строка результатов выбирается щелчком, «Сброс» очищает все условия.",
      });
    }
  }

  // Поле-связка: щелчок по полю открывает окно подбора, стрелка вниз —
  // короткий список записей поверх таблицы.
  function renderLinkField(
    id: string,
    value: string,
    load: (query: string, limit: number) => Promise<LookupPage>,
    display: (row: LookupRecord) => string,
    onPick: (row: LookupRecord) => void,
    onClear: () => void,
    windowTitle: string,
    openWindow: () => void,
  ) {
    return (
      <LookupCombo
        id={id}
        value={value}
        load={load}
        display={display}
        onPick={onPick}
        onClear={onClear}
        windowTitle={windowTitle}
        onOpenWindow={openWindow}
      />
    );
  }

  function addAttrRow() {
    const key = nextKeyRef.current++;
    setAttrRows((rows) => [...rows, { key, attributeId: "", value: "", include: true }]);
    setActiveAttrKey(key);
    setDirty(true);
  }

  function updateAttrRow(key: number, patch: Partial<AttributeRowState>) {
    setAttrRows((rows) => rows.map((row) => (row.key === key ? { ...row, ...patch } : row)));
    setDirty(true);
  }

  function removeAttrRow(key: number) {
    setAttrRows((rows) => rows.filter((row) => row.key !== key));
    setActiveAttrKey((current) => (current === key ? null : current));
    setDirty(true);
  }

  function addStockRow() {
    const key = nextKeyRef.current++;
    setStockRows((rows) => [...rows, { key, attributeId: "", include: true }]);
    setActiveStockKey(key);
    setDirty(true);
  }

  function updateStockRow(key: number, patch: Partial<StockAttributeRowState>) {
    setStockRows((rows) => rows.map((row) => (row.key === key ? { ...row, ...patch } : row)));
    setDirty(true);
  }

  function removeStockRow(key: number) {
    setStockRows((rows) => rows.filter((row) => row.key !== key));
    setActiveStockKey((current) => (current === key ? null : current));
    setDirty(true);
  }

  // Щелчок по заголовку: первый раз — по возрастанию, повторный — по убыванию.
  function handleSort(key: ColumnKey) {
    setSelectedId(null);
    setSort((current) =>
      current?.key === key
        ? { key, dir: current.dir === "asc" ? "desc" : "asc" }
        : { key, dir: "asc" }
    );
    setOffset(0);
  }

  // Выход из формы: если условия меняли и не применили — спросить.
  function requestExit() {
    if (dirty) {
      setExitAsk(true);
      return;
    }
    onClose();
  }

  function toggleColumn(key: ColumnKey) {
    setVisibleColumns((current) => ({ ...current, [key]: !current[key] }));
  }

  function startResize(event: ReactPointerEvent<HTMLSpanElement>, key: ColumnKey) {
    event.preventDefault();
    event.stopPropagation();
    const startX = event.clientX;
    const startWidth = colWidths[key];
    function handleMove(moveEvent: PointerEvent) {
      const next = Math.max(MIN_COLUMN_WIDTH, Math.round(startWidth + moveEvent.clientX - startX));
      setColWidths((current) => (current[key] === next ? current : { ...current, [key]: next }));
    }
    function handleUp() {
      window.removeEventListener("pointermove", handleMove);
      window.removeEventListener("pointerup", handleUp);
      document.body.classList.remove("ps-resizing");
    }
    document.body.classList.add("ps-resizing");
    window.addEventListener("pointermove", handleMove);
    window.addEventListener("pointerup", handleUp);
  }

  function resetWidth(key: ColumnKey) {
    setColWidths((current) => ({ ...current, [key]: DEFAULT_WIDTHS[key] }));
  }

  function renderGeneral() {
    return (
      <form className="ps-form ps-form--general" onSubmit={handleSubmit} noValidate autoComplete="off">
        <div className="ps-row ps-row--two">
          <div className="ps-field ps-field--216">
            <label
              className="ps-label ps-label--link"
              htmlFor="ps-depositor"
              onClick={() => openLookup("depositor")}
            >
              Владелец товара
            </label>
            {renderLinkField(
              "ps-depositor",
              depositor?.label ?? "",
              (query, limit) => loadDepositors(query ? { code: query } : {}, limit, 0),
              (row) => optionLabel(row, "code", "name"),
              (row) => {
                setDepositor({ id: row.id, label: optionLabel(row, "code", "name") });
                setDirty(true);
              },
              () => {
                setDepositor(null);
                setDirty(true);
              },
              "Окно «Владельцы товара - Поиск»",
              () => openLookup("depositor"),
            )}
          </div>
          <div className="ps-field ps-field--216">
            <label
              className="ps-label ps-label--link"
              htmlFor="ps-supplier"
              onClick={() => openLookup("supplier")}
            >
              Поставщик
            </label>
            {renderLinkField(
              "ps-supplier",
              supplier?.label ?? "",
              (query, limit) => loadSuppliers(query ? { q: query } : {}, limit, 0),
              (row) => optionLabel(row, "code", "name"),
              (row) => {
                setSupplier({ id: row.id, label: optionLabel(row, "code", "name") });
                setDirty(true);
              },
              () => {
                setSupplier(null);
                setDirty(true);
              },
              "Окно «Поставщики - Поиск»",
              () => openLookup("supplier"),
            )}
          </div>
        </div>

        <div className="ps-row ps-row--wide">
          <div className="ps-field ps-field--216">
            <label className="ps-label" htmlFor="ps-description">
              Описание
            </label>
            <input
              id="ps-description"
              className="ps-input"
              value={form.description}
              maxLength={200}
              onChange={(event) => setField("description", event.target.value)}
            />
          </div>
          <div className="ps-field ps-field--grow">
            <label
              className="ps-label ps-label--link"
              htmlFor="ps-code"
              onClick={() => openLookup("product")}
            >
              Товар
            </label>
            <LookupCombo
              id="ps-code"
              value={form.code}
              editable
              onChange={(text) => setField("code", text)}
              load={(query, limit) => loadProductRows(query ? { code: query } : {}, limit, 0)}
              display={(row) => optionLabel(row, "code", "description")}
              onPick={(row) => setField("code", row.code ? String(row.code) : "")}
              windowTitle="Окно «Товар - Поиск»"
              onOpenWindow={() => openLookup("product")}
            />
          </div>
        </div>

        <div className="ps-row ps-row--three">
          <div className="ps-field ps-field--216">
            <label className="ps-label" htmlFor="ps-short-description">
              Краткое описание
            </label>
            <input
              id="ps-short-description"
              className="ps-input"
              value={form.shortDescription}
              maxLength={200}
              onChange={(event) => setField("shortDescription", event.target.value)}
            />
          </div>
          <div className="ps-field ps-field--216">
            <label className="ps-label" htmlFor="ps-secondary-code">
              Альтернативный код
            </label>
            <input
              id="ps-secondary-code"
              className="ps-input"
              value={form.secondaryCode}
              maxLength={100}
              onChange={(event) => setField("secondaryCode", event.target.value)}
            />
          </div>
          <div className="ps-field ps-field--216">
            <label className="ps-label" htmlFor="ps-barcode">
              Штрих-код товара
            </label>
            <input
              id="ps-barcode"
              className="ps-input"
              value={form.barcode}
              maxLength={100}
              onChange={(event) => setField("barcode", event.target.value)}
            />
          </div>
        </div>

        <div className="ps-row ps-row--two">
          <div className="ps-field ps-field--216">
            <label
              className="ps-label ps-label--link"
              htmlFor="ps-unit"
              onClick={() => openLookup("unit")}
            >
              Единица
            </label>
            {renderLinkField(
              "ps-unit",
              unit?.label ?? "",
              (query, limit) => loadUnits(query ? { q: query } : {}, limit, 0),
              (row) => optionLabel(row, "code", "description"),
              (row) => {
                setUnit({ id: row.id, label: optionLabel(row, "code", "description") });
                setDirty(true);
              },
              () => {
                setUnit(null);
                setDirty(true);
              },
              "Окно «Единица - Поиск»",
              () => openLookup("unit"),
            )}
          </div>
          <div className="ps-field ps-field--216">
            <label className="ps-label" htmlFor="ps-template">
              Шаблон товара
            </label>
            <select
              id="ps-template"
              className="ps-input ps-select"
              value={form.templateId}
              title="Шаблон товара"
              onChange={(event) => setField("templateId", event.target.value)}
            >
              <option value=""></option>
              {(dictionaries?.templates ?? []).map((option) => (
                <option key={option.id} value={String(option.id)}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
        </div>
      </form>
    );
  }

  function renderExtra() {
    return (
      <form className="ps-form ps-form--extra" onSubmit={handleSubmit} noValidate autoComplete="off">
        <div className="ps-extra">
          <div className="ps-extra__col">
            <fieldset className="ps-fieldset">
              <legend className="visually-hidden">Складской комплекс</legend>
              <label className="ps-label" htmlFor="ps-site">
                Складской комплекс
              </label>
              <select
                id="ps-site"
                className="ps-input ps-select ps-select--grey ps-extra__site"
                value={form.logisticSiteId}
                onChange={(event) => setField("logisticSiteId", event.target.value)}
              >
                <option value=""></option>
                {(dictionaries?.logistic_sites ?? []).map((option) => (
                  <option key={option.id} value={String(option.id)}>
                    {option.label}
                  </option>
                ))}
              </select>
            </fieldset>
            <label className="ps-check ps-extra__check">
              <input
                type="checkbox"
                checked={form.trackSerial}
                onChange={(event) => setField("trackSerial", event.target.checked)}
              />
              <span>Отслеживание Сер. Номера</span>
            </label>
            <div className="ps-extra__numbers">
              <div className="ps-extra__prices">
                <label className="ps-label" htmlFor="ps-ship-price">
                  Цена единицы отгрузки
                </label>
                <input
                  id="ps-ship-price"
                  className="ps-input ps-extra__num"
                  inputMode="decimal"
                  value={form.shipPrice}
                  onChange={(event) => setField("shipPrice", event.target.value)}
                />
                <label className="ps-label" htmlFor="ps-retention">
                  Процент блокирования
                </label>
                <input
                  id="ps-retention"
                  className="ps-input ps-extra__num"
                  inputMode="decimal"
                  value={form.retentionPercent}
                  onChange={(event) => setField("retentionPercent", event.target.value)}
                />
              </div>
              <fieldset className="ps-fieldset ps-fieldset--reserve">
                <legend className="ps-legend">Резервный запас</legend>
                <div className="ps-reserve__fields">
                  <label className="ps-reserve__field">
                    <span>От</span>
                    <input
                      className="ps-input"
                      inputMode="decimal"
                      aria-label="Резервный запас от"
                      value={form.safetyFrom}
                      onChange={(event) => setField("safetyFrom", event.target.value)}
                    />
                  </label>
                  <label className="ps-reserve__field">
                    <span>До</span>
                    <input
                      className="ps-input"
                      inputMode="decimal"
                      aria-label="Резервный запас до"
                      value={form.safetyTo}
                      onChange={(event) => setField("safetyTo", event.target.value)}
                    />
                  </label>
                </div>
              </fieldset>
            </div>
          </div>

          <div className="ps-extra__col">
            <fieldset className="ps-fieldset ps-fieldset--type">
              <legend className="visually-hidden">Тип товара</legend>
              <div className="ps-fieldset__title">Тип товара</div>
              <select
                className="ps-input ps-select ps-select--grey ps-extra__type"
                aria-label="Тип товара"
                value={form.itemTypeId}
                onChange={(event) => setField("itemTypeId", event.target.value)}
              >
                <option value=""></option>
                {(dictionaries?.item_types ?? []).map((option) => (
                  <option key={option.id} value={String(option.id)}>
                    {option.label}
                  </option>
                ))}
              </select>
              <label className="ps-check">
                <input
                  type="checkbox"
                  checked={form.itemInactive}
                  onChange={(event) => setField("itemInactive", event.target.checked)}
                />
                <span>Неактивный</span>
              </label>
              <label className="ps-check">
                <input
                  type="checkbox"
                  checked={form.bond}
                  onChange={(event) => setField("bond", event.target.checked)}
                />
                <span>Возвратные товары/тара</span>
              </label>
              <label className="ps-check">
                <input
                  type="checkbox"
                  checked={form.keepKitInv}
                  onChange={(event) => setField("keepKitInv", event.target.checked)}
                />
                <span>Комплекты товаров (наборы)</span>
              </label>
              <label className="ps-check">
                <input
                  type="checkbox"
                  checked={form.lotControlled}
                  onChange={(event) => setField("lotControlled", event.target.checked)}
                />
                <span>Контроль номеров партий</span>
              </label>
            </fieldset>
            <label className="ps-check ps-extra__standalone">
              <input
                type="checkbox"
                checked={form.notInStock}
                onChange={(event) => setField("notInStock", event.target.checked)}
              />
              <span>Товары, отсутствующие на складе</span>
            </label>
          </div>
        </div>
      </form>
    );
  }

  function renderAttributes() {
    const attributes = dictionaries?.product_attributes ?? [];
    return (
      <form className="ps-form ps-form--table" onSubmit={handleSubmit} noValidate autoComplete="off">
        <div className="ps-attr-wrap">
          <table className="ps-attr-grid" aria-label="Условия по атрибутам товара">
            <colgroup>
              <col style={{ width: "20px" }} />
              <col style={{ width: "220px" }} />
              <col style={{ width: "250px" }} />
              <col style={{ width: "170px" }} />
              <col style={{ width: "112px" }} />
              <col style={{ width: "28px" }} />
              <col />
            </colgroup>
            <thead>
              <tr>
                <th className="ps-attr-grid__marker" aria-label="Текущая строка" />
                <th>Название атрибута</th>
                <th>Код</th>
                <th>Значение</th>
                <th>Критерий</th>
                <th className="ps-attr-grid__actions" aria-label="Действия" />
                <th className="ps-attr-grid__filler" aria-hidden="true" />
              </tr>
            </thead>
            <tbody>
              {attrRows.map((row) => {
                const attribute = attributes.find((item) => String(item.id) === row.attributeId);
                const options = attribute?.options ?? [];
                return (
                  <tr key={row.key} className="ps-attr-grid__row">
                    <td className="ps-attr-grid__marker">
                      {row.key === activeAttrKey ? "▶" : ""}
                    </td>
                    <td>
                      <select
                        className="ps-grid-select"
                        aria-label="Название атрибута"
                        value={row.attributeId}
                        onFocus={() => setActiveAttrKey(row.key)}
                        onChange={(event) =>
                          updateAttrRow(row.key, { attributeId: event.target.value, value: "" })
                        }
                      >
                        <option value=""></option>
                        {attributes.map((item) => (
                          <option key={item.id} value={String(item.id)}>
                            {item.label}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>
                      {!row.attributeId ? null : options.length === 0 ? (
                        <span
                          className="ps-grid-muted"
                          title="Для атрибута нет списка значений — введите значение вручную"
                        >
                          —
                        </span>
                      ) : (
                        <select
                          className="ps-grid-select"
                          aria-label="Код атрибута"
                          value={options.some((option) => option.value === row.value) ? row.value : ""}
                          onFocus={() => setActiveAttrKey(row.key)}
                          onChange={(event) =>
                            updateAttrRow(row.key, { value: event.target.value })
                          }
                        >
                          <option value="">—</option>
                          {options.map((option, index) => (
                            <option key={`${option.value}-${index}`} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      )}
                    </td>
                    <td>
                      <input
                        className="ps-grid-input"
                        aria-label="Значение атрибута"
                        value={row.value}
                        maxLength={256}
                        onFocus={() => setActiveAttrKey(row.key)}
                        onChange={(event) =>
                          updateAttrRow(row.key, { value: event.target.value })
                        }
                      />
                    </td>
                    <td>
                      <select
                        className="ps-grid-select"
                        aria-label="Критерий атрибута"
                        value={row.include ? "include" : "exclude"}
                        onFocus={() => setActiveAttrKey(row.key)}
                        onChange={(event) =>
                          updateAttrRow(row.key, { include: event.target.value === "include" })
                        }
                      >
                        <option value="include">Включить</option>
                        <option value="exclude">Исключить</option>
                      </select>
                    </td>
                    <td className="ps-attr-grid__actions">
                      <button
                        type="button"
                        className="ps-grid-remove"
                        title="Удалить строку атрибута"
                        aria-label="Удалить строку атрибута"
                        onClick={() => removeAttrRow(row.key)}
                      >
                        ×
                      </button>
                    </td>
                    <td className="ps-attr-grid__filler" aria-hidden="true" />
                  </tr>
                );
              })}
              <tr className="ps-attr-grid__add-row">
                <td className="ps-attr-grid__marker">*</td>
                <td colSpan={6}>
                  <button type="button" className="ps-attr-grid__add" onClick={addAttrRow}>
                    Добавить строку
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </form>
    );
  }

  function renderStockAttributes() {
    const stockAttributes = dictionaries?.stock_attributes ?? [];
    return (
      <form className="ps-form ps-form--table" onSubmit={handleSubmit} noValidate autoComplete="off">
        <div className="ps-attr-wrap">
          <table className="ps-attr-grid ps-attr-grid--stock" aria-label="Условия по атрибутам хранения">
            <colgroup>
              <col style={{ width: "20px" }} />
              <col style={{ width: "300px" }} />
              <col style={{ width: "112px" }} />
              <col style={{ width: "28px" }} />
              <col />
            </colgroup>
            <thead>
              <tr>
                <th className="ps-attr-grid__marker" aria-label="Текущая строка" />
                <th>Атрибут запаса/склада</th>
                <th>Критерий</th>
                <th className="ps-attr-grid__actions" aria-label="Действия" />
                <th className="ps-attr-grid__filler" aria-hidden="true" />
              </tr>
            </thead>
            <tbody>
              {stockRows.map((row) => (
                <tr key={row.key} className="ps-attr-grid__row">
                  <td className="ps-attr-grid__marker">
                    {row.key === activeStockKey ? "▶" : ""}
                  </td>
                  <td>
                    <select
                      className="ps-grid-select"
                      aria-label="Атрибут запаса/склада"
                      value={row.attributeId}
                      onFocus={() => setActiveStockKey(row.key)}
                      onChange={(event) =>
                        updateStockRow(row.key, { attributeId: event.target.value })
                      }
                    >
                      <option value=""></option>
                      {stockAttributes.map((item) => (
                        <option key={item.id} value={String(item.id)}>
                          {item.label}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <select
                      className="ps-grid-select"
                      aria-label="Критерий атрибута хранения"
                      value={row.include ? "include" : "exclude"}
                      onFocus={() => setActiveStockKey(row.key)}
                      onChange={(event) =>
                        updateStockRow(row.key, { include: event.target.value === "include" })
                      }
                    >
                      <option value="include">Включить</option>
                      <option value="exclude">Исключить</option>
                    </select>
                  </td>
                  <td className="ps-attr-grid__actions">
                    <button
                      type="button"
                      className="ps-grid-remove"
                      title="Удалить строку атрибута хранения"
                      aria-label="Удалить строку атрибута хранения"
                      onClick={() => removeStockRow(row.key)}
                    >
                      ×
                    </button>
                  </td>
                  <td className="ps-attr-grid__filler" aria-hidden="true" />
                </tr>
              ))}
              <tr className="ps-attr-grid__add-row">
                <td className="ps-attr-grid__marker">*</td>
                <td colSpan={4}>
                  <button type="button" className="ps-attr-grid__add" onClick={addStockRow}>
                    Добавить строку
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </form>
    );
  }

  // Окна подбора открываются вкладками рабочей области, а не поверх таблицы.
  function openLookup(kind: "depositor" | "supplier" | "unit" | "product") {
    if (kind === "depositor") {
      onOpenLookup("Владельцы товара - Поиск", (close) => (
        <LookupDialog
          inTab
          title="Владельцы товара - Поиск"
          sections="none"
          columns={DEPOSITOR_COLUMNS}
          load={loadDepositors}
          onNew={() =>
            onOpenLookup("Владельцы товара - Управление : новый", (cardClose) => (
              <DepositorCardScreen depositorId={0} onClose={cardClose} />
            ))
          }
          onEdit={(row) =>
            onOpenLookup(
              `Владельцы товара - Управление : ${optionLabel(row, "code", "name")}`,
              (cardClose) => (
                <DepositorCardScreen depositorId={row.id} onClose={cardClose} />
              ),
            )
          }
          onChoose={(row) => {
            setDepositor({ id: row.id, label: optionLabel(row, "code", "name") });
            setDirty(true);
            close();
          }}
          onClose={close}
        />
      ));
      return;
    }
    if (kind === "supplier") {
      onOpenLookup("Поставщики - Поиск", (close) => (
        <LookupDialog
          inTab
          title="Поставщики - Поиск"
          sections="tabs"
          fields={[
            { key: "code", label: "Код", width: 216, row: 1 },
            {
              key: "depositor_id",
              label: "Владелец товара",
              width: 216,
              row: 1,
              labelLink: true,
              options: (dictionaries?.depositors ?? []).map((option) => ({
                value: String(option.id),
                label: option.label,
              })),
            },
            { key: "description", label: "Описание", width: 452, row: 2 },
          ]}
          columns={SUPPLIER_COLUMNS}
          load={loadSuppliers}
          loadAttributes={async (id) => {
            const rows = await fetchSupplierAttributes(id);
            return rows.map((row) => ({
              id: row.id,
              attribute_id: row.attribute_id,
              code: row.code,
              name: row.name,
              value: row.value ?? null,
            }));
          }}
          loadAttributeOptions={async () => {
            const options = await fetchSupplierAttributeOptions();
            return options.map((option) => ({
              value: String(option.id),
              label: `${option.code ?? ""} - ${option.name ?? ""}`,
              code: option.code,
            }));
          }}
          loadAttributeCodes={async (attributeId) => {
            const codes = await fetchSupplierAttributeCodes(Number(attributeId));
            return codes.map((item) => ({
              value: String(item.id),
              label: item.value ?? item.code ?? "",
              code: item.code,
            }));
          }}
          onChoose={(row) => {
            setSupplier({ id: row.id, label: optionLabel(row, "code", "name") });
            setDirty(true);
            close();
          }}
          onClose={close}
        />
      ));
      return;
    }
    if (kind === "unit") {
      onOpenLookup("Единица - Поиск", (close) => (
        <LookupDialog
          inTab
          title="Единица - Поиск"
          sections="filters"
          fields={[
            { key: "code", label: "Код", width: 216, row: 1 },
            { key: "description", label: "Описание", width: 300, row: 1 },
            {
              key: "type_id",
              label: "Тип",
              width: 216,
              row: 2,
              options: (dictionaries?.unit_types ?? []).map((option) => ({
                value: String(option.id),
                label: option.label,
              })),
            },
            {
              key: "dimension_id",
              label: "Размеры",
              width: 216,
              row: 2,
              options: (dictionaries?.dimensions ?? []).map((option) => ({
                value: String(option.id),
                label: option.label,
              })),
            },
          ]}
          columns={UNIT_COLUMNS}
          load={loadUnits}
          reloadEvent={UNITS_CHANGED_EVENT}
          onNew={() =>
            onOpenLookup("Единица - Управление : новый", (cardClose) => (
              <UnitCardScreen unitId={0} onClose={cardClose} onOpenSearch={() => openLookup("unit")} />
            ))
          }
          onEdit={(row) =>
            onOpenLookup(
              `Единица - Управление : ${optionLabel(row, "code", "description")}`,
              (cardClose) => (
                <UnitCardScreen unitId={row.id} onClose={cardClose} onOpenSearch={() => openLookup("unit")} />
              ),
            )
          }
          onChoose={(row) => {
            setUnit({ id: row.id, label: optionLabel(row, "code", "description") });
            setDirty(true);
            close();
          }}
          onClose={close}
        />
      ));
      return;
    }
    // Кнопка-бинокль открывает малое окно поверх таблицы, а не вкладку
    // рабочей области (эталон вендора, 2026-12-25).
    setProductLookupOpen(true);
  }

  function renderTab() {
    if (activeTab === "general") return renderGeneral();
    if (activeTab === "extra") return renderExtra();
    if (activeTab === "attributes") return renderAttributes();
    return renderStockAttributes();
  }

  return (
    <section className="product-search" aria-label="Товар - Поиск">
      <div className="ps-toolbar" role="toolbar" aria-label="Команды экрана Товар - Поиск">
        <button
          type="button"
          className="ps-tool"
          title="Выполнить поиск по заданным условиям"
          onClick={handleApply}
        >
          <SearchIcon />
          <span>Поиск</span>
          <span className="ps-caret" aria-hidden="true" />
        </button>
        <button
          type="button"
          className="ps-tool"
          title="Очистить условия и обновить список"
          onClick={handleReset}
        >
          <ResetIcon />
          <span>Сброс</span>
        </button>
        <button type="button" className="ps-tool" onClick={onNewProduct}>
          <NewIcon />
          <span>Новый</span>
        </button>
        <button
          type="button"
          className="ps-tool"
          onClick={() => {
            if (selectedProduct) onOpenProduct(selectedProduct);
            else explainStub("edit");
          }}
        >
          <EditIcon />
          <span>Изменить</span>
        </button>
        <button type="button" className="ps-tool" onClick={handleDeleteSelected}>
          <DeleteIcon />
          <span>Удалить</span>
        </button>
        <button type="button" className="ps-tool" onClick={() => explainStub("print")}>
          <PrintIcon />
          <span>Печать</span>
        </button>
        <button type="button" className="ps-tool" onClick={() => explainStub("help")}>
          <HelpIcon />
          <span>Помощь</span>
        </button>
        <button type="button" className="ps-tool" onClick={requestExit}>
          <ExitIcon />
          <span>Выход</span>
        </button>
        <div className="ps-columns" ref={columnsRef}>
          <span className="ps-toolbar__sep" aria-hidden="true" />
          <button
            type="button"
            className="ps-tool ps-tool--icon"
            title="Настройка вида окна (видимость колонок)"
            aria-label="Настройка вида окна"
            aria-haspopup="true"
            aria-expanded={columnsOpen}
            onClick={() => setColumnsOpen((open) => !open)}
          >
            <WindowViewIcon />
            <span className="ps-caret" aria-hidden="true" />
          </button>
          {columnsOpen && (
            <div className="ps-columns__menu" role="group" aria-label="Видимые колонки таблицы">
              <div className="ps-columns__title">Колонки таблицы</div>
              {COLUMNS.map((column) => (
                <label key={column.key} className="ps-columns__item">
                  <input
                    type="checkbox"
                    checked={visibleColumns[column.key]}
                    onChange={() => toggleColumn(column.key)}
                  />
                  <span>{column.title ?? column.label}</span>
                </label>
              ))}
              <button
                type="button"
                className="ps-columns__reset"
                onClick={() => setVisibleColumns({ ...ALL_COLUMNS_VISIBLE })}
              >
                Показать все
              </button>
            </div>
          )}
        </div>
        <div className="ps-toolbar__spacer" />
        <input
          className="ps-quick"
          aria-label="Быстрый поиск по коду или описанию"
          title="Быстрый поиск по коду или описанию (Enter)"
          value={quickSearch}
          maxLength={100}
          onChange={(event) => {
            setQuickSearch(event.target.value);
            setDirty(true);
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              handleApply();
            } else if (event.key === "Escape") {
              setQuickSearch("");
            }
          }}
        />
        <button
          type="button"
          className="ps-nav"
          title="Предыдущая страница"
          aria-label="Предыдущая страница"
          disabled={!canPrev}
          onClick={goPrev}
        >
          ◀
        </button>
        <button
          type="button"
          className="ps-nav"
          title="Следующая страница"
          aria-label="Следующая страница"
          disabled={!canNext}
          onClick={goNext}
        >
          ▶
        </button>
      </div>

      <div className="ps-tabs-row">
        <div className="ps-filter-tabs" role="tablist" aria-label="Условия поиска">
          {FILTER_TABS.map((tab) => {
            const active = tab.id === activeTab;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                id={`ps-tab-${tab.id}`}
                aria-selected={active}
                aria-controls="ps-filter-panel"
                className={`ps-filter-tab${active ? " ps-filter-tab--active" : ""}`}
                onClick={() => setActiveTab(tab.id)}
              >
                {tab.label}
              </button>
            );
          })}
        </div>
      </div>

      <ToastStack>
        {notice && (
          <Toast
            text={notice.text}
            tone={notice.tone}
            onClose={() => setNotice(null)}
          />
        )}
      </ToastStack>

      <div
        className="ps-filter-panel"
        id="ps-filter-panel"
        role="tabpanel"
        aria-labelledby={`ps-tab-${activeTab}`}
      >
        {renderTab()}
      </div>

      <div className="ps-table-area">
        <div
          className={`ps-grid-wrap${loading ? " ps-grid-wrap--loading" : ""}`}
          aria-busy={loading}
        >
          <table
            className="ps-grid"
            style={{ width: `max(100%, ${totalWidth}px)` }}
            aria-label="Результаты поиска товаров"
          >
            <colgroup>
              {visibleCols.map((column) => (
                <col key={column.key} style={{ width: `${colWidths[column.key]}px` }} />
              ))}
            </colgroup>
            <thead>
              <tr>
                {visibleCols.map((column) => {
                  const sorted = sort?.key === column.key ? sort.dir : null;
                  return (
                  <th
                    key={column.key}
                    scope="col"
                    title={column.title ?? column.label}
                    aria-sort={sorted === "asc" ? "ascending" : sorted === "desc" ? "descending" : "none"}
                  >
                    <button
                      type="button"
                      className={`ps-grid__sort${sorted ? " ps-grid__sort--active" : ""}`}
                      title={`Сортировать по столбцу «${column.label}»`}
                      onClick={() => handleSort(column.key)}
                    >
                      <span className="ps-grid__th">{column.label}</span>
                      <span className="ps-grid__arrow" aria-hidden="true">
                        {sorted === "asc" ? "▲" : sorted === "desc" ? "▼" : ""}
                      </span>
                    </button>
                    <span
                      className="ps-grid__resize"
                      role="separator"
                      aria-orientation="vertical"
                      aria-label={`Изменить ширину столбца «${column.label}»`}
                      title="Потяните, чтобы изменить ширину столбца; двойной щелчок — сброс"
                      onPointerDown={(event) => startResize(event, column.key)}
                      onDoubleClick={() => resetWidth(column.key)}
                    />
                  </th>
                  );
                })}
              </tr>
            </thead>
            <tbody>
              {loading && !loaded && (
                <tr className="ps-grid__message-row">
                  <td className="ps-grid__message" colSpan={visibleCols.length}>
                    Загрузка…
                  </td>
                </tr>
              )}
              {error && (
                <tr className="ps-grid__message-row">
                  <td className="ps-grid__message ps-grid__message--error" colSpan={visibleCols.length}>
                    {error}
                  </td>
                </tr>
              )}
              {!error && loaded && !loading && items.length === 0 && (
                <tr className="ps-grid__message-row">
                  <td className="ps-grid__message" colSpan={visibleCols.length}>
                    Ничего не найдено
                  </td>
                </tr>
              )}
              {items.map((product) => {
                const selected = product.prd_id === selectedId;
                return (
                  <tr
                    key={product.prd_id}
                    className={`ps-grid__row${selected ? " ps-grid__row--selected" : ""}`}
                    aria-selected={selected}
                    title="Двойной щелчок — открыть карточку товара"
                    onMouseDown={(event) => {
                      // Выделяем при нажатии, а не при отпускании: протяжка
                      // мышью по строкам не должна снимать выбор.
                      if (event.button === 0) setSelectedId(product.prd_id);
                    }}
                    onDoubleClick={() => onOpenProduct(product)}
                  >
                    {visibleCols.map((column) => {
                      const text = cellText(product, column.key);
                      return (
                        <td key={column.key} title={text || undefined}>
                          {text}
                        </td>
                      );
                    })}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="ps-pager">
          <span>Всего: {total}</span>
          <span>
            Стр. {page} из {pages}
          </span>
          <span className="ps-pager__spacer" />
          <label className="ps-pager__label">
            На странице:
            <select
              className="ps-pager__select"
              value={limit}
              aria-label="Число строк на странице"
              onChange={(event) => handlePageSize(Number(event.target.value))}
            >
              {PAGE_SIZES.map((size) => (
                <option key={size} value={size}>
                  {size}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      {productLookupOpen && (
        <ProductLookupWindow
          depositors={dictionaries?.depositors ?? []}
          attributes={dictionaries?.product_attributes ?? []}
          onChoose={(row) => {
            setField("code", row.code);
            setProductLookupOpen(false);
          }}
          onClose={() => setProductLookupOpen(false)}
        />
      )}

      {exitAsk && (
        <div className="ps-modal">
          <div
            className="ps-modal__dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="ps-exit-title"
          >
            <div className="ps-modal__title" id="ps-exit-title">
              Выйти без сохранения?
            </div>
            <p className="ps-modal__text">
              Условия поиска изменены. Если выйти, они не будут применены.
            </p>
            <div className="ps-modal__actions">
              <button
                type="button"
                className="ps-modal__button ps-modal__button--yes"
                onClick={() => {
                  setExitAsk(false);
                  setDirty(false);
                  onClose();
                }}
              >
                Да
              </button>
              <button
                type="button"
                className="ps-modal__button"
                autoFocus
                onClick={() => setExitAsk(false)}
              >
                Нет
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
