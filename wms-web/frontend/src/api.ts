// Тонкий слой поверх /api/*. credentials: "include" — чтобы cookie сессии
// уходила и приходила вместе с запросом (см. docs/modules/00-auth.md).

export interface LoginResponse {
  usr_id: number;
  usr_login: string;
  language_id?: number | null;
  logistic_site_id?: number | null;
}

// Что показать в списках «Язык» и «Складской комплекс» до ввода пароля.
export interface LoginOption {
  id: number;
  name: string;
  code?: string | null;
}

export interface LoginOptions {
  languages: LoginOption[];
  sites: LoginOption[];
  language_id: number | null;
  logistic_site_id: number | null;
}

export interface Product {
  prd_id: number;
  primary_code: string | null;
  secondary_code: string | null;
  description: string | null;
  short_description: string | null;
  inactive: boolean;
  template_flag: boolean;
  product_template: string | null;
  item_template: string | null;
}

export interface ProductListResponse {
  items: Product[];
  limit: number;
  offset: number;
  total: number;
}

// Колонки, по которым сервер умеет сортировать таблицу результатов.
export type ProductSortKey =
  | "primary_code"
  | "description"
  | "short_description"
  | "product_template"
  | "item_template"
  | "prd_id";

export type SortDirection = "asc" | "desc";

export interface AttributeFilterPayload {
  attribute_id: number;
  value: string;
  include: boolean;
}

export interface StockAttributeFilterPayload {
  attribute_id: number;
  include: boolean;
}

export interface ProductFilters {
  search?: string;
  active?: boolean | null;
  depositor_id?: number;
  supplier_id?: number;
  description?: string;
  code?: string;
  short_description?: string;
  secondary_code?: string;
  barcode?: string;
  unit_id?: number;
  template_id?: number;
  logistic_site_id?: number;
  ship_price?: number;
  retention_percent?: number;
  safety_stock_from?: number;
  safety_stock_to?: number;
  track_serial?: boolean;
  item_type_id?: number;
  item_inactive?: boolean;
  bond?: boolean;
  keep_kit_inv?: boolean;
  lot_controlled?: boolean;
  not_in_stock?: boolean;
  attributes?: AttributeFilterPayload[];
  stock_attributes?: StockAttributeFilterPayload[];
}

export interface DictionaryOption {
  id: number;
  label: string;
}

export interface AttributeListOption {
  value: string;
  label: string;
  parent_attribute_id?: number | null;
  parent_value?: string | null;
}

export interface ProductAttributeDictionary {
  id: number;
  label: string;
  options: AttributeListOption[];
}

export interface LogisticSiteOption extends DictionaryOption {
  default_lu_id: number | null;
}

export interface LogisticUnitOption extends DictionaryOption {
  site_id: number | null;
}

export interface ProductDictionaries {
  depositors: DictionaryOption[];
  logistic_sites: LogisticSiteOption[];
  units: DictionaryOption[];
  templates: DictionaryOption[];
  item_types: DictionaryOption[];
  product_attributes: ProductAttributeDictionary[];
  stock_attributes: DictionaryOption[];
  reserve_reasons: DictionaryOption[];
  storage_systems: DictionaryOption[];
  logistic_units: LogisticUnitOption[];
  barcode_types: DictionaryOption[];
  unit_types: DictionaryOption[];
  dimensions: DictionaryOption[];
  unit_use_levels: DictionaryOption[];
  geometries: DictionaryOption[];
  length_units: DictionaryOption[];
  volume_units: DictionaryOption[];
  weight_units: DictionaryOption[];
  transaction_types: DictionaryOption[];
}

export interface SupplierOut {
  id: number;
  code: string | null;
  name: string | null;
  address?: string | null;
  area?: string | null;
  city?: string | null;
}

export interface SupplierListResponse {
  items: SupplierOut[];
  limit: number;
  offset: number;
  total: number;
}

export interface SupplierAttribute {
  id: number;
  attribute_id: number;
  code: string | null;
  name: string | null;
  value?: string | null;
}

export interface SupplierAttributeOption {
  id: number;
  code: string | null;
  name: string | null;
}

export interface SupplierAttributeCode {
  id: number;
  code: string | null;
  value: string | null;
}

export interface DepositorOut {
  id: number;
  code: string | null;
  name: string | null;
  address?: string | null;
  area?: string | null;
  city?: string | null;
}

export interface DepositorListResponse {
  items: DepositorOut[];
  limit: number;
  offset: number;
  total: number;
}

export interface DepositorLocationRow {
  id: number;
  logistic_site_id: number | null;
  logistic_site: string | null;
  receipt_location_id: number | null;
  receipt_location: string | null;
  return_location_id: number | null;
  return_location: string | null;
  picking_location_id: number | null;
  picking_location: string | null;
  putaway_scenario_id: number | null;
  putaway_scenario: string | null;
  leave_picking_priority: boolean;
}

export interface DepositorStockAttributeRow {
  id: number;
  attribute_id: number | null;
  label: string | null;
}

export interface DepositorOrderAttributeRow {
  id: number;
  attribute_id: number | null;
  label: string | null;
  required: boolean;
  use_default_value: boolean;
}

export interface DepositorDetail {
  id: number;
  code: string | null;
  company_id: number | null;
  company: string | null;
  order_type_id: number | null;
  order_type: string | null;
  memo: string | null;
  validation: string | null;
  flags: Record<string, boolean>;
  companies: DictionaryOption[];
  order_types: DictionaryOption[];
  location_rows: DepositorLocationRow[];
  stock_attribute_rows: DepositorStockAttributeRow[];
  stock_attributes: DictionaryOption[];
  order_attribute_rows: DepositorOrderAttributeRow[];
  logistic_sites: DictionaryOption[];
  receipt_locations: DictionaryOption[];
  return_locations: DictionaryOption[];
  picking_locations: DictionaryOption[];
  putaway_scenarios: DictionaryOption[];
}

export interface DepositorSaveLocationRow {
  id: number | null;
  logistic_site_id: number | null;
  receipt_location_id: number | null;
  return_location_id: number | null;
  picking_location_id: number | null;
  putaway_scenario_id: number | null;
  leave_picking_priority: boolean;
}

export interface DepositorSaveStockAttributeRow {
  id: number | null;
  attribute_id: number | null;
}

export interface DepositorSaveOrderAttributeRow {
  id: number | null;
  attribute_id: number | null;
  required: boolean;
  use_default_value: boolean;
}

export interface DepositorSavePayload {
  code: string | null;
  company_id: number | null;
  order_type_id: number | null;
  memo: string | null;
  validation: string | null;
  flags: Record<string, boolean>;
  location_rows: DepositorSaveLocationRow[];
  stock_attribute_rows: DepositorSaveStockAttributeRow[];
  order_attribute_rows: DepositorSaveOrderAttributeRow[];
}

export interface UnitOut {
  id: number;
  code: string | null;
  description: string | null;
  short_description: string | null;
  type: string | null;
  dimension: string | null;
  conversion: number | null;
  conv_exponent: number | null;
  type_code: number | null;
  dimension_code: number | null;
}

export interface UnitListResponse {
  items: UnitOut[];
  limit: number;
  offset: number;
  total: number;
}

// Карточка «Товар - Управление»

export interface ProductDetailGeneral {
  prd_id: number;
  primary_code: string | null;
  secondary_code: string | null;
  description: string | null;
  short_description: string | null;
  inactive: boolean;
  template_flag: boolean;
  template_id: number | null;
  product_template: string | null;
  item_template: string | null;
  item_type_id: number | null;
  item_type: string | null;
  packing_material: boolean;
  bond: boolean;
  allow_free_stock_attr: boolean;
  lot_controlled: boolean;
  variant_controlled: boolean;
  var_code_generate: boolean;
  variant_seq: number | null;
  use_whole_unit: boolean;
  use_ext_inv: boolean;
  allocate_qc_stock: boolean;
  keep_kit_inv: boolean;
  no_account_stock: boolean;
}

export interface ProductDetailExtra {
  keep_pick_tasks_in_su: boolean;
  put_by_fifo: boolean;
  try_put_in_picking_sector: boolean;
  merge_dif_alt_qty: boolean;
  receipt_reserve_reason_id: number | null;
  qty_per_order_label: number | null;
}

export interface ProductDetailLSRow {
  id: number;
  logistic_site_id: number | null;
  logistic_site: string;
  track_serial: boolean;
  sn_top_pack: boolean;
  sn_per_sscc: boolean;
  safety_stock: number | null;
  retention_percent: number | null;
  ship_price: number | null;
  reorder_review_period: number | null;
  po_lead_time: number | null;
  replenishment_qty: number | null;
  replenishment_unit: string | null;
  replenishment_unit_id: number | null;
  default_lu_id: number | null;
  default_lu: string | null;
}

export interface ProductStoreSysRow {
  id: number;
  storage_system_id: number | null;
  storage_system: string | null;
  priority: number | null;
}

export interface ProductRetainRow {
  id: number;
  attribute_id: number | null;
  attribute: string | null;
  code: string | null;
  value: string | null;
}

export interface ProductSaveStoreSysRow {
  id: number | null;
  storage_system_id: number | null;
  priority: number | null;
}

export interface ProductSaveRetainRow {
  id: number | null;
  attribute_id: number | null;
  code: string | null;
  value: string | null;
}

export interface ProductUnitRow {
  id: number;
  unit_id: number | null;
  code: string | null;
  label: string | null;
  use_level: string | null;
  is_minimum: boolean;
  parent_id: number | null;
  parent_quantity: number | null;
}

export interface ProductUnitConversionRow {
  id: number;
  converted_unit_id: number | null;
  converted_unit: string | null;
  reference_unit_id: number | null;
  reference_unit: string | null;
  conversion: number | null;
  conv_exponent: number | null;
}

export interface ProductAttributeRow {
  id: number;
  attribute_id: number | null;
  code: string | null;
  label: string | null;
  value: string | null;
  value_label: string | null;
  order: number | null;
  required_for_storage: boolean;
  not_for_putting: boolean;
}

export interface ProductStockAttributeRow {
  id: number;
  attribute_id: number | null;
  code: string | null;
  label: string | null;
  multiple_values: boolean;
  unique_per_cu: boolean;
  use_in_variant: boolean;
  use_in_lot: boolean;
  use_in_inv: boolean;
  use_in_extra_inv: boolean;
  order_preference: boolean;
  policy_priority: number | null;
}

export interface ProductBarcodeRow {
  id: number;
  barcode: string | null;
  barcode_type_id: number | null;
  unit_id: number | null;
  unit: string | null;
  barcode_type: string | null;
  multiplier: number | null;
  memo: string | null;
  use_in_cont_label: boolean;
}

export interface ProductSupplierRow {
  id: number;
  supplier: string;
  product_code: string | null;
  product_description: string | null;
}

export interface ProductBondRow {
  id: number;
  product_id: number | null;
  product: string;
  quantity: number | null;
  bond_quantity: number | null;
  unit: string | null;
}

export interface ProductSubstituteRow {
  id: number;
  product_id: number | null;
  product: string;
  replaced_qty: number | null;
  substitute_qty: number | null;
  priority: number | null;
  use_attributes: boolean;
}

export interface ProductDetail {
  general: ProductDetailGeneral;
  extra: ProductDetailExtra;
  formula: { lot_formula: string | null; lot_seq: number | null; lot_last_seq_ref_val: string | null };
  validation: { script: string | null; use_local: boolean };
  owners: Array<{ id: number; depositor_id: number; label: string }>;
  ls_rows: ProductDetailLSRow[];
  store_sys_rows: ProductStoreSysRow[];
  retain_rows: ProductRetainRow[];
  units: ProductUnitRow[];
  unit_conversions: ProductUnitConversionRow[];
  attributes: ProductAttributeRow[];
  stock_attributes: ProductStockAttributeRow[];
  barcodes: ProductBarcodeRow[];
  suppliers: ProductSupplierRow[];
  bonds: ProductBondRow[];
  substitutes: ProductSubstituteRow[];
}

// Строки таблиц карточки при сохранении; id <= 0 — новая строка.
export interface ProductSaveLSRow {
  id: number | null;
  logistic_site_id: number | null;
  track_serial: boolean;
  sn_top_pack: boolean;
  sn_per_sscc: boolean;
  safety_stock: number | null;
  retention_percent: number | null;
  ship_price: number | null;
  reorder_review_period: number | null;
  po_lead_time: number | null;
  replenishment_qty: number | null;
  replenishment_unit_id: number | null;
  default_lu_id: number | null;
}

export interface ProductSaveAttributeRow {
  id: number | null;
  attribute_id: number | null;
  value: string | null;
  order: number | null;
  required_for_storage: boolean;
  not_for_putting: boolean;
}

export interface ProductSaveStockAttributeRow {
  id: number | null;
  attribute_id: number | null;
  multiple_values: boolean;
  unique_per_cu: boolean;
  use_in_variant: boolean;
  use_in_lot: boolean;
  use_in_inv: boolean;
  use_in_extra_inv: boolean;
  order_preference: boolean;
  policy_priority: number | null;
}

export interface ProductSaveBarcodeRow {
  id: number | null;
  barcode: string | null;
  barcode_type_id: number | null;
  unit_id: number | null;
  multiplier: number | null;
  memo: string | null;
  use_in_cont_label: boolean;
}

export interface ProductSaveUnitConversionRow {
  id: number | null;
  converted_unit_id: number;
  reference_unit_id: number;
  conversion: number;
  conv_exponent: number | null;
}

// Поля карточки со статусом edit из спецификации главы 1.
export interface ProductSavePayload {
  primary_code: string | null;
  secondary_code: string | null;
  description: string | null;
  short_description: string | null;
  item_type_id: number | null;
  template_flag: boolean;
  // create-only (011): отправляется только при создании товара.
  template_id?: number | null;
  inactive: boolean;
  lot_controlled: boolean;
  variant_controlled: boolean;
  var_code_generate: boolean;
  allow_free_stock_attr: boolean;
  no_account_stock: boolean;
  packing_material: boolean;
  keep_kit_inv: boolean;
  allocate_qc_stock: boolean;
  use_ext_inv: boolean;
  use_whole_unit: boolean;
  bond: boolean;
  keep_pick_tasks_in_su: boolean;
  put_by_fifo: boolean;
  try_put_in_picking_sector: boolean;
  merge_dif_alt_qty: boolean;
  receipt_reserve_reason_id: number | null;
  qty_per_order_label: number | null;
  lot_formula: string | null;
  lot_last_seq_ref_val: string | null;
  validation: string | null;
  use_local_validation: boolean;
  owners: number[];
  ls_rows: ProductSaveLSRow[];
  store_sys_rows: ProductSaveStoreSysRow[];
  retain_rows: ProductSaveRetainRow[];
  attributes: ProductSaveAttributeRow[];
  stock_attributes: ProductSaveStockAttributeRow[];
  barcodes: ProductSaveBarcodeRow[];
  unit_conversion_rows: ProductSaveUnitConversionRow[];
}

async function parseErrorDetail(response: Response): Promise<string> {
  try {
    const body = await response.json();
    if (typeof body?.detail === "string") return body.detail;
  } catch {
    // тело не JSON — оставим общее сообщение
  }
  return `Ошибка сервера (${response.status})`;
}

export async function login(
  loginValue: string,
  password: string,
  languageId: number | null = null,
  logisticSiteId: number | null = null
): Promise<LoginResponse> {
  const response = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({
      login: loginValue,
      password,
      language_id: languageId,
      logistic_site_id: logisticSiteId,
    }),
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

// Списки языка и комплекса для введённого логина (форма входа).
export async function fetchLoginOptions(loginValue: string): Promise<LoginOptions> {
  const params = new URLSearchParams({ login: loginValue });
  const response = await fetch(`/api/auth/login-options?${params}`, { credentials: "include" });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

// Коды форм с правом чтения: по ним главное окно убирает пункты меню.
export async function fetchReadableForms(): Promise<string[]> {
  const response = await fetch("/api/auth/forms", { credentials: "include" });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  const body = (await response.json()) as { forms?: unknown };
  return Array.isArray(body.forms) ? body.forms.filter((code): code is string => typeof code === "string") : [];
}

// Окно «Подключиться к серверу»: список серверов задан на backend окружением.

export interface ServerOption {
  id: string;
  label: string;
  host: string;
}

export interface ServerState {
  current: ServerOption;
  options: ServerOption[];
  database: string;
  login: string;
}

export async function fetchServerState(): Promise<ServerState> {
  const response = await fetch("/api/server", { credentials: "include" });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function connectServer(id: string): Promise<ServerState> {
  const response = await fetch("/api/server/connect", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ id }),
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function logout(): Promise<void> {
  await fetch("/api/auth/logout", { method: "POST", credentials: "include" });
}

// Текущий пользователь по cookie сессии: после перезагрузки страницы вход
// сохраняется, пока серверная сессия жива.
export async function fetchMe(): Promise<LoginResponse> {
  const response = await fetch("/api/auth/me", { credentials: "include" });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

// Последний введённый логин. Пароль не хранится.
const LOGIN_STORAGE_KEY = "wms.login";

export function rememberedLogin(): string {
  try {
    return localStorage.getItem(LOGIN_STORAGE_KEY) ?? "";
  } catch {
    return "";
  }
}

export function rememberLogin(value: string): void {
  try {
    const login = value.trim();
    if (login) localStorage.setItem(LOGIN_STORAGE_KEY, login);
  } catch {
    // Приватный режим без localStorage — просто не запоминаем.
  }
}

export async function fetchProducts(
  filters: ProductFilters,
  limit: number,
  offset: number,
  sort?: ProductSortKey | null,
  direction?: SortDirection
): Promise<ProductListResponse> {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  if (sort) {
    params.set("sort", sort);
    params.set("direction", direction ?? "asc");
  }
  for (const [key, value] of Object.entries(filters)) {
    if (value === undefined || value === null || value === "") continue;
    if (key === "active") {
      if (value === true || value === false) params.set(key, value ? "true" : "false");
      continue;
    }
    if (typeof value === "boolean") {
      if (value) params.set(key, "true");
      continue;
    }
    if (Array.isArray(value)) {
      if (value.length > 0) params.set(key, JSON.stringify(value));
      continue;
    }
    params.set(key, String(value));
  }
  const response = await fetch(`/api/products?${params.toString()}`, { credentials: "include" });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function fetchDictionaries(): Promise<ProductDictionaries> {
  const response = await fetch("/api/products/dictionaries", { credentials: "include" });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function fetchProductDetail(prd_id: number): Promise<ProductDetail> {
  const response = await fetch(`/api/products/${prd_id}`, { credentials: "include" });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

// Сохранение карточки — одной транзакцией (решение 2026-12-23, docs/DECISIONS.md).
export async function saveProduct(
  prd_id: number,
  payload: ProductSavePayload,
): Promise<ProductDetail> {
  const response = await fetch(`/api/products/${prd_id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function createProduct(payload: ProductSavePayload): Promise<ProductDetail> {
  const response = await fetch("/api/products", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function deleteProduct(prd_id: number): Promise<void> {
  const response = await fetch(`/api/products/${prd_id}`, {
    method: "DELETE",
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
}

// --- «Единицы измерения - Управление» (013): карточка единицы товара ---

export interface ProductUnitGeneral {
  itu_id: number;
  unit_id: number | null;
  unit: string | null;
  use_level_id: number | null;
  use_level: string | null;
  alternate_stock: boolean;
  is_minimum: boolean;
  is_ship: boolean;
  is_order_default: boolean;
  is_receiving_default: boolean;
  is_balance: boolean;
  is_porder_default: boolean;
  is_min_receiving: boolean;
  is_input: boolean;
  record_per_unit: boolean;
  record_in_trans_type_id: number | null;
  record_in_trans_type: string | null;
}

export interface ProductUnitExtra {
  pick_whole: boolean;
  pick_from_stock: boolean;
  qty_not_defaulted: boolean;
  stock_control: boolean;
  var_upper_limit: number | null;
  var_lower_limit: number | null;
  var_percent: boolean;
  use_as_net_weight: boolean;
  variable_dead_weight: boolean;
  exceed_order_limit: number | null;
}

export interface ProductUnitPackType {
  container: boolean;
  sscc_code: number | null;
  stowage_factor: number | null;
  length: number | null;
  width: number | null;
  height: number | null;
  length_unit_id: number | null;
  volume: number | null;
  volume_unit_id: number | null;
  geometry_id: number | null;
  empty_dimensions: boolean;
  dead_weight: number | null;
  net_weight: number | null;
  weight_unit_id: number | null;
}

export interface ProductUnitHierarchyRow {
  id: number;
  child_item_unit_id: number | null;
  child: string | null;
  quantity: number | null;
  layers: number | null;
}

export interface ProductUnitDetail {
  general: ProductUnitGeneral;
  extra: ProductUnitExtra;
  pack_type: ProductUnitPackType;
  hierarchy: ProductUnitHierarchyRow[];
}

export interface ProductUnitSavePayload {
  unit_id: number;
  use_level_id: number;
  alternate_stock: boolean;
  is_minimum: boolean;
  is_ship: boolean;
  is_order_default: boolean;
  is_receiving_default: boolean;
  is_balance: boolean;
  is_porder_default: boolean;
  is_min_receiving: boolean;
  is_input: boolean;
  record_per_unit: boolean;
  record_in_trans_type_id: number | null;
  pick_whole: boolean;
  pick_from_stock: boolean;
  qty_not_defaulted: boolean;
  stock_control: boolean;
  var_upper_limit: number | null;
  var_lower_limit: number | null;
  var_percent: boolean;
  use_as_net_weight: boolean;
  variable_dead_weight: boolean;
  exceed_order_limit: number | null;
  pack_type: ProductUnitPackType;
  hierarchy: Array<{
    child_item_unit_id: number;
    quantity: number;
    layers: number | null;
  }>;
}

export async function fetchProductUnit(
  prd_id: number,
  itu_id: number,
): Promise<ProductUnitDetail> {
  const response = await fetch(`/api/products/${prd_id}/units/${itu_id}`, {
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function createProductUnit(
  prd_id: number,
  payload: ProductUnitSavePayload,
): Promise<ProductUnitDetail> {
  const response = await fetch(`/api/products/${prd_id}/units`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function saveProductUnit(
  prd_id: number,
  itu_id: number,
  payload: ProductUnitSavePayload,
): Promise<ProductUnitDetail> {
  const response = await fetch(`/api/products/${prd_id}/units/${itu_id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function deleteProductUnit(prd_id: number, itu_id: number): Promise<void> {
  const response = await fetch(`/api/products/${prd_id}/units/${itu_id}`, {
    method: "DELETE",
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
}

export interface SupplierFilters {
  q?: string;
  code?: string;
  description?: string;
  depositor_id?: string;
}

export async function fetchSuppliers(
  filters: SupplierFilters = {},
  limit = 50,
  offset = 0,
): Promise<SupplierListResponse> {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  for (const [key, value] of Object.entries(filters)) {
    if (value && value.trim()) params.set(key, value.trim());
  }
  const response = await fetch(`/api/products/suppliers?${params.toString()}`, {
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function fetchSupplierAttributes(id: number): Promise<SupplierAttribute[]> {
  const response = await fetch(`/api/products/suppliers/${id}/attributes`, {
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function fetchSupplierAttributeOptions(): Promise<SupplierAttributeOption[]> {
  const response = await fetch("/api/products/supplier-attribute-options", {
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function fetchSupplierAttributeCodes(
  attributeId: number,
): Promise<SupplierAttributeCode[]> {
  const params = new URLSearchParams({ attribute_id: String(attributeId) });
  const response = await fetch(`/api/products/supplier-attribute-codes?${params.toString()}`, {
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function fetchDepositors(
  q: string,
  limit = 50,
  offset = 0,
): Promise<DepositorListResponse> {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  if (q.trim()) params.set("q", q.trim());
  const response = await fetch(`/api/products/depositors?${params.toString()}`, {
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function fetchDepositorDetail(id: number): Promise<DepositorDetail> {
  const response = await fetch(`/api/products/depositors/${id}`, { credentials: "include" });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function createDepositor(
  payload: DepositorSavePayload,
): Promise<DepositorDetail> {
  const response = await fetch("/api/products/depositors", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function saveDepositor(
  id: number,
  payload: DepositorSavePayload,
): Promise<DepositorDetail> {
  const response = await fetch(`/api/products/depositors/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function deleteDepositor(id: number): Promise<void> {
  const response = await fetch(`/api/products/depositors/${id}`, {
    method: "DELETE",
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
}

export interface UnitFilters {
  q?: string;
  code?: string;
  description?: string;
  type_id?: number;
  dimension_id?: number;
}

export async function fetchUnits(
  filters: UnitFilters,
  limit = 50,
  offset = 0,
): Promise<UnitListResponse> {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  if (filters.q?.trim()) params.set("q", filters.q.trim());
  if (filters.code?.trim()) params.set("code", filters.code.trim());
  if (filters.description?.trim()) params.set("description", filters.description.trim());
  if (filters.type_id) params.set("type_id", String(filters.type_id));
  if (filters.dimension_id) params.set("dimension_id", String(filters.dimension_id));
  const response = await fetch(`/api/products/units?${params.toString()}`, {
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

// --- Справочник единиц измерения (020/021, docs/modules/02-unit.md) ---

export interface UnitSearchRow {
  id: number;
  code: string | null;
  description: string | null;
  short_description: string | null;
  type_id: number | null;
  type: string | null;
  dimension_id: number | null;
  dimension: string | null;
  conversion: number | null;
  conv_exponent: number | null;
  rounding: number | null;
  is_base: boolean;
}

export interface UnitSearchResponse {
  items: UnitSearchRow[];
  limit: number;
  offset: number;
  total: number;
}

export type UnitSortKey =
  | "code"
  | "description"
  | "short_description"
  | "type"
  | "dimension"
  | "conversion"
  | "conv_exponent"
  | "rounding"
  | "is_base"
  | "unt_id";

export interface UnitMeasureOption {
  id: number;
  label: string;
  conversion: number | null;
  conv_exponent: number | null;
  is_base: boolean;
}

export interface UnitDictionaries {
  unit_types: DictionaryOption[];
  dimensions: DictionaryOption[];
  base_pack_types: DictionaryOption[];
  geometries: DictionaryOption[];
  length_units: UnitMeasureOption[];
  volume_units: UnitMeasureOption[];
  weight_units: UnitMeasureOption[];
  units: UnitMeasureOption[];
  product_attributes: ProductAttributeDictionary[];
  bond_products: DictionaryOption[];
}

export interface UnitGeneral {
  unt_id: number;
  code: string | null;
  description: string | null;
  short_description: string | null;
  type_id: number | null;
  dimension_id: number | null;
  conversion: number | null;
  conv_exponent: number | null;
  rounding: number | null;
  is_base: boolean;
  variable_dead_weight: boolean;
  is_dimension_base: boolean;
  dimension_base_unit: string | null;
}

export interface UnitPackType {
  base_pack_type_id: number | null;
  geometry_id: number | null;
  length: number | null;
  width: number | null;
  height: number | null;
  length_unit_id: number | null;
  volume: number | null;
  volume_unit_id: number | null;
  dead_weight: number | null;
  weight_unit_id: number | null;
  max_weight: number | null;
  packing_volume: number | null;
  packing_height: number | null;
  packing_height_margin: number | null;
  weight_deviation: number | null;
  wdev_percent: boolean;
  bond_item_id: number | null;
  keep_empty_bond_in_loc: boolean;
  single_attr_per_item: string | null;
  sscc_code: number | null;
  empty_dimensions: boolean;
  container: boolean;
  single_content: boolean;
  retain_empty: boolean;
  mixed: boolean;
  packing_pack_type: boolean;
  multiple_billing_packs: boolean;
  transport_container: boolean;
  single_item: boolean;
}

export interface UnitAttributeRow {
  id: number;
  attribute_id: number | null;
  attribute: string | null;
  value: string | null;
}

export interface UnitConversionRow {
  id: number;
  reference_unit_id: number | null;
  conversion: number | null;
  conv_exponent: number | null;
}

export interface UnitDetail {
  general: UnitGeneral;
  pack_type: UnitPackType;
  attributes: UnitAttributeRow[];
  conversions: UnitConversionRow[];
}

export interface UnitAttributeSaveRow {
  attribute_id: number;
  value: string;
}

export interface UnitConversionSaveRow {
  reference_unit_id: number;
  conversion: number;
  conv_exponent: number;
}

export interface UnitSavePayload {
  code: string;
  description: string | null;
  short_description: string | null;
  type_id: number;
  dimension_id: number;
  conversion: number | null;
  conv_exponent: number | null;
  rounding: number;
  is_base: boolean;
  variable_dead_weight: boolean;
  pack_type: UnitPackType;
  attributes: UnitAttributeSaveRow[];
  conversions: UnitConversionSaveRow[];
}

/** Событие окна после сохранения/удаления единицы: окно «Единица - Поиск»
 * перечитывает список, чтобы новая запись появилась без ручного поиска. */
export const UNITS_CHANGED_EVENT = "wms:units-changed";

/** Двойной щелчок по списку «Единица» в окне 013 открывает карточку 021
 * вкладкой рабочей области (как в оригинале, INFERRED 2026-12-29). */
export const OPEN_UNIT_EVENT = "wms:open-unit";

export async function fetchUnitSearch(
  filters: UnitFilters,
  limit = 50,
  offset = 0,
  sort?: UnitSortKey | null,
  direction?: SortDirection,
): Promise<UnitSearchResponse> {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  if (filters.q?.trim()) params.set("q", filters.q.trim());
  if (filters.code?.trim()) params.set("code", filters.code.trim());
  if (filters.description?.trim()) params.set("description", filters.description.trim());
  if (filters.type_id) params.set("type_id", String(filters.type_id));
  if (filters.dimension_id) params.set("dimension_id", String(filters.dimension_id));
  if (sort) {
    params.set("sort", sort);
    params.set("direction", direction ?? "asc");
  }
  const response = await fetch(`/api/units?${params.toString()}`, {
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function fetchUnitDictionaries(): Promise<UnitDictionaries> {
  const response = await fetch("/api/units/dictionaries", { credentials: "include" });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function fetchUnitDetail(id: number): Promise<UnitDetail> {
  const response = await fetch(`/api/units/${id}`, { credentials: "include" });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function createUnit(payload: UnitSavePayload): Promise<UnitDetail> {
  const response = await fetch("/api/units", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function saveUnit(id: number, payload: UnitSavePayload): Promise<UnitDetail> {
  const response = await fetch(`/api/units/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function deleteUnit(id: number): Promise<void> {
  const response = await fetch(`/api/units/${id}`, {
    method: "DELETE",
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
}
