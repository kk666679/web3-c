import { createPublicClient, createWalletClient, custom, http, type PublicClient, type WalletClient } from "viem";
import { mainnet, sepolia, polygon, polygonAmoy, bsc, bscTestnet, arbitrum, arbitrumSepolia, optimism, optimismSepolia, base, baseSepolia, avalanche, avalancheFuji } from "viem/chains";
import { createAppKit } from "@reown/appkit/react";
import { WagmiAdapter } from "@reown/appkit-adapter-wagmi";
import type { ChainConfig } from "@web3coders/core";

const EVM_CHAINS = [mainnet, sepolia, polygon, polygonAmoy, bsc, bscTestnet, arbitrum, arbitrumSepolia, optimism, optimismSepolia, base, baseSepolia, avalanche, avalancheFuji] as const;

export interface Web3WalletConfig {
  projectId: string;
  appName: string;
  appDescription?: string;
  appUrl: string;
  appIcon?: string;
  chains?: ChainConfig[];
  enableSolana?: boolean;
}

export interface WalletState {
  status: "disconnected" | "connecting" | "connected" | "reconnecting" | "error";
  address?: string;
  chainId?: number | string;
  chainType?: "evm" | "solana";
  connectorId?: string;
  error?: string;
  txStatus?: "idle" | "pending" | "confirmed" | "failed";
  lastTxHash?: string;
}

export type WalletListener = (state: WalletState) => void;

export class WalletManager {
  private state: WalletState = { status: "disconnected", txStatus: "idle" };
  private readonly listeners = new Set<WalletListener>();
  private appKit: ReturnType<typeof createAppKit> | null = null;
  private wagmiAdapter: WagmiAdapter | null = null;

  constructor(private readonly config: Web3WalletConfig) {}

  getState(): WalletState { return this.state; }

  subscribe(listener: WalletListener): () => void {
    this.listeners.add(listener);
    listener(this.state);
    return () => this.listeners.delete(listener);
  }

  private setState(next: Partial<WalletState>) {
    this.state = { ...this.state, ...next };
    for (const l of this.listeners) l(this.state);
  }

  async init(): Promise<void> {
    if (this.appKit) return;
    if (!this.config.projectId) {
      this.setState({ status: "error", error: "Missing Reown project ID (VITE_REOWN_PROJECT_ID / REOWN_PROJECT_ID)." });
      return;
    }

    this.wagmiAdapter = new WagmiAdapter({ networks: EVM_CHAINS as any, projectId: this.config.projectId, ssr: false });
    const adapters: any[] = [this.wagmiAdapter];
    const networks: [any, ...any[]] = [EVM_CHAINS[0], ...EVM_CHAINS.slice(1)];

    if (this.config.enableSolana !== false) {
      try {
        const sol = await import("@reown/appkit-adapter-solana");
        const nets = await import("@reown/appkit/networks");
        const SolanaAdapter = (sol as any).SolanaAdapter;
        if (SolanaAdapter) {
          adapters.push(new SolanaAdapter());
          if ((nets as any).solana) networks.push((nets as any).solana);
          if ((nets as any).solanaDevnet) networks.push((nets as any).solanaDevnet);
        }
      } catch {
        // Solana adapter optional; EVM remains functional.
      }
    }

    this.appKit = createAppKit({
      adapters,
      networks,
      projectId: this.config.projectId,
      metadata: {
        name: this.config.appName,
        description: this.config.appDescription ?? "Web3Coders dApp",
        url: this.config.appUrl,
        icons: this.config.appIcon ? [this.config.appIcon] : [],
      },
      features: { analytics: false, email: false, socials: false },
      enableWalletConnect: true,
      enableInjected: true,
      enableCoinbase: true,
    });

    this.appKit.subscribeAccount((account: any) => {
      if (account?.isConnected && account.address) {
        const address = String(account.address);
        const chainType = address.startsWith("0x") ? "evm" : "solana";
        this.setState({ status: "connected", address, chainType, error: undefined });
      } else {
        this.setState({ status: "disconnected", address: undefined, chainId: undefined, chainType: undefined, connectorId: undefined });
      }
    });
    this.appKit.subscribeNetwork((network: any) => {
      const chainId = network?.chainId;
      if (chainId !== undefined) this.setState({ chainId: chainId as any });
    });
  }

  async connect(): Promise<void> {
    await this.init();
    if (!this.appKit) return;
    this.setState({ status: "connecting", error: undefined });
    await this.appKit.open();
  }

  async disconnect(): Promise<void> {
    if (!this.appKit) return;
    await this.appKit.disconnect();
    this.setState({ status: "disconnected", address: undefined, chainId: undefined, chainType: undefined, connectorId: undefined, txStatus: "idle" });
  }

  async switchNetwork(chainId: number | string): Promise<void> {
    if (!this.appKit) throw new Error("Wallet not initialized");
    await this.appKit.switchNetwork({ id: chainId } as any);
  }

  async signMessage(message: string): Promise<string> {
    const { address, chainType } = this.state;
    if (!address) throw new Error("Wallet not connected");
    if (chainType === "solana") {
      const provider = (globalThis as any).solana;
      if (!provider?.signMessage) throw new Error("Solana wallet provider does not support signMessage");
      const encoded = new TextEncoder().encode(message);
      const signed = await provider.signMessage(encoded, "utf8");
      return typeof signed?.signature === "string" ? signed.signature : Buffer.from(signed?.signature ?? signed).toString("base64");
    }
    const wc = this.getWalletClient();
    if (!wc) throw new Error("EVM wallet not available");
    return wc.signMessage({ account: address as `0x${string}`, message });
  }

  async sendTransaction(tx: { to: `0x${string}`; value?: bigint; data?: `0x${string}` }): Promise<string> {
    const { address, chainType } = this.state;
    if (!address) throw new Error("Wallet not connected");
    if (chainType === "solana") throw new Error("Use Solana-specific transaction flow for Solana chains");
    const wc = this.getWalletClient();
    if (!wc) throw new Error("Wallet not connected");
    this.setState({ txStatus: "pending" });
    try {
      const hash = await wc.sendTransaction({ account: address as `0x${string}`, chain: EVM_CHAINS.find(c => c.id === this.state.chainId) ?? mainnet, ...tx });
      this.setState({ txStatus: "pending", lastTxHash: hash });
      return hash;
    } catch (err) {
      this.setState({ txStatus: "failed", error: String(err) });
      throw err;
    }
  }

  markTxConfirmed(hash: string) { this.setState({ txStatus: "confirmed", lastTxHash: hash }); }

  getPublicClient(): PublicClient {
    return createPublicClient({ chain: mainnet, transport: http() });
  }

  getWalletClient(): WalletClient | null {
    const eth = (globalThis as any).ethereum;
    if (!eth) return null;
    return createWalletClient({ chain: EVM_CHAINS.find(c => c.id === this.state.chainId) ?? mainnet, transport: custom(eth) });
  }
}

