export interface ChainCapabilityMatrixRow {
  id: string;
  type: "evm" | "solana";
  walletConnect: boolean;
  appKit: boolean;
  smartContracts: boolean;
  nft: boolean;
  defi: boolean;
  signTypedData: boolean;
  notes: string;
}

export const CHAIN_CAPABILITY_MATRIX: ChainCapabilityMatrixRow[] = [
  { id: "ethereum-mainnet", type: "evm", walletConnect: true, appKit: true, smartContracts: true, nft: true, defi: true, signTypedData: true, notes: "Full EVM support via viem/wagmi/AppKit." },
  { id: "polygon-mainnet", type: "evm", walletConnect: true, appKit: true, smartContracts: true, nft: true, defi: true, signTypedData: true, notes: "Full EVM support." },
  { id: "bsc-mainnet", type: "evm", walletConnect: true, appKit: true, smartContracts: true, nft: true, defi: true, signTypedData: true, notes: "Full EVM support." },
  { id: "arbitrum-one", type: "evm", walletConnect: true, appKit: true, smartContracts: true, nft: true, defi: true, signTypedData: true, notes: "Full EVM support." },
  { id: "optimism-mainnet", type: "evm", walletConnect: true, appKit: true, smartContracts: true, nft: true, defi: true, signTypedData: true, notes: "Full EVM support." },
  { id: "base-mainnet", type: "evm", walletConnect: true, appKit: true, smartContracts: true, nft: true, defi: true, signTypedData: true, notes: "Full EVM support." },
  { id: "avalanche-c", type: "evm", walletConnect: true, appKit: true, smartContracts: true, nft: true, defi: true, signTypedData: true, notes: "Full EVM support." },
  { id: "solana-mainnet", type: "solana", walletConnect: true, appKit: false, smartContracts: true, nft: true, defi: true, signTypedData: false, notes: "Registry/RPC adapter present; AppKit Solana adapter and SIWS auth require separate integration." },
];
