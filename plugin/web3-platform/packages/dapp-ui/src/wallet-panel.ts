export interface WalletPanelProps {
  address?: string;
  chainId?: number;
  status: string;
  onConnect: () => void;
  onDisconnect: () => void;
}

export function WalletPanel(props: WalletPanelProps): string {
  const addr = props.address ? `${props.address.slice(0, 6)}...${props.address.slice(-4)}` : "Not connected";
  return `
    <section class="web3-wallet-panel">
      <h3>Wallet</h3>
      <p>Status: ${props.status}</p>
      <p>Address: ${addr}</p>
      <p>Chain ID: ${props.chainId ?? "-"}</p>
      <button data-action="connect">Connect</button>
      <button data-action="disconnect">Disconnect</button>
    </section>
  `;
}
