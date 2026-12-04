import { DEFAULT_CHAINS } from "./chains.js";
import type { ChainConfig, ChainType } from "./types.js";

export class ChainRegistry {
  private readonly chains = new Map<string, ChainConfig>();

  constructor(initial: ChainConfig[] = DEFAULT_CHAINS) {
    for (const chain of initial) this.register(chain);
  }

  register(chain: ChainConfig): this {
    this.chains.set(chain.id, chain);
    return this;
  }

  get(id: string): ChainConfig | undefined {
    return this.chains.get(id);
  }

  require(id: string): ChainConfig {
    const chain = this.get(id);
    if (!chain) throw new Error(`Unknown chain: ${id}`);
    return chain;
  }

  list(): ChainConfig[] {
    return [...this.chains.values()];
  }

  byType(type: ChainType): ChainConfig[] {
    return this.list().filter((c) => c.type === type);
  }

  byChainId(chainId: number): ChainConfig | undefined {
    return this.list().find((c) => c.chainId === chainId);
  }

  evm(): ChainConfig[] {
    return this.byType("evm");
  }

  solana(): ChainConfig[] {
    return this.byType("solana");
  }
}

export const defaultChainRegistry = new ChainRegistry();
