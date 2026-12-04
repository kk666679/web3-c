export type ChainType = "evm" | "solana";

export type ChainCategory =
  | "ethereum"
  | "polygon"
  | "bnb"
  | "arbitrum"
  | "optimism"
  | "base"
  | "avalanche"
  | "solana"
  | "evm-compatible";

export interface NativeCurrency {
  name: string;
  symbol: string;
  decimals: number;
}

export interface RpcConfig {
  primary?: string;
  fallbacks?: string[];
  ws?: string;
}

export interface ExplorerConfig {
  name: string;
  url: string;
  apiUrl?: string;
}

export interface ChainConfig {
  id: string;
  chainId?: number;
  type: ChainType;
  category: ChainCategory;
  name: string;
  shortName: string;
  testnet: boolean;
  nativeCurrency: NativeCurrency;
  rpc: RpcConfig;
  blockExplorer?: ExplorerConfig;
  contracts?: {
    multicall3?: `0x${string}`;
    ensRegistry?: `0x${string}`;
  };
  capabilities: {
    walletConnect: boolean;
    smartContracts: boolean;
    nft: boolean;
    defi: boolean;
    signTypedData: boolean;
  };
}

export interface ChainAdapter {
  readonly chain: ChainConfig;
  getBalance(address: string): Promise<bigint>;
  getChainId(): Promise<number | string>;
  estimateGas?(tx: unknown): Promise<bigint>;
  getTransactionReceipt?(hash: string): Promise<unknown>;
  readContract?(params: unknown): Promise<unknown>;
}

export interface TransactionRequest {
  chainId: string;
  to: string;
  from?: string;
  value?: bigint | string;
  data?: string;
  nonce?: number;
  gasLimit?: bigint | string;
  maxFeePerGas?: bigint | string;
  maxPriorityFeePerGas?: bigint | string;
}

export interface TransactionReceiptSummary {
  hash: string;
  chainId: string;
  status: "success" | "reverted" | "pending" | "unknown";
  blockNumber?: bigint;
  gasUsed?: bigint;
  logs?: unknown[];
  raw?: unknown;
}

export interface Web3PlatformConfig {
  chains: ChainConfig[];
  defaultChainId: string;
}
