import { createPublicClient, http, parseAbi, type PublicClient } from "viem";
import type { ChainConfig } from "@web3coders/core";

export const ERC20_ABI = parseAbi([
  "function name() view returns (string)",
  "function symbol() view returns (string)",
  "function decimals() view returns (uint8)",
  "function totalSupply() view returns (uint256)",
  "function balanceOf(address owner) view returns (uint256)",
  "function allowance(address owner, address spender) view returns (uint256)",
  "function approve(address spender, uint256 value) returns (bool)",
  "function transfer(address to, uint256 value) returns (bool)",
]);

export const ERC721_ABI = parseAbi([
  "function name() view returns (string)",
  "function symbol() view returns (string)",
  "function balanceOf(address owner) view returns (uint256)",
  "function ownerOf(uint256 tokenId) view returns (address)",
  "function tokenURI(uint256 tokenId) view returns (string)",
  "function safeTransferFrom(address from, address to, uint256 tokenId)",
]);

export const ERC1155_ABI = parseAbi([
  "function uri(uint256 id) view returns (string)",
  "function balanceOf(address account, uint256 id) view returns (uint256)",
  "function balanceOfBatch(address[] accounts, uint256[] ids) view returns (uint256[])",
  "function safeTransferFrom(address from, address to, uint256 id, uint256 amount, bytes data)",
]);

export interface ContractDefinition {
  name: string;
  address: `0x${string}`;
  abi: unknown[];
  chainId: string;
  standard?: "ERC20" | "ERC721" | "ERC1155" | "ERC4626" | "CUSTOM";
}

export class AbiRegistry {
  private readonly defs = new Map<string, ContractDefinition>();

  register(def: ContractDefinition): this {
    this.defs.set(`${def.chainId}:${def.address.toLowerCase()}`, def);
    return this;
  }

  get(chainId: string, address: string): ContractDefinition | undefined {
    return this.defs.get(`${chainId}:${address.toLowerCase()}`);
  }

  list(chainId?: string): ContractDefinition[] {
    const all = [...this.defs.values()];
    return chainId ? all.filter((d) => d.chainId === chainId) : all;
  }
}

export class ContractService {
  private readonly client: PublicClient;

  constructor(chain: ChainConfig) {
    const url = chain.rpc.primary ?? chain.rpc.fallbacks?.[0];
    this.client = createPublicClient({ transport: url ? http(url) : http() });
  }

  async read<T = unknown>(params: { address: `0x${string}`; abi: unknown[]; functionName: string; args?: unknown[] }): Promise<T> {
    return (await this.client.readContract({
      address: params.address,
      abi: params.abi as any,
      functionName: params.functionName,
      args: params.args as any,
    })) as T;
  }

  async getReceipt(hash: `0x${string}`) {
    return this.client.getTransactionReceipt({ hash });
  }
}
