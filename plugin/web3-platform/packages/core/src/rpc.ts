import type { ChainConfig } from "./types.js";

export interface RpcRequest {
  method: string;
  params?: unknown[];
}

export interface RpcProviderOptions {
  timeoutMs?: number;
  retries?: number;
  retryDelayMs?: number;
  circuitBreakerThreshold?: number;
  circuitBreakerResetMs?: number;
}

interface CircuitState {
  failures: number;
  openedAt?: number;
}

export class RpcProviderManager {
  private readonly timeoutMs: number;
  private readonly retries: number;
  private readonly retryDelayMs: number;
  private readonly cbThreshold: number;
  private readonly cbResetMs: number;
  private readonly circuits = new Map<string, CircuitState>();

  constructor(private readonly chain: ChainConfig, options: RpcProviderOptions = {}) {
    this.timeoutMs = options.timeoutMs ?? 15_000;
    this.retries = options.retries ?? 2;
    this.retryDelayMs = options.retryDelayMs ?? 350;
    this.cbThreshold = options.circuitBreakerThreshold ?? 3;
    this.cbResetMs = options.circuitBreakerResetMs ?? 30_000;
  }

  endpoints(): string[] {
    const urls = [this.chain.rpc.primary, ...(this.chain.rpc.fallbacks ?? [])];
    return [...new Set(urls.filter((u): u is string => Boolean(u)))];
  }

  private circuitOpen(url: string): boolean {
    const state = this.circuits.get(url);
    if (!state?.openedAt) return false;
    if (Date.now() - state.openedAt > this.cbResetMs) {
      this.circuits.set(url, { failures: 0 });
      return false;
    }
    return true;
  }

  private recordFailure(url: string): void {
    const state = this.circuits.get(url) ?? { failures: 0 };
    state.failures += 1;
    if (state.failures >= this.cbThreshold) state.openedAt = Date.now();
    this.circuits.set(url, state);
  }

  private recordSuccess(url: string): void {
    this.circuits.set(url, { failures: 0 });
  }

  private async sleep(ms: number): Promise<void> {
    await new Promise((resolve) => setTimeout(resolve, ms));
  }

  async call<T = unknown>(request: RpcRequest): Promise<T> {
    const endpoints = this.endpoints();
    if (endpoints.length === 0) {
      throw new Error(`No RPC endpoints configured for chain ${this.chain.id}`);
    }

    let lastError: unknown;
    for (const url of endpoints) {
      if (this.circuitOpen(url)) continue;
      for (let attempt = 0; attempt <= this.retries; attempt++) {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), this.timeoutMs);
        try {
          const res = await fetch(url, {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ jsonrpc: "2.0", id: 1, ...request }),
            signal: controller.signal,
          });
          if (!res.ok) throw new Error(`RPC ${res.status} ${res.statusText}`);
          const body = (await res.json()) as { result?: T; error?: { message?: string; code?: number } };
          if (body.error) throw new Error(body.error.message ?? `RPC error ${body.error.code ?? ""}`.trim());
          this.recordSuccess(url);
          return body.result as T;
        } catch (err) {
          lastError = err;
          this.recordFailure(url);
          if (attempt < this.retries) await this.sleep(this.retryDelayMs * (attempt + 1));
        } finally {
          clearTimeout(timer);
        }
      }
    }

    throw lastError instanceof Error ? lastError : new Error(String(lastError));
  }
}
