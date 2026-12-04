import { HardhatUserConfig } from "hardhat/config";
import "@nomicfoundation/hardhat-toolbox";
import * as dotenv from "dotenv";
dotenv.config();

const accounts = process.env.DEPLOYER_PRIVATE_KEY ? [process.env.DEPLOYER_PRIVATE_KEY] : [];

const config: HardhatUserConfig = {
  solidity: {
    version: "0.8.24",
    settings: { optimizer: { enabled: true, runs: 200 } },
  },
  networks: {
    hardhat: {},
    sepolia: { url: process.env.RPC_ETHEREUM_SEPOLIA || "", accounts },
    polygonAmoy: { url: process.env.RPC_POLYGON_AMOY || "", accounts },
    bscTestnet: { url: process.env.RPC_BSC_TESTNET || "", accounts },
    arbitrumSepolia: { url: process.env.RPC_ARBITRUM_SEPOLIA || "", accounts },
    optimismSepolia: { url: process.env.RPC_OPTIMISM_SEPOLIA || "", accounts },
    baseSepolia: { url: process.env.RPC_BASE_SEPOLIA || "", accounts },
    avalancheFuji: { url: process.env.RPC_AVALANCHE_FUJI || "", accounts },
  },
  etherscan: {
    apiKey: {
      sepolia: process.env.ETHERSCAN_API_KEY || "",
      polygonAmoy: process.env.POLYGONSCAN_API_KEY || "",
      baseSepolia: process.env.BASESCAN_API_KEY || "",
    },
  },
};

export default config;
