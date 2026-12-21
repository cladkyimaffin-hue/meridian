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
  inactive: boolean;
}

export interface ProductListResponse {
  items: Product[];
  limit: number;
  offset: number;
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
  search: string,
  limit: number,
  offset: number,
  active: boolean | null = null
): Promise<ProductListResponse> {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  if (search) params.set("search", search);
  if (active !== null) params.set("active", active ? "true" : "false");
  const response = await fetch(`/api/products?${params.toString()}`, { credentials: "include" });
  if (!response.ok) throw new Error(await parseErrorDetail(response));
  return response.json();
}
