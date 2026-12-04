import { useEffect, useMemo, useState } from "react";
import { DEFAULT_CHAINS } from "@web3coders/core";
import { WalletManager, type WalletState } from "@web3coders/wallet";
import { Web3ApiClient, type StorefrontProduct } from "@web3coders/api-client";
import {
  AccountProfile, BlockchainDashboard, ContractInteractionPanel, ListingForm, NetworkSelector,
  NftGallery, StorefrontCatalog, TokenBalance, TokenTransfer, TransactionHistory, TxNotifications, WalletConnectButton
} from "@web3coders/dapp-ui";

const manager = new WalletManager({
  projectId: import.meta.env.VITE_REOWN_PROJECT_ID ?? "",
  appName: "Web3Coders Demo dApp",
  appDescription: "Reown AppKit + multi-chain demo",
  appUrl: window.location.origin,
});

const apiBase = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8787";

type NoticeLevel = "info" | "warn" | "error";
type Notice = { message: string; level?: NoticeLevel };

export function App() {
  const [wallet, setWallet] = useState<WalletState>({ status: "disconnected" });
  const [authToken, setAuthToken] = useState<string>();
  const [catalog, setCatalog] = useState<StorefrontProduct[]>([]);
  const [notifications, setNotifications] = useState<Notice[]>([]);
  const [txHistory, setTxHistory] = useState<Array<{ hash: string; status: string; chainId: string }>>([]);
  const chains = useMemo(() => DEFAULT_CHAINS.filter((c) => c.type === "evm"), []);
  const client = useMemo(() => new Web3ApiClient({ baseUrl: apiBase, getAuthToken: () => authToken }), [authToken]);
  const pushNotice = (message: string, level: NoticeLevel = "info") =>
    setNotifications((n) => [{ message, level }, ...n].slice(0, 8));

  useEffect(() => manager.subscribe(setWallet), []);
  useEffect(() => { void refreshCatalog(); }, []);

  async function refreshCatalog() {
    try {
      const res = await client.getCatalog();
      setCatalog(res.items);
    } catch (err) {
      pushNotice(`Catalog load failed: ${String(err)}`, "warn");
    }
  }

  async function signIn() {
    if (!wallet.address) return pushNotice("Connect wallet before signing in.", "warn");
    try {
      const nonce = await client.getNonce(wallet.address);
      const signature = await manager.signMessage(nonce.message);
      const verified = await client.verifySignature({ address: wallet.address, message: nonce.message, signature });
      setAuthToken(verified.token);
      pushNotice("Signed in for storefront actions.", "info");
    } catch (err) {
      pushNotice(`Sign-in failed: ${String(err)}`, "error");
    }
  }

  async function createListing(data: { name: string; description: string; price: string; currency: string; stock: number; metadataUri: string; imageUrl: string }) {
    if (!authToken) return pushNotice("Sign in before creating listings.", "warn");
    try {
      await client.createProduct({
        chainId: String(wallet.chainId ?? 1),
        name: data.name,
        description: data.description || undefined,
        price: data.price,
        currency: data.currency,
        stock: data.stock,
        metadataUri: data.metadataUri,
        imageUrl: data.imageUrl || undefined,
      });
      pushNotice(`Listing created: ${data.name}`, "info");
      await refreshCatalog();
    } catch (err) {
      pushNotice(`Create listing failed: ${String(err)}`, "error");
    }
  }

  async function buy(productId: string, quantity: number) {
    if (!authToken) return pushNotice("Sign in before ordering.", "warn");
    try {
      const order = await client.createOrder({ productId, quantity });
      pushNotice(`Order ${order.id.slice(0, 8)} created (${order.status}). Total ${order.totalPaid}.`, "info");
      await refreshCatalog();
    } catch (err) {
      pushNotice(`Order failed: ${String(err)}`, "error");
    }
  }

  return (
    <main className="app">
      <header>
        <h1>Web3Coders Web3 Platform</h1>
        <p>Wallet, storefront catalog, listings, and tx-safe dApp components.</p>
      </header>

      <WalletConnectButton status={wallet.status} address={wallet.address} onConnect={() => void manager.connect()} onDisconnect={() => void manager.disconnect()} />
      <section className="card"><h3>Storefront Auth</h3><p>API: {apiBase}</p><p>Session: {authToken ? "signed in" : "not signed in"}</p><button onClick={() => void signIn()} disabled={!wallet.address}>Sign-In with Wallet</button></section>
      <NetworkSelector chains={chains} onSelect={(chainId) => void manager.switchNetwork(chainId).catch((e) => pushNotice(String(e), "error"))} />
      <AccountProfile address={wallet.address} chainId={typeof wallet.chainId === "number" ? wallet.chainId : undefined} />
      <BlockchainDashboard chainName={chains.find((c) => c.chainId === wallet.chainId)?.name} />
      <StorefrontCatalog products={catalog as any} onBuy={(id, qty) => void buy(id, qty)} />
      <ListingForm onCreate={(d) => void createListing(d)} />
      <TokenBalance items={[]} />
      <NftGallery items={[]} />
      <TokenTransfer onSubmit={(d) => pushNotice(`Transfer preview: ${d.amount} to ${d.to}. Confirm in wallet before send.`, "warn")} />
      <ContractInteractionPanel onRead={() => pushNotice("Read action: wire contract service for selected chain.", "info")} onWrite={() => pushNotice("Write action requires explicit wallet confirmation and tx preview.", "warn")} />
      <TransactionHistory items={txHistory} />
      <TxNotifications items={notifications} />
    </main>
  );
}