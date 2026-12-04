import type { PublicClient } from "viem";
import { parseAbi } from "viem";

export const ERC20_APPROVAL_ABI = parseAbi([
  "function allowance(address owner, address spender) view returns (uint256)",
  "function approve(address spender, uint256 amount) returns (bool)",
]);

export interface SwapQuoteRequest {
  chainId: string;
  tokenIn: `0x${string}`;
  tokenOut: `0x${string}`;
  amountIn: bigint;
  slippageBps: number;
  recipient: `0x${string}`;
}

export interface SwapQuote {
  provider: string;
  chainId: string;
  tokenIn: `0x${string}`;
  tokenOut: `0x${string}`;
  amountIn: bigint;
  amountOut: bigint;
  minAmountOut: bigint;
  slippageBps: number;
  allowanceTarget?: `0x${string}`;
  calldata?: `0x${string}`;
  to?: `0x${string}`;
  warnings: string[];
}

export interface DefiAdapter {
  readonly name: string;
  getQuote(request: SwapQuoteRequest): Promise<SwapQuote>;
}

export class UniswapV2QuoteAdapter implements DefiAdapter {
  readonly name = "uniswap-v2-compatible";

  async getQuote(request: SwapQuoteRequest): Promise<SwapQuote> {
    // Placeholder quote shape for integration; real deployments must wire router/quoter SDK.
    const amountOut = request.amountIn; // conservative placeholder, no fake price source
    const minAmountOut = (amountOut * BigInt(10_000 - request.slippageBps)) / 10_000n;
    return {
      provider: this.name,
      chainId: request.chainId,
      tokenIn: request.tokenIn,
      tokenOut: request.tokenOut,
      amountIn: request.amountIn,
      amountOut,
      minAmountOut,
      slippageBps: request.slippageBps,
      warnings: [
        "Quote is a placeholder. Configure a real router/quoter SDK before production use.",
        "Always verify token addresses, slippage, allowance, and recipient before signing.",
      ],
    };
  }
}

export async function getAllowance(client: PublicClient, token: `0x${string}`, owner: `0x${string}`, spender: `0x${string}`): Promise<bigint> {
  return client.readContract({ address: token, abi: ERC20_APPROVAL_ABI, functionName: "allowance", args: [owner, spender] });
}

export function buildApprovalTx(token: `0x${string}`, spender: `0x${string}`, amount: bigint) {
  return {
    to: token,
    abi: ERC20_APPROVAL_ABI,
    functionName: "approve" as const,
    args: [spender, amount] as const,
    warnings: ["Approvals grant token spending rights. Prefer exact approvals over unlimited approvals."],
  };
}
