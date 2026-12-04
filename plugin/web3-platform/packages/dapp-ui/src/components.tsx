import type { ReactNode } from "react";

export function Panel({ title, children }: { title: string; children: ReactNode }) {
  return <section style={{ border: "1px solid #333", borderRadius: 12, padding: 16, marginBottom: 16 }}><h3>{title}</h3>{children}</section>;
}

export function WalletConnectButton(props: { status: string; address?: string; onConnect: () => void; onDisconnect: () => void }) {
  return (
    <Panel title="Wallet">
      <p>Status: {props.status}</p>
      <p>Address: {props.address ?? "Not connected"}</p>
      <button onClick={props.onConnect}>Connect Wallet</button>{" "}
      <button onClick={props.onDisconnect} disabled={props.status !== "connected"}>Disconnect</button>
    </Panel>
  );
}

export function NetworkSelector(props: { chains: Array<{ id: string; name: string; chainId?: number; testnet: boolean }>; onSelect: (chainId: number) => void }) {
  return (
    <Panel title="Network">
      <div style={{ display: "grid", gap: 8, gridTemplateColumns: "repeat(auto-fit,minmax(180px,1fr))" }}>
        {props.chains.map((c) => (
          <button key={c.id} disabled={!c.chainId} onClick={() => c.chainId && props.onSelect(c.chainId)}>
            {c.name}<br /><small>{c.chainId} {c.testnet ? "testnet" : "mainnet"}</small>
          </button>
        ))}
      </div>
    </Panel>
  );
}

export function AccountProfile(props: { address?: string; chainId?: number; balance?: string }) {
  return <Panel title="Account"><p>Address: {props.address ?? "-"}</p><p>Chain: {props.chainId ?? "-"}</p><p>Balance: {props.balance ?? "-"}</p></Panel>;
}

export function TokenBalance(props: { items: Array<{ symbol: string; balance: string }> }) {
  return <Panel title="Token Balances"><ul>{props.items.length ? props.items.map((i) => <li key={i.symbol}>{i.symbol}: {i.balance}</li>) : <li>No balances loaded.</li>}</ul></Panel>;
}

export function NftGallery(props: { items: Array<{ name: string; image?: string; tokenId: string }> }) {
  return <Panel title="NFT Gallery"><div style={{ display: "grid", gap: 8, gridTemplateColumns: "repeat(auto-fit,minmax(160px,1fr))" }}>{props.items.length ? props.items.map((n) => <div key={n.tokenId} style={{ border: "1px solid #333", padding: 8, borderRadius: 8 }}>{n.image ? <img src={n.image} alt={n.name} style={{ width: "100%", borderRadius: 6 }} /> : null}<div>{n.name}</div><small>#{n.tokenId}</small></div>) : <div>No NFTs loaded.</div>}</div></Panel>;
}

export function TransactionHistory(props: { items: Array<{ hash: string; status: string; chainId: string }> }) {
  return <Panel title="Transaction History"><ul>{props.items.length ? props.items.map((t) => <li key={t.hash}><code>{t.hash.slice(0, 10)}...</code> — {t.status} ({t.chainId})</li>) : <li>No transactions.</li>}</ul></Panel>;
}

export function TokenTransfer(props: { onSubmit: (data: { to: string; amount: string }) => void }) {
  return (
    <Panel title="Token Transfer">
      <form onSubmit={(e) => { e.preventDefault(); const fd = new FormData(e.currentTarget); props.onSubmit({ to: String(fd.get("to") ?? ""), amount: String(fd.get("amount") ?? "") }); }}>
        <input name="to" placeholder="Recipient 0x..." required />{" "}
        <input name="amount" placeholder="Amount" required />{" "}
        <button type="submit">Preview Transfer</button>
      </form>
      <small>Always confirm recipient, amount, allowance, and network before signing.</small>
    </Panel>
  );
}

export function ContractInteractionPanel(props: { onRead: () => void; onWrite: () => void }) {
  return <Panel title="Smart Contract"><button onClick={props.onRead}>Read Contract</button>{" "}<button onClick={props.onWrite}>Prepare Write Tx</button><p><small>Writes require explicit wallet confirmation; no auto-sign.</small></p></Panel>;
}

export function TxNotifications(props: { items: Array<{ message: string; level?: "info" | "warn" | "error" }> }) {
  return <Panel title="Notifications"><ul>{props.items.length ? props.items.map((n, i) => <li key={i}>[{n.level ?? "info"}] {n.message}</li>) : <li>No notifications.</li>}</ul></Panel>;
}

export function BlockchainDashboard(props: { chainName?: string; blockNumber?: string; gasPrice?: string }) {
  return <Panel title="Blockchain Dashboard"><p>Chain: {props.chainName ?? "-"}</p><p>Block: {props.blockNumber ?? "-"}</p><p>Gas: {props.gasPrice ?? "-"}</p></Panel>;
}

export interface CatalogProduct {
  id: string;
  name: string;
  description?: string | null;
  price: string;
  currency: string;
  stock: number;
  seller_address: string;
  chain_id: string;
  image_url?: string | null;
}

export function StorefrontCatalog(props: { products: CatalogProduct[]; onBuy: (productId: string, quantity: number) => void }) {
  return (
    <Panel title="Storefront Catalog">
      <div style={{ display: "grid", gap: 12, gridTemplateColumns: "repeat(auto-fit,minmax(220px,1fr))" }}>
        {props.products.length ? props.products.map((p) => (
          <article key={p.id} style={{ border: "1px solid #333", borderRadius: 10, padding: 12 }}>
            {p.image_url ? <img src={p.image_url} alt={p.name} style={{ width: "100%", borderRadius: 8, marginBottom: 8 }} /> : null}
            <strong>{p.name}</strong>
            <div><small>{p.description ?? "No description"}</small></div>
            <div>Price: {p.price} {p.currency}</div>
            <div>Stock: {p.stock}</div>
            <div><small>Seller: {p.seller_address.slice(0, 6)}...{p.seller_address.slice(-4)}</small></div>
            <form onSubmit={(e) => { e.preventDefault(); const fd = new FormData(e.currentTarget); props.onBuy(p.id, Math.max(1, Number(fd.get("qty") ?? 1))); }}>
              <input name="qty" type="number" min={1} max={Math.max(1, p.stock)} defaultValue={1} style={{ width: 72 }} />{" "}
              <button type="submit" disabled={p.stock < 1}>Buy</button>
            </form>
          </article>
        )) : <div>No products listed.</div>}
      </div>
    </Panel>
  );
}

export function ListingForm(props: { onCreate: (data: { name: string; description: string; price: string; currency: string; stock: number; metadataUri: string; imageUrl: string }) => void }) {
  return (
    <Panel title="Create Listing">
      <form onSubmit={(e) => {
        e.preventDefault();
        const fd = new FormData(e.currentTarget);
        props.onCreate({
          name: String(fd.get("name") ?? ""),
          description: String(fd.get("description") ?? ""),
          price: String(fd.get("price") ?? "0"),
          currency: String(fd.get("currency") ?? "ETH"),
          stock: Number(fd.get("stock") ?? 0),
          metadataUri: String(fd.get("metadataUri") ?? ""),
          imageUrl: String(fd.get("imageUrl") ?? ""),
        });
        e.currentTarget.reset();
      }} style={{ display: "grid", gap: 8 }}>
        <input name="name" placeholder="Product name" required />
        <input name="description" placeholder="Description" />
        <input name="price" placeholder="Price in smallest unit (wei)" required />
        <input name="currency" placeholder="ETH / USDC" defaultValue="ETH" required />
        <input name="stock" type="number" min={0} defaultValue={1} required />
        <input name="metadataUri" placeholder="ipfs://... or https://..." required />
        <input name="imageUrl" placeholder="Optional image URL" />
        <button type="submit">Create Listing</button>
      </form>
      <small>Listings are signed-in API records; on-chain purchase settlement should be verified before fulfillment.</small>
    </Panel>
  );
}