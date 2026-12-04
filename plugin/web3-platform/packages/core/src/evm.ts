import { createPublicClient, fallback, http, type PublicClient } from "viem";
import { mainnet, sepolia, polygon, polygonAmoy, bsc, bscTestnet, arbitrum, arbitrumSepolia, optimism, optimismSepolia, base, baseSepolia, avalanche, avalancheFuji } from "viem/chains";
import type { ChainAdapter, ChainConfig, TransactionReceiptSummary } from "./types.js";

const VIEM_CHAINS: Record<number, any> = {
  [mainnet.id]: mainnet, [sepolia.id]: sepolia,
  [polygon.id]: polygon, [polygonAmoy.id]: polygonAmoy,
  [bsc.id]: bsc, [bscTestnet.id]: bscTestnet,
  [arbitrum.id]: arbitrum, [arbitrumSepolia.id]: arbitrumSepolia,
  [optimism.id]: optimism, [optimismSepolia.id]: optimismSepolia,
  [base.id]: base, [baseSepolia.id]: baseSepolia,
  [avalanche.id]: avalanche, [avalancheFuji.id]: avalancheFuji,
};

export class EvmChainAdapter implements ChainAdapter {
  readonly chain: ChainConfig;
  private readonly client: PublicClient;

  constructor(chain: ChainConfig) {
    if (chain.type !== "evm" || !chain.chainId) throw new Error(`Not an EVM chain: ${chain.id}`);
    this.chain = chain;
    const viemChain = VIEM_CHAINS[chain.chainId];
    const urls = [chain.rpc.primary, ...(chain.rpc.fallbacks ?? [])].filter((u): u is string => Boolean(u));
    const transport = urls.length > 1
      ? fallback(urls.map((u) => http(u, { timeout: 15_000, retryCount: 2 })))
      : http(urls[0], { timeout: 15_000, retryCount: 2 });
    this.client = createPublicClient({ chain: viemChain, transport }) as PublicClient;
  }

  getClient(): PublicClient { return this.client; }
  async getChainId(): Promise<number> { return this.client.getChainId(); }
  async getBalance(address: string): Promise<bigint> { return this.client.getBalance({ address: address as `0x${string}` }); }
  async getBlockNumber(): Promise<bigint> { return this.client.getBlockNumber(); }
  async getGasPrice(): Promise<bigint> { return this.client.getGasPrice(); }

  async estimateGas(tx: { account?: string; to?: string; data?: string; value?: bigint }): Promise<bigint> {
    return this.client.estimateGas({
      account: tx.account as `0x${string}` | undefined,
      to: tx.to as `0x${string}` | undefined,
      data: tx.data as `0x${string}` | undefined,
      value: tx.value,
    });
  }

  async getTransactionReceipt(hash: string): Promise<TransactionReceiptSummary> {
    const receipt = await this.client.getTransactionReceipt({ hash: hash as `0x${string}` });
    return {
      hash, chainId: this.chain.id,
      status: receipt.status === "success" ? "success" : "reverted",
      blockNumber: receipt.blockNumber, gasUsed: receipt.gasUsed,
      logs: receipt.logs as unknown[], raw: receipt,
    };
  }

  async readContract(params: { address: string; abi: unknown[]; functionName: string; args?: unknown[] }): Promise<unknown> {
    return this.client.readContract({
      address: params.address as `0x${string}`,
      abi: params.abi as any,
      functionName: params.functionName,
      args: params.args as any,
    });
  }

  async waitForTransaction(hash: string, confirmations = 1): Promise<TransactionReceiptSummary> {
    const receipt = await this.client.waitForTransactionReceipt({
      hash: hash as `0x${string}`,
      confirmations,
    });
    return {
      hash, chainId: this.chain.id,
      status: receipt.status === "success" ? "success" : "reverted",
      blockNumber: receipt.blockNumber, gasUsed: receipt.gasUsed,
      logs: receipt.logs as unknown[], raw: receipt,
    };
  }
}
