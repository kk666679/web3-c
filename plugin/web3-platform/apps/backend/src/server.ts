import "dotenv/config";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import express, { type Express, type NextFunction, type Request, type Response } from "express";
import cors from "cors";
import helmet from "helmet";
import rateLimit from "express-rate-limit";
import { WebSocketServer } from "ws";
import { z } from "zod";
import { NonceStore, isEvmAddress } from "@web3coders/security";
import { createPublicClient, http, verifyMessage } from "viem";
import { mainnet } from "viem/chains";
import { SignJWT, jwtVerify } from "jose";
import pino from "pino";
import pinoHttp from "pino-http";

const nodeEnv = process.env.NODE_ENV ?? "development";
const isProd = nodeEnv === "production";
const logger = pino({ level: process.env.LOG_LEVEL ?? (isProd ? "info" : "debug") });
const app: Express = express();
const port = Number(process.env.PORT ?? 8787);
const corsOrigin = (process.env.CORS_ORIGIN ?? "http://localhost:5173")
  .split(",")
  .map((s) => s.trim())
  .filter(Boolean);
const sessionSecretRaw = (process.env.SESSION_SECRET ?? "").trim();
let sessionSecret = sessionSecretRaw;
if (isProd) {
  if (sessionSecret.length < 32) throw new Error("SESSION_SECRET must be set to a strong secret (>=32 chars) in production");
} else {
  if (!sessionSecret) {
    // Dev/test only: ephemeral secret avoids hardcoded credentials while keeping local DX.
    sessionSecret = crypto.randomBytes(48).toString("hex");
    if (nodeEnv !== "test") logger.warn("SESSION_SECRET not set; generated ephemeral development secret (sessions reset on restart)");
  } else if (sessionSecret.length < 32) {
    throw new Error("SESSION_SECRET must be at least 32 characters");
  }
}
const jwtIssuer = process.env.JWT_ISSUER ?? "web3coders-platform";
const jwtAudience = process.env.JWT_AUDIENCE ?? "web3coders-dapp";
const jwtTtlSeconds = Math.max(60, Number(process.env.JWT_TTL_SECONDS ?? 86_400));
const authDomain = process.env.AUTH_DOMAIN ?? "localhost";
const authUri = process.env.AUTH_URI ?? "http://localhost:5173";
const auditLogPath = process.env.AUDIT_LOG_PATH ?? "./data/audit.log";
const dbPath = process.env.DATABASE_URL?.startsWith("file:")
  ? process.env.DATABASE_URL.slice(5)
  : (process.env.DATABASE_URL ?? "./data/web3-platform.db");

fs.mkdirSync(path.dirname(dbPath), { recursive: true });
fs.mkdirSync(path.dirname(auditLogPath), { recursive: true });

type SqliteStmt = { run(...args: unknown[]): unknown; get(...args: unknown[]): any; all?(...args: unknown[]): any[] };
type SqliteDb = { exec(sql: string): void; prepare(sql: string): SqliteStmt };
let db: SqliteDb;
try {
  // Node 22+ built-in SQLite. Keeps deps minimal in this environment.
  const mod = await import("node:sqlite" as any);
  db = new mod.DatabaseSync(dbPath) as SqliteDb;
} catch {
  // Fallback: in-memory map-backed shim (non-persistent) when node:sqlite unavailable.
  logger.warn("node:sqlite unavailable; using in-memory auth store. Set Node 22+ for persistent DB.");
  const mem = { nonces: new Map<string, any>(), audit: [] as any[], products: new Map<string, any>(), orders: new Map<string, any>() };
  db = {
    exec() {},
    prepare(sql: string) {
      return {
        run(...args: unknown[]) {
          if (sql.includes("INSERT INTO nonces")) mem.nonces.set(String(args[0]), { nonce: args[0], address: args[1], issued_at: args[2], expires_at: args[3], used: args[4] });
          if (sql.includes("UPDATE nonces SET used=1")) { const n = mem.nonces.get(String(args[0])); if (n) n.used = 1; }
          if (sql.includes("INSERT INTO audit_log")) mem.audit.push({ ts: args[0], event: args[1], address: args[2], ip: args[3], detail: args[4] });
          if (sql.includes("INSERT INTO products")) mem.products.set(String(args[0]), { id: args[0], seller_address: args[1], chain_id: args[2], contract_address: args[3], token_address: args[4], price: args[5], currency: args[6], stock: args[7], metadata_uri: args[8], name: args[9], description: args[10], image_url: args[11], active: args[12], created_at: args[13], updated_at: args[14] });
          if (sql.includes("UPDATE products SET stock=?, updated_at=? WHERE id=?")) { const p = mem.products.get(String(args[2])); if (p) { p.stock = args[0]; p.updated_at = args[1]; } }
          if (sql.includes("INSERT INTO orders")) mem.orders.set(String(args[0]), { id: args[0], product_id: args[1], buyer_address: args[2], seller_address: args[3], chain_id: args[4], tx_hash: args[5], quantity: args[6], unit_price: args[7], total_paid: args[8], payment_token: args[9], status: args[10], created_at: args[11] });
          return {};
        },
        get(...args: unknown[]) {
          if (sql.includes("FROM nonces")) return mem.nonces.get(String(args[0]));
          if (sql.includes("FROM products WHERE id=?")) return mem.products.get(String(args[0]));
          return undefined;
        },
        all(...args: unknown[]) {
          if (sql.includes("FROM products WHERE")) {
            let items = Array.from(mem.products.values());
            if (sql.includes("chain_id=?")) items = items.filter((p) => p.chain_id === args[0]);
            if (sql.includes("active=1")) items = items.filter((p) => Number(p.active) === 1);
            return items.sort((a, b) => Number(b.created_at) - Number(a.created_at)).slice(0, 200);
          }
          if (sql.includes("FROM orders WHERE buyer_address=? OR seller_address=?")) {
            const addr = String(args[0]).toLowerCase();
            return Array.from(mem.orders.values()).filter((o) => String(o.buyer_address).toLowerCase() === addr || String(o.seller_address).toLowerCase() === addr).sort((a, b) => Number(b.created_at) - Number(a.created_at)).slice(0, 200);
          }
          return [];
        },
      };
    },
  } as SqliteDb;
}

db.exec(`
CREATE TABLE IF NOT EXISTS nonces (
  nonce TEXT PRIMARY KEY,
  address TEXT NOT NULL,
  issued_at INTEGER NOT NULL,
  expires_at INTEGER NOT NULL,
  used INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts INTEGER NOT NULL,
  event TEXT NOT NULL,
  address TEXT,
  ip TEXT,
  detail TEXT
);
`);

const nonceStore = new NonceStore();
function audit(event: string, address: string | undefined, req: Request, detail?: unknown) {
  const entry = { ts: Date.now(), event, address: address?.toLowerCase(), ip: req.ip, detail: detail ? JSON.stringify(detail) : null };
  try { db.prepare("INSERT INTO audit_log (ts,event,address,ip,detail) VALUES (?,?,?,?,?)").run(entry.ts, entry.event, entry.address ?? null, entry.ip ?? null, entry.detail); } catch {}
  try { fs.appendFileSync(auditLogPath, JSON.stringify(entry) + "\n"); } catch {}
  logger.info({ event, address: entry.address, ip: entry.ip }, "audit");
}

app.use(pinoHttp({ logger }));
app.use(helmet());
app.use(cors({
  origin(origin, cb) {
    if (!origin) return cb(null, true); // allow non-browser / same-origin server calls
    if (corsOrigin.includes("*") || corsOrigin.includes(origin)) return cb(null, true);
    return cb(new Error(`CORS origin not allowed: ${origin}`));
  },
  credentials: true,
}));
app.use(express.json({ limit: process.env.JSON_BODY_LIMIT ?? "256kb" }));
app.use(rateLimit({
  windowMs: Math.max(1000, Number(process.env.RATE_LIMIT_WINDOW_MS ?? 60_000)),
  max: Math.max(1, Number(process.env.RATE_LIMIT_MAX ?? 120)),
  standardHeaders: true,
  legacyHeaders: false,
}));

const secretKey = new TextEncoder().encode(sessionSecret);
async function signSession(address: string): Promise<{ token: string; expiresAt: number }> {
  const expiresAt = Date.now() + jwtTtlSeconds * 1000;
  const token = await new SignJWT({ address: address.toLowerCase() })
    .setProtectedHeader({ alg: "HS256" })
    .setIssuer(jwtIssuer)
    .setAudience(jwtAudience)
    .setIssuedAt()
    .setExpirationTime(Math.floor(expiresAt / 1000))
    .sign(secretKey);
  return { token, expiresAt };
}

async function verifySession(token: string): Promise<{ address: string; expiresAt: number } | null> {
  try {
    const { payload } = await jwtVerify(token, secretKey, { issuer: jwtIssuer, audience: jwtAudience });
    return { address: String(payload.address).toLowerCase(), expiresAt: Number(payload.exp) * 1000 };
  } catch {
    return null;
  }
}

async function auth(req: Request, res: Response, next: NextFunction) {
  const header = req.headers.authorization;
  const token = header?.startsWith("Bearer ") ? header.slice(7) : null;
  if (!token) return res.status(401).json({ error: "Missing auth token" });
  const session = await verifySession(token);
  if (!session) return res.status(401).json({ error: "Invalid or expired session" });
  (req as any).session = session;
  next();
}

app.get("/health", (_req, res) => {
  res.json({
    status: "ok",
    service: "web3-platform-backend",
    time: new Date().toISOString(),
  });
});

app.get("/auth/nonce", (req, res) => {
  const address = String(req.query.address ?? "");
  if (!isEvmAddress(address)) return res.status(400).json({ error: "Invalid EVM address" });
  const record = nonceStore.issue(address);
  try { db.prepare("INSERT INTO nonces (nonce,address,issued_at,expires_at,used) VALUES (?,?,?,?,0)").run(record.nonce, record.address, record.issuedAt, record.expiresAt); } catch {}
  const message = [
    `${authDomain} wants you to sign in with your Ethereum account:`,
    address,
    "",
    "Sign in to Web3Coders Web3 Platform.",
    "",
    `URI: ${authUri}`,
    "Version: 1",
    "Chain ID: 1",
    `Nonce: ${record.nonce}`,
    `Issued At: ${new Date(record.issuedAt).toISOString()}`,
    `Expiration Time: ${new Date(record.expiresAt).toISOString()}`,
  ].join("\n");
  audit("auth.nonce_issued", address, req);
  res.json({ nonce: record.nonce, expiresAt: record.expiresAt, message });
});

const verifySchema = z.object({
  address: z.string(),
  message: z.string().min(1),
  signature: z.string().regex(/^0x[a-fA-F0-9]+$/),
});

app.post("/auth/verify", async (req, res) => {
  const parsed = verifySchema.safeParse(req.body);
  if (!parsed.success) return res.status(400).json({ error: "Invalid payload", details: parsed.error.flatten() });
  const { address, message, signature } = parsed.data;
  if (!isEvmAddress(address)) return res.status(400).json({ error: "Invalid EVM address" });

  const nonceMatch = message.match(/Nonce: ([a-f0-9]+)/i);
  const nonce = nonceMatch?.[1];
  if (!nonce) return res.status(401).json({ error: "Missing nonce" });
  const row = db.prepare("SELECT * FROM nonces WHERE nonce=?").get(nonce) as any;
  const nonceOk = row ? (!row.used && row.expires_at > Date.now() && String(row.address).toLowerCase() === address.toLowerCase()) : nonceStore.consume(nonce, address);
  if (!nonceOk) { audit("auth.verify_failed", address, req, { reason: "nonce" }); return res.status(401).json({ error: "Invalid or expired nonce" }); }
  try { db.prepare("UPDATE nonces SET used=1 WHERE nonce=?").run(nonce); } catch {}

  const ok = await verifyMessage({ address: address as `0x${string}`, message, signature: signature as `0x${string}` });
  if (!ok) { audit("auth.verify_failed", address, req, { reason: "signature" }); return res.status(401).json({ error: "Signature verification failed" }); }

  const session = await signSession(address);
  audit("auth.verified", address, req);
  res.json({ token: session.token, address: address.toLowerCase(), expiresAt: session.expiresAt });
});

app.get("/auth/me", auth, (req, res) => {
  res.json({ session: (req as any).session });
});

app.post("/tx/preview", (req, res) => {
  const schema = z.object({
    chainId: z.string(), to: z.string(), from: z.string().optional(),
    value: z.string().optional(), data: z.string().optional(),
  });
  const parsed = schema.safeParse(req.body);
  if (!parsed.success) return res.status(400).json({ error: "Invalid payload" });
  const tx = parsed.data;
  const warnings: string[] = [];
  if (!isEvmAddress(tx.to)) warnings.push("Invalid target address");
  if (tx.data && tx.data !== "0x") warnings.push("Calldata present; verify contract and method before signing.");
  if (tx.value && tx.value !== "0") warnings.push("Native value transfer present.");
  warnings.push("No transaction is signed or broadcast by this server.");
  audit("tx.preview", tx.from, req, { chainId: tx.chainId, to: tx.to });
  res.json({ ...tx, warnings, risk: warnings.length > 2 ? "high" : warnings.length > 1 ? "medium" : "low" });
});

function rpcForChain(chainId: string): string | undefined {
  const id = String(chainId);
  const byId: Record<string, string | undefined> = {
    "1": process.env.RPC_ETHEREUM_MAINNET,
    "11155111": process.env.RPC_ETHEREUM_SEPOLIA,
    "137": process.env.RPC_POLYGON_MAINNET,
    "80002": process.env.RPC_POLYGON_AMOY,
    "56": process.env.RPC_BSC_MAINNET,
    "97": process.env.RPC_BSC_TESTNET,
    "42161": process.env.RPC_ARBITRUM_ONE,
    "421614": process.env.RPC_ARBITRUM_SEPOLIA,
    "10": process.env.RPC_OPTIMISM_MAINNET,
    "11155420": process.env.RPC_OPTIMISM_SEPOLIA,
    "8453": process.env.RPC_BASE_MAINNET,
    "84532": process.env.RPC_BASE_SEPOLIA,
    "43114": process.env.RPC_AVALANCHE_C,
    "43113": process.env.RPC_AVALANCHE_FUJI,
  };
  return byId[id] || process.env[`RPC_CHAIN_${id}`] || process.env.RPC_ETHEREUM_MAINNET;
}

app.get("/chains/:chainId/gas", async (req, res) => {
  try {
    const rpc = rpcForChain(req.params.chainId);
    if (!rpc) return res.status(503).json({ error: "RPC not configured for chain", chainId: req.params.chainId });
    const client = createPublicClient({ chain: mainnet, transport: http(rpc) });
    const [gasPrice, blockNumber] = await Promise.all([client.getGasPrice(), client.getBlockNumber()]);
    res.json({ chainId: req.params.chainId, gasPrice: gasPrice.toString(), blockNumber: blockNumber.toString() });
  } catch (err) {
    logger.warn({ err, chainId: req.params.chainId }, "gas fetch failed");
    res.status(502).json({ error: "Failed to fetch gas" });
  }
});

// --- Storefront / Catalog (off-chain index + metadata; on-chain contract is source of payment truth) ---
db.exec(`
CREATE TABLE IF NOT EXISTS products (
  id TEXT PRIMARY KEY,
  seller_address TEXT NOT NULL,
  chain_id TEXT NOT NULL,
  contract_address TEXT,
  token_address TEXT,
  price TEXT NOT NULL,
  currency TEXT NOT NULL,
  stock INTEGER NOT NULL,
  metadata_uri TEXT NOT NULL,
  name TEXT NOT NULL,
  description TEXT,
  image_url TEXT,
  active INTEGER NOT NULL DEFAULT 1,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
  id TEXT PRIMARY KEY,
  product_id TEXT NOT NULL,
  buyer_address TEXT NOT NULL,
  seller_address TEXT NOT NULL,
  chain_id TEXT NOT NULL,
  tx_hash TEXT,
  quantity INTEGER NOT NULL,
  unit_price TEXT NOT NULL,
  total_paid TEXT NOT NULL,
  payment_token TEXT,
  status TEXT NOT NULL,
  created_at INTEGER NOT NULL,
  FOREIGN KEY(product_id) REFERENCES products(id)
);
`);

const productSchema = z.object({
  chainId: z.string().min(1),
  contractAddress: z.string().regex(/^0x[a-fA-F0-9]{40}$/).optional(),
  tokenAddress: z.string().regex(/^0x[a-fA-F0-9]{40}$/).optional(),
  price: z.string().min(1),
  currency: z.string().min(1).max(16),
  stock: z.number().int().min(0),
  metadataUri: z.string().min(1),
  name: z.string().min(1).max(120),
  description: z.string().max(2000).optional(),
  imageUrl: z.string().url().optional(),
  active: z.boolean().default(true),
});

app.get("/storefront/catalog", (req, res) => {
  const chainId = typeof req.query.chainId === "string" ? req.query.chainId : undefined;
  const activeOnly = req.query.includeInactive !== "true";
  const where = ["1=1"];
  const args: unknown[] = [];
  if (chainId) { where.push("chain_id=?"); args.push(chainId); }
  if (activeOnly) { where.push("active=1"); }
  const stmt = db.prepare(`SELECT * FROM products WHERE ${where.join(" AND ")} ORDER BY created_at DESC LIMIT 200`) as any;
  const rows = typeof stmt.all === "function" ? stmt.all(...args) : [];
  res.json({ items: Array.isArray(rows) ? rows : [] });
});

app.post("/storefront/products", auth, (req, res) => {
  const parsed = productSchema.safeParse(req.body);
  if (!parsed.success) return res.status(400).json({ error: "Invalid payload", details: parsed.error.flatten() });
  const session = (req as any).session as { address: string };
  const p = parsed.data;
  const now = Date.now();
  const id = crypto.randomUUID();
  db.prepare(`INSERT INTO products (id,seller_address,chain_id,contract_address,token_address,price,currency,stock,metadata_uri,name,description,image_url,active,created_at,updated_at)
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`).run(
    id, session.address, p.chainId, p.contractAddress ?? null, p.tokenAddress ?? null, p.price, p.currency, p.stock, p.metadataUri,
    p.name, p.description ?? null, p.imageUrl ?? null, p.active ? 1 : 0, now, now
  );
  audit("storefront.product_created", session.address, req, { id, chainId: p.chainId });
  res.status(201).json({ id });
});

app.get("/storefront/products/:id", (req, res) => {
  const row = db.prepare("SELECT * FROM products WHERE id=?").get(req.params.id) as any;
  if (!row) return res.status(404).json({ error: "Not found" });
  res.json(row);
});

const orderSchema = z.object({
  productId: z.string().min(1),
  quantity: z.number().int().min(1).max(100),
  txHash: z.string().regex(/^0x[a-fA-F0-9]{64}$/).optional(),
  paymentToken: z.string().regex(/^0x[a-fA-F0-9]{40}$/).optional(),
});

app.post("/storefront/orders/:id/verify", auth, async (req, res) => {
  const session = (req as any).session as { address: string };
  const id = req.params.id;
  const order = db.prepare("SELECT * FROM orders WHERE id=?").get(id) as any;
  if (!order) return res.status(404).json({ error: "Order not found" });
  if (String(order.buyer_address).toLowerCase() !== session.address && String(order.seller_address).toLowerCase() !== session.address) {
    return res.status(403).json({ error: "Forbidden" });
  }
  if (!order.tx_hash) return res.status(400).json({ error: "Order has no txHash to verify" });
  const rpc = rpcForChain(String(order.chain_id));
  if (!rpc) return res.status(503).json({ error: "RPC not configured for chain", chainId: order.chain_id, status: order.status });
  try {
    const client = createPublicClient({ chain: mainnet, transport: http(rpc) });
    const receipt = await client.getTransactionReceipt({ hash: order.tx_hash as `0x${string}` });
    const ok = receipt?.status === "success";
    const status = ok ? "verified_onchain" : "tx_failed";
    db.prepare("UPDATE orders SET status=? WHERE id=?").run(status, id);
    audit("storefront.order_verified", session.address, req, { id, txHash: order.tx_hash, status });
    return res.json({ id, status, blockNumber: receipt?.blockNumber?.toString(), txHash: order.tx_hash });
  } catch (err) {
    logger.warn({ err, orderId: id }, "order verification failed");
    return res.status(502).json({ error: "Verification failed", status: order.status });
  }
});

app.post("/storefront/orders", auth, (req, res) => {
  const parsed = orderSchema.safeParse(req.body);
  if (!parsed.success) return res.status(400).json({ error: "Invalid payload", details: parsed.error.flatten() });
  const session = (req as any).session as { address: string };
  const body = parsed.data;
  const product = db.prepare("SELECT * FROM products WHERE id=? AND active=1").get(body.productId) as any;
  if (!product) return res.status(404).json({ error: "Product not found" });
  if (Number(product.stock) < body.quantity) return res.status(400).json({ error: "Insufficient stock" });
  const unit = BigInt(product.price);
  const total = (unit * BigInt(body.quantity)).toString();
  const id = crypto.randomUUID();
  const now = Date.now();
  db.prepare("UPDATE products SET stock=?, updated_at=? WHERE id=?").run(Number(product.stock) - body.quantity, now, body.productId);
  const status = body.txHash ? "pending_verification" : "pending_payment";
  db.prepare(`INSERT INTO orders (id,product_id,buyer_address,seller_address,chain_id,tx_hash,quantity,unit_price,total_paid,payment_token,status,created_at)
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)`).run(
    id, body.productId, session.address, product.seller_address, product.chain_id, body.txHash ?? null,
    body.quantity, product.price, total, body.paymentToken ?? product.token_address ?? null, status, now
  );
  audit("storefront.order_created", session.address, req, { id, productId: body.productId, quantity: body.quantity, txHash: body.txHash, status });
  res.status(201).json({ id, totalPaid: total, status, warning: "Order is off-chain record; verify on-chain tx receipt/indexer before fulfillment." });
});

app.get("/storefront/orders", auth, (req, res) => {
  const session = (req as any).session as { address: string };
  const stmt = db.prepare("SELECT * FROM orders WHERE buyer_address=? OR seller_address=? ORDER BY created_at DESC LIMIT 200") as any;
  const rows = typeof stmt.all === "function" ? stmt.all(session.address, session.address) : [];
  res.json({ items: Array.isArray(rows) ? rows : [] });
});

app.use((err: unknown, _req: Request, res: Response, _next: NextFunction) => {
  const message = err instanceof Error ? err.message : "Internal server error";
  if (message.startsWith("CORS origin not allowed")) {
    return res.status(403).json({ error: message });
  }
  logger.error({ err }, "unhandled request error");
  return res.status(500).json({ error: "Internal server error" });
});

let server: ReturnType<typeof app.listen> | null = null;
let wss: WebSocketServer | null = null;

export function startServer(listenPort = port) {
  if (server) return server;
  server = app.listen(listenPort, () => {
    logger.info({ port: listenPort, env: nodeEnv }, "web3-platform backend listening");
  });
  wss = new WebSocketServer({ server, path: "/ws" });
  wss.on("connection", (socket) => {
    socket.send(JSON.stringify({ type: "connected", time: Date.now() }));
  });
  return server;
}

export async function stopServer() {
  await new Promise<void>((resolve) => wss?.close(() => resolve()));
  await new Promise<void>((resolve) => server?.close(() => resolve()));
  wss = null;
  server = null;
}

if (process.env.NODE_ENV !== "test") {
  startServer();
}

export { app };

