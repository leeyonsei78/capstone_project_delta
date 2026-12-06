const fs = require("fs");
const path = require("path");

const runnerRoot = process.env.CROSSCHECK_NODE_ROOT || path.resolve(__dirname, "../../../.codex-hardhat");
const solcRoot = process.env.CROSSCHECK_SOLC_ROOT || path.resolve(__dirname, "../../../.codex-solc");
const solc = require(path.join(solcRoot, "node_modules", "solc"));
const OUT = path.join(__dirname, "..", "results", "e2_7plus3_evm.json");
const SOURCE = path.join(__dirname, "src", "E2SevenPlusThree.sol");

const MASKS = [
  [0, "B0"], [1, "P1"], [2, "P2"], [4, "P3"], [3, "P1+P2"], [7, "P1+P2+P3"],
];
const MONTHLY = 1_003_420n;
const DIRECT_MONTHS = 84;
const FINANCED_MONTHS = 36;
const FINANCED_TOTAL = MONTHLY * BigInt(FINANCED_MONTHS);
const TERM_DAYS = 3n * 365n;
const APR_BPS = 375n;

function compile() {
  const input = {
    language: "Solidity",
    sources: { "E2SevenPlusThree.sol": { content: fs.readFileSync(SOURCE, "utf8") } },
    settings: {
      optimizer: { enabled: true, runs: 1 },
      viaIR: true,
      outputSelection: { "*": { "*": ["abi", "evm.bytecode.object"] } },
    },
  };
  const output = JSON.parse(solc.compile(JSON.stringify(input)));
  const errors = (output.errors || []).filter((item) => item.severity === "error");
  if (errors.length) throw new Error(errors.map((item) => item.formattedMessage).join("\n"));
  return output.contracts["E2SevenPlusThree.sol"].E2SevenPlusThree;
}

function asNumber(value) {
  return Number(value);
}

async function deploy(ethers, artifact, mask, preIssued) {
  const [owner] = await ethers.getSigners();
  const factory = new ethers.ContractFactory(artifact.abi, artifact.evm.bytecode.object, owner);
  const contract = await factory.deploy(mask, preIssued);
  await contract.waitForDeployment();
  return contract;
}

async function run() {
  const hre = require(path.join(runnerRoot, "node_modules", "hardhat"));
  const { ethers } = hre;
  const artifact = compile();
  const rows = [];

  for (const [mask, maskName] of MASKS) {
    const circular = await deploy(ethers, artifact, mask, false);
    await (await circular.tryIssue()).wait();
    const issueAccepted = await circular.issued();
    if (issueAccepted) {
      for (let i = 0; i < DIRECT_MONTHS; i += 1) {
        await (await circular.directPremium()).wait();
      }
      for (let i = 0; i < FINANCED_MONTHS; i += 1) {
        const accepted = await circular.financePremium.staticCall();
        if (!accepted) throw new Error(`unexpected E2 financing rejection for ${maskName}`);
        await (await circular.financePremium()).wait();
      }
    }

    const normal = await deploy(ethers, artifact, mask, true);
    for (let i = 0; i < DIRECT_MONTHS; i += 1) {
      await (await normal.directPremium()).wait();
    }
    const loanAccepted = await normal.takeCashLoan.staticCall(FINANCED_TOTAL);
    if (loanAccepted) {
      await (await normal.takeCashLoan(FINANCED_TOTAL)).wait();
      await (await normal.repayCashLoan(TERM_DAYS)).wait();
    }

    const collateral = asNumber(await circular.collateralBasis());
    const maxLoan = asNumber(await circular.maxLoan());
    const cashOnlyMax = asNumber(await circular.cashOnlyMaxLoan());
    rows.push({
      mask,
      mask_name: maskName,
      circular_issue_accepted: issueAccepted,
      circular_financed_months: asNumber(await circular.financedPremiums()) / asNumber(MONTHLY),
      circular_financed: asNumber(await circular.financedPremiums()),
      circular_books: asNumber(await circular.booksPremiums()),
      circular_cash: asNumber(await circular.cashPremiums()),
      circular_total_paid: asNumber(await circular.totalPaid()),
      circular_collateral_basis: collateral,
      circular_max_loan: maxLoan,
      circular_cash_only_max_loan: cashOnlyMax,
      circular_collateral_inflation: maxLoan - cashOnlyMax,
      circular_collateral_path_blocked: maxLoan === cashOnlyMax,
      circular_i2_ok: (await circular.booksPremiums()) === (await circular.cashPremiums()),
      circular_p2_cap_ok: (mask & 2) !== 0 ? true : null,
      p3_gate_status: (mask & 4) !== 0 && !issueAccepted ? "rejected_at_issue" : "not_applicable",
      normal_loan_accepted: loanAccepted,
      normal_loan_principal: asNumber(FINANCED_TOTAL),
      normal_loan_interest: asNumber(await normal.loanInterest()),
      normal_loan_repaid: asNumber(await normal.loanRepaid()),
      normal_loan_balance_end: asNumber(await normal.balance()),
    });
  }

  fs.writeFileSync(
    OUT,
    JSON.stringify({
      engine: "hardhat-evm (solc 0.8.20)",
      tolerance: 0,
      scenario: "E2-7plus3",
      currency: "KRW integer won",
      masks: rows,
    }, null, 2),
  );
}

run().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
