import { z } from "zod";
import { verifyMessage, verifyTypedData } from "viem";

export const EvmAddressSchema = z.string().regex(/^0x[a-fA-F0-9]{40}$/);

export function isEvmAddress(value: string): value is `0x${string}` {
  return /^0x[a-fA-F0-9]{40}$/.test(value);
}

export function sanitizeHex(input: string): `0x${string}` {
  if (!/^0x[a-fA-F0-9]*$/.test(input)) throw new Error("Invalid hex value");
  return input as `0x${string}`;
}

export interface NonceRecord {
  nonce: string;
  address: string;
  issuedAt: number;
  expiresAt: number;
  used: boolean;
}

export class NonceStore {
  private readonly nonces = new Map<string, NonceRecord>();

  issue(address: string, ttlMs = 5 * 60 * 1000): NonceRecord {
    const now = Date.now();
    const record: NonceRecord = {
      nonce: crypto.randomUUID().replace(/-/g, ""),
      address: address.toLowerCase(),
      issuedAt: now,
      expiresAt: now + ttlMs,
      used: false,
    };
    this.nonces.set(record.nonce, record);
    return record;
  }

  consume(nonce: string, address: string): boolean {
    const record = this.nonces.get(nonce);
    if (!record) return false;
    if (record.used) return false;
    if (record.expiresAt < Date.now()) return false;
    if (record.address !== address.toLowerCase()) return false;
    record.used = true;
    return true;
  }
}

export async function verifyWalletSignature(params: {
  address: `0x${string}`;
  message: string;
  signature: `0x${string}`;
}): Promise<boolean> {
  return verifyMessage({
    address: params.address,
    message: params.message,
    signature: params.signature,
  });
}

export async function verifyWalletTypedData(params: Parameters<typeof verifyTypedData>[0]): Promise<boolean> {
  return verifyTypedData(params);
}

export interface TxPreview {
  chainId: string;
  to: string;
  from?: string;
  value?: string;
  data?: string;
  warnings: string[];
  risk: "low" | "medium" | "high";
}

export function previewTransaction(input: {
  chainId: string;
  to: string;
  from?: string;
  value?: string;
  data?: string;
}): TxPreview {
  const warnings: string[] = [];
  if (!isEvmAddress(input.to)) warnings.push("Target address is not a valid EVM address.");
  if (input.data && input.data !== "0x") warnings.push("Transaction contains calldata; verify contract and method before signing.");
  if (input.value && input.value !== "0" && input.value !== "0x0") warnings.push("Transaction transfers native value.");
  const risk = warnings.length >= 2 ? "high" : warnings.length === 1 ? "medium" : "low";
  return { ...input, warnings, risk };
}
