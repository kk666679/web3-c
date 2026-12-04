import type { ChainAdapter, ChainConfig, TransactionReceiptSummary } from "./types.js";
import { RpcProviderManager } from "./rpc.js";

export class SolanaChainAdapter implements ChainAdapter {
  readonly chain: ChainConfig;
  private readonly rpc: RpcProviderManager;

  constructor(chain: ChainConfig) {
    if (chain.type !== "solana") throw new Error(`Not a Solana chain: ${chain.id}`);
    this.chain = chain;
    this.rpc = new RpcProviderManager(chain);
  }

  async getChainId(): Promise<string> {
    const genesis = await this.rpc.call<string>({ method: "getGenesisHash" });
    return genesis;
  }

  async getBalance(address: string): Promise<bigint> {
    const result = await this.rpc.call<{ value: number }>({ method: "getBalance", params: [address] });
    return BigInt(result?.value ?? 0);
  }

  async getTransactionReceipt(hash: string): Promise<TransactionReceiptSummary> {
    const result = await this.rpc.call<any>({
      method: "getTransaction",
      params: [hash, { encoding: "json", maxSupportedTransactionVersion: 0 }],
    });
    const status = result?.meta?.err ? "reverted" : result ? "success" : "unknown";
    return { hash, chainId: this.chain.id, status, raw: result };
  }
}
