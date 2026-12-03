const fs = require("fs");
const path = require("path");
const runnerRoot = process.env.CROSSCHECK_NODE_ROOT || path.resolve(__dirname, "../../../.codex-hardhat");
const solcRoot = process.env.CROSSCHECK_SOLC_ROOT || path.resolve(__dirname, "../../../.codex-solc");
const solc = require(path.join(solcRoot, "node_modules", "solc"));

const ROOT = path.resolve(__dirname, "../../..");
const CONTRACTS = path.join(ROOT, "blockchain-dental", "contracts");
const OZ = path.join(__dirname, "node_modules");
const OUT = path.join(__dirname, "..", "results", "mc", "crosscheck30_hardhat.json");
const DEC = 1_000_000n;
const RESERVE = 50_000n * DEC;
const PREMIUM = 100n * DEC;
const LIMIT = 250_000n * DEC;
const runs = [
  [0, 1], [0, 2], [0, 3], [0, 4], [1, 334], [1, 335], [1, 336],
  [2, 667], [2, 668], [2, 669], [3, 1000], [3, 1001], [3, 1002],
  [4, 1333], [4, 1334], [4, 1335], [4, 1336], [5, 1666], [5, 1667],
  [5, 1668], [6, 1999], [6, 2000], [6, 2001], [7, 2332], [7, 2333],
  [7, 2334], [8, 2665], [8, 2666], [8, 2667], [8, 2668],
];

function findImport(importPath) {
  const candidates = [
    path.join(CONTRACTS, importPath),
    path.join(OZ, importPath),
    path.join(CONTRACTS, importPath.replace(/^dental\//, "")),
  ];
  for (const candidate of candidates) if (fs.existsSync(candidate)) return { contents: fs.readFileSync(candidate, "utf8") };
  return { error: `missing import ${importPath}` };
}

function compile() {
  const sources = {};
  for (const name of ["DentalInsurance.sol", "MockUSDC.sol"]) {
    const file = path.join(CONTRACTS, name);
    sources[`dental/${name}`] = { content: fs.readFileSync(file, "utf8") };
  }
  const input = {
    language: "Solidity", sources, settings: {
      optimizer: { enabled: true, runs: 1 }, viaIR: true,
      outputSelection: { "*": { "*": ["abi", "evm.bytecode.object"] } },
    },
  };
  const output = JSON.parse(solc.compile(JSON.stringify(input), { import: findImport }));
  if (output.errors) {
    const errors = output.errors.filter((e) => e.severity === "error");
    if (errors.length) throw new Error(errors.map((e) => e.formattedMessage).join("\n"));
  }
  return {
    insurance: output.contracts["dental/DentalInsurance.sol"].DentalInsurance,
    token: output.contracts["dental/MockUSDC.sol"].MockUSDC,
  };
}

async function setTime(provider, timestamp) {
  await provider.send("evm_setNextBlockTimestamp", [Number(timestamp)]);
  await provider.send("evm_mine");
}

async function main() {
  const hre = require(path.join(runnerRoot, "node_modules", "hardhat"));
  const { ethers } = hre;
  const compiled = compile();
  const [owner, patient] = await ethers.getSigners();
  const Token = new ethers.ContractFactory(compiled.token.abi, compiled.token.evm.bytecode.object, owner);
  const Insurance = new ethers.ContractFactory(compiled.insurance.abi, compiled.insurance.evm.bytecode.object, owner);
  const rows = [];
  for (const [cell, runId] of runs) {
    const token = await Token.deploy();
    await token.waitForDeployment();
    const insurance = await Insurance.deploy(await token.getAddress());
    await insurance.waitForDeployment();
    await (await token.mint(owner.address, 1_000_000_000n * DEC)).wait();
    await (await token.mint(patient.address, 1_000_000_000n * DEC)).wait();
    await (await token.approve(await insurance.getAddress(), ethers.MaxUint256)).wait();
    await (await token.connect(patient).approve(await insurance.getAddress(), ethers.MaxUint256)).wait();
    await (await insurance.depositFunds(RESERVE)).wait();
    const latest = await ethers.provider.getBlock("latest");
    const pid = await insurance.createPolicy.staticCall(patient.address, "P", PREMIUM, LIMIT, BigInt(latest.timestamp) + 365n * 86400n, 70, true);
    await (await insurance.createPolicy(patient.address, "P", PREMIUM, LIMIT, BigInt(latest.timestamp) + 365n * 86400n, 70, true)).wait();
    const start = BigInt((await ethers.provider.getBlock("latest")).timestamp);
    const key = BigInt(cell + runId);

    await setTime(ethers.provider, start + 30n * 86400n); await (await insurance.connect(patient).payPremium(pid)).wait();
    await setTime(ethers.provider, start + 60n * 86400n); await (await insurance.connect(patient).payPremium(pid)).wait();
    await setTime(ethers.provider, start + 90n * 86400n);
    if (key % 2n === 0n) await (await insurance.autoCoverArrearsWithLoan(pid)).wait();
    else await (await insurance.connect(patient).payPremium(pid)).wait();
    await setTime(ethers.provider, start + 120n * 86400n);
    if ((await insurance.policyLoans(pid)).active) await (await insurance.connect(patient).repayPolicyLoan(pid)).wait();
    await setTime(ethers.provider, start + 150n * 86400n);
    if (key % 3n === 0n) await (await insurance.connect(patient).requestPolicyLoan(pid, await insurance.getMaxLoanAmount(pid))).wait();
    await setTime(ethers.provider, start + 180n * 86400n);
    if ((await insurance.policyLoans(pid)).active) await (await insurance.connect(patient).repayPolicyLoan(pid)).wait();
    await setTime(ethers.provider, start + 210n * 86400n);
    await (await insurance.connect(patient).submitClaim(pid, BigInt(cell + 1) * DEC, "D", "")).wait();

    const policy = await insurance.policies(pid);
    const loan = await insurance.policyLoans(pid);
    rows.push({
      cell_id: cell, run_id: runId,
      balance: Number(await insurance.getContractBalance()),
      premiums: Number(await insurance.totalPremiumsCollected()),
      claims: Number(await insurance.totalClaimsPaid()),
      total_paid: Number(policy.totalPaid), total_claimed: Number(policy.totalClaimed),
      policy_active: policy.active,
      loan_active: loan.active, loan_amount: Number(loan.loanAmount),
    });
  }
  fs.writeFileSync(OUT, JSON.stringify({ engine: "hardhat-evm (solc 0.8.20)", tolerance: 0, runs: rows }, null, 2));
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
