import type { ChainAdapter, ChainConfig } from "./types.js";
import { EvmChainAdapter } from "./evm.js";
import { SolanaChainAdapter } from "./adapters-solana.js";

export function createChainAdapter(chain: ChainConfig): ChainAdapter {
  if (chain.type === "evm") return new EvmChainAdapter(chain);
  if (chain.type === "solana") return new SolanaChainAdapter(chain);
  const exhaustive: never = chain.type;
  throw new Error(`Unsupported chain type: ${exhaustive}`);
}
