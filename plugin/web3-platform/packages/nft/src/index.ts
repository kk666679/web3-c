import { z } from "zod";

export const Erc20MetadataSchema = z.object({
  address: z.string().regex(/^0x[a-fA-F0-9]{40}$/),
  name: z.string(),
  symbol: z.string(),
  decimals: z.number().int().min(0).max(255),
});

export const NftMetadataSchema = z.object({
  name: z.string().optional(),
  description: z.string().optional(),
  image: z.string().optional(),
  external_url: z.string().url().optional(),
  attributes: z.array(z.record(z.any())).optional(),
});

export function ipfsToHttp(uri: string, gateway = "https://ipfs.io/ipfs/"): string {
  if (uri.startsWith("ipfs://")) return `${gateway}${uri.replace("ipfs://", "")}`;
  return uri;
}

export interface NftItem {
  chainId: string;
  contract: `0x${string}`;
  tokenId: string;
  owner?: `0x${string}`;
  tokenUri?: string;
  metadata?: z.infer<typeof NftMetadataSchema>;
}

export async function fetchNftMetadata(tokenUri: string, gateway?: string): Promise<z.infer<typeof NftMetadataSchema>> {
  const url = ipfsToHttp(tokenUri, gateway);
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Failed to fetch metadata: ${res.status}`);
  const json = await res.json();
  return NftMetadataSchema.parse(json);
}

export interface TokenPortfolioEntry {
  chainId: string;
  address: `0x${string}`;
  symbol: string;
  decimals: number;
  balance: string;
  fiatValue?: string;
}
