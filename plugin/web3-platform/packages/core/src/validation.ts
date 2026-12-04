import { z } from "zod";
import type { ChainConfig } from "./types.js";

export const AddressSchema = z.string().min(1);
export const EvmAddressSchema = z.string().regex(/^0x[a-fA-F0-9]{40}$/, "Invalid EVM address");

export const ChainConfigSchema = z.object({
  id: z.string().min(1),
  chainId: z.number().int().positive().optional(),
  type: z.enum(["evm", "solana"]),
  category: z.string().min(1),
  name: z.string().min(1),
  shortName: z.string().min(1),
  testnet: z.boolean(),
  nativeCurrency: z.object({ name: z.string(), symbol: z.string(), decimals: z.number().int().nonnegative() }),
  rpc: z.object({ primary: z.string().url().optional(), fallbacks: z.array(z.string().url()).optional(), ws: z.string().url().optional() }),
  blockExplorer: z.object({ name: z.string(), url: z.string().url(), apiUrl: z.string().url().optional() }).optional(),
  contracts: z.object({ multicall3: z.string().optional(), ensRegistry: z.string().optional() }).optional(),
  capabilities: z.object({
    walletConnect: z.boolean(),
    smartContracts: z.boolean(),
    nft: z.boolean(),
    defi: z.boolean(),
    signTypedData: z.boolean(),
  }),
});

export function validateChainConfig(chain: unknown): ChainConfig {
  return ChainConfigSchema.parse(chain) as ChainConfig;
}

export function isEvmAddress(value: string): boolean {
  return /^0x[a-fA-F0-9]{40}$/.test(value);
}

export function assertEvmAddress(value: string): asserts value is `0x${string}` {
  if (!isEvmAddress(value)) throw new Error(`Invalid EVM address: ${value}`);
}
