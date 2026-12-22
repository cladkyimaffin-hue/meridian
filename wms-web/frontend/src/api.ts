// Тонкий слой поверх /api/*. credentials: "include" — чтобы cookie сессии
// уходила и приходила вместе с запросом (см. docs/modules/00-auth.md).

export interface LoginResponse {
  usr_id: number;
  usr_login: string;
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
}

export interface ProductAttributeDictionary {
  id: number;
  label: string;
  options: AttributeListOption[];
}

export interface ProductDictionaries {
  depositors: DictionaryOption[];
  logistic_sites: DictionaryOption[];
  units: DictionaryOption[];
  templates: DictionaryOption[];
  item_types: DictionaryOption[];
  product_attributes: ProductAttributeDictionary[];
  stock_attributes: DictionaryOption[];
}

export interface SupplierOut {
  id: number;
  code: string | null;
  name: string | null;
}

export interface SupplierListResponse {
  items: SupplierOut[];
  total: number;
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

export async function login(loginValue: string, password: string): Promise<LoginResponse> {
  const response = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ login: loginValue, password }),
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}

export async function logout(): Promise<void> {
  await fetch("/api/auth/logout", { method: "POST", credentials: "include" });
}

export async function fetchProducts(
  filters: ProductFilters,
  limit: number,
  offset: number
): Promise<ProductListResponse> {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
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

export async function fetchSuppliers(q: string, limit = 50): Promise<SupplierListResponse> {
  const params = new URLSearchParams({ limit: String(limit) });
  if (q.trim()) params.set("q", q.trim());
  const response = await fetch(`/api/products/suppliers?${params.toString()}`, {
    credentials: "include",
  });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}
