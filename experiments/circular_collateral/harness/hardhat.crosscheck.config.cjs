const path = require("path");
const runnerRoot = process.env.CROSSCHECK_NODE_ROOT || path.resolve(__dirname, "../../../.codex-hardhat");
require(path.join(runnerRoot, "node_modules", "@nomicfoundation", "hardhat-ethers"));

module.exports = {
  solidity: {
    version: "0.8.20",
    settings: { optimizer: { enabled: true, runs: 1 }, viaIR: true },
  },
  networks: { hardhat: { allowUnlimitedContractSize: true } },
};
