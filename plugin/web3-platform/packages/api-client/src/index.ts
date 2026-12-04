export interface StorefrontProduct {
  id: string;
  seller_address: string;
  chain_id: string;
  contract_address?: string | null;
  token_address?: string | null;
  price: string;
  currency: string;
  stock: number;
  metadata_uri: string;
  name: string;
  description?: string | null;
  image_url?: string | null;
  active: number | boolean;
  created_at: number;
  updated_at: number;
}

export interface CreateProductInput {
  chainId: string;
  contractAddress?: string;
  tokenAddress?: string;
  price: string;
  currency: string;
  stock: number;
  metadataUri: string;
  name: string;
  description?: string;
  imageUrl?: string;
  active?: boolean;
}

export interface StorefrontOrder {
  id: string;
  product_id: string;
  buyer_address: string;
  seller_address: string;
  chain_id: string;
  tx_hash?: string | null;
  quantity: number;
  unit_price: string;
  total_paid: string;
  payment_token?: string | null;
  status: string;
  created_at: number;
}

export interface ApiClientConfig {
  baseUrl: string;
  getAuthToken?: () => string | undefined;
}

export class Web3ApiClient {
  constructor(private readonly config: ApiClientConfig) {}

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers = new Headers(init.headers);
    if (!(init.body instanceof FormData)) headers.set("content-type", "application/json");
    const token = this.config.getAuthToken?.();
    if (token) headers.set("authorization", `Bearer ${token}`);
    const res = await fetch(`${this.config.baseUrl}${path}`, { ...init, headers });
    if (!res.ok) throw new Error(`API ${res.status}: ${await res.text()}`);
    return (await res.json()) as T;
  }

  get<T>(path: string) { return this.request<T>(path); }
  post<T>(path: string, body: unknown) { return this.request<T>(path, { method: "POST", body: JSON.stringify(body) }); }
  getNonce(address: string) { return this.get<{ nonce: string; expiresAt: number; message: string }>(`/auth/nonce?address=${encodeURIComponent(address)}`); }
  verifySignature(payload: { address: string; message: string; signature: string }) { return this.post<{ token: string; address: string; expiresAt: number }>(`/auth/verify`, payload); }
  getCatalog(params?: { chainId?: string; includeInactive?: boolean }) {
    const q = new URLSearchParams();
    if (params?.chainId) q.set("chainId", params.chainId);
    if (params?.includeInactive) q.set("includeInactive", "true");
    const suffix = q.toString() ? `?${q.toString()}` : "";
    return this.get<{ items: StorefrontProduct[] }>(`/storefront/catalog${suffix}`);
  }
  createProduct(payload: CreateProductInput) { return this.post<{ id: string }>(`/storefront/products`, payload); }
  createOrder(payload: { productId: string; quantity: number; txHash?: string; paymentToken?: string }) { return this.post<{ id: string; totalPaid: string; status: string; warning?: string }>(`/storefront/orders`, payload); }
  getOrders() { return this.get<{ items: StorefrontOrder[] }>(`/storefront/orders`); }
  verifyOrder(orderId: string) { return this.post<{ id: string; status: string; blockNumber?: string; txHash?: string }>(`/storefront/orders/${encodeURIComponent(orderId)}/verify`, {}); }
}