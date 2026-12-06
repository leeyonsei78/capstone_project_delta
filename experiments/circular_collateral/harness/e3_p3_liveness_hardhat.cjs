const fs = require("fs");
const path = require("path");

const runnerRoot = process.env.CROSSCHECK_NODE_ROOT || path.resolve(__dirname, "../../../.codex-hardhat");
const solcRoot = process.env.CROSSCHECK_SOLC_ROOT || path.resolve(__dirname, "../../../.codex-solc");
const solc = require(path.join(solcRoot, "node_modules", "solc"));

const ROOT = path.resolve(__dirname, "../../..");
const CONTRACTS = path.join(ROOT, "blockchain-dental", "contracts");
const PATCHED = path.join(ROOT, "experiments", "circular_collateral", "patched");
const OZ = path.join(__dirname, "node_modules");
const OUT = path.join(__dirname, "..", "results", "e3_p3_liveness", "hardhat_boundary.json");

const DEC = 1_000_000n;
const PREMIUM = 100n * DEC;
const COVERAGE = 250_000n * DEC;
const REQUIRED_DEPOSIT = (COVERAGE + 99n) / 100n;
const PATIENT_MINT = 200_000n * DEC;
const PATIENT_NAME = "E3";

function findImport(importPath) {
  const candidates = [
    path.join(CONTRACTS, importPath),
    path.join(PATCHED, importPath.replace(/^patched\//, "")),
    path.join(OZ, importPath),
    path.join(OZ, importPath.replace(/^@openzeppelin\//, "@openzeppelin/")),
  ];
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) return { contents: fs.readFileSync(candidate, "utf8") };
  }
  return { error: `missing import ${importPath}` };
}

function compile() {
  const sources = {};
  for (const name of ["DentalInsuranceAccountingBase.sol", "P_atomic.sol", "P3DepositBacked.sol"]) {
    sources[`patched/${name}`] = {
      content: fs.readFileSync(path.join(PATCHED, name), "utf8"),
    };
  }
  sources["dental/MockUSDC.sol"] = {
    content: fs.readFileSync(path.join(CONTRACTS, "MockUSDC.sol"), "utf8"),
  };

  const input = {
    language: "Solidity",
    sources,
    settings: {
      optimizer: { enabled: true, runs: 1 },
      viaIR: true,
      evmVersion: "paris",
      outputSelection: { "*": { "*": ["abi", "evm.bytecode.object"] } },
    },
  };
  const output = JSON.parse(solc.compile(JSON.stringify(input), { import: findImport }));
  const errors = (output.errors || []).filter((item) => item.severity === "error");
  if (errors.length) throw new Error(errors.map((item) => item.formattedMessage).join("\n"));
  return {
    token: output.contracts["dental/MockUSDC.sol"].MockUSDC,
    strict: output.contracts["patched/P_atomic.sol"].P_atomic,
    depositBacked: output.contracts["patched/P3DepositBacked.sol"].P3DepositBacked,
  };
}

function asString(value) {
  return value.toString();
}

function errorText(error) {
  return error.shortMessage || error.reason || error.message || String(error);
}

async function deployFixture(ethers, artifacts, kind) {
  const [owner, patient] = await ethers.getSigners();
  const Token = new ethers.ContractFactory(artifacts.token.abi, artifacts.token.evm.bytecode.object, owner);
  const token = await Token.deploy();
  await token.waitForDeployment();
  await (await token.mint(patient.address, PATIENT_MINT)).wait();

  const artifact = kind === "A0_strict_P3" ? artifacts.strict : artifacts.depositBacked;
  const Insurance = new ethers.ContractFactory(artifact.abi, artifact.evm.bytecode.object, owner);
  const insurance = await Insurance.deploy(await token.getAddress(), 7);
  await insurance.waitForDeployment();
  await (await token.connect(patient).approve(await insurance.getAddress(), ethers.MaxUint256)).wait();
  return { ethers, owner, patient, token, insurance };
}

async function maturityTimestamp(ethers, days) {
  const latest = await ethers.provider.getBlock("latest");
  return BigInt(latest.timestamp) + BigInt(days) * 86_400n;
}

async function createDeposit(fixture, deposit, days = 365) {
  const { insurance, patient } = fixture;
  const maturity = await maturityTimestamp(fixture.ethers, days);
  const args = [
    patient.address,
    PATIENT_NAME,
    PREMIUM,
    COVERAGE,
    maturity,
    70,
    true,
    deposit,
  ];
  const id = await insurance.createPolicyWithDeposit.staticCall(...args);
  await (await insurance.createPolicyWithDeposit(...args)).wait();
  return { id, maturity };
}

async function setTime(provider, timestamp) {
  await provider.send("evm_setNextBlockTimestamp", [Number(timestamp)]);
  await provider.send("evm_mine");
}

async function main() {
  const hre = require(path.join(runnerRoot, "node_modules", "hardhat"));
  const { ethers } = hre;
  const artifacts = compile();
  const provider = ethers.provider;
  const rows = [];

  {
    const fixture = await deployFixture(ethers, artifacts, "A0_strict_P3");
    const { insurance, patient } = fixture;
    const maturity = await maturityTimestamp(ethers, 365);
    let accepted = false;
    let rejection = "";
    try {
      await insurance.createPolicy.staticCall(
        patient.address,
        PATIENT_NAME,
        PREMIUM,
        COVERAGE,
        maturity,
        70,
        true,
      );
      accepted = true;
    } catch (error) {
      rejection = errorText(error);
    }
    rows.push({
      arm: "A0_strict_P3",
      deposit_case: "zero",
      deposit_units: "0",
      accepted,
      rejection,
      issued_policies: asString(await insurance.totalPoliciesCreated()),
      contract_balance_units: asString(await tokenBalance(ethers, fixture.token, insurance)),
    });
  }

  for (const [depositCase, deposit] of [
    ["zero", 0n],
    ["below", REQUIRED_DEPOSIT - 1n],
    ["exact", REQUIRED_DEPOSIT],
    ["above", REQUIRED_DEPOSIT + 1n],
  ]) {
    const fixture = await deployFixture(ethers, artifacts, "A1_P3D");
    const { insurance, patient } = fixture;
    const maturity = await maturityTimestamp(ethers, 365);
    const args = [
      patient.address,
      PATIENT_NAME,
      PREMIUM,
      COVERAGE,
      maturity,
      70,
      true,
      deposit,
    ];
    let accepted = false;
    let rejection = "";
    let inheritedUnbackedRejected = null;
    try {
      await insurance.createPolicyWithDeposit.staticCall(...args);
      await (await insurance.createPolicyWithDeposit(...args)).wait();
      accepted = true;
    } catch (error) {
      rejection = errorText(error);
    }
    if (accepted && depositCase === "exact") {
      try {
        await insurance.createPolicy.staticCall(
          patient.address,
          PATIENT_NAME,
          PREMIUM,
          COVERAGE,
          await maturityTimestamp(ethers, 365),
          70,
          true,
        );
        inheritedUnbackedRejected = false;
      } catch (_error) {
        inheritedUnbackedRejected = true;
      }
    }
    rows.push({
      arm: "A1_P3D",
      deposit_case: depositCase,
      deposit_units: asString(deposit),
      accepted,
      rejection,
      issued_policies: asString(await insurance.totalPoliciesCreated()),
      contract_balance_units: asString(await tokenBalance(ethers, fixture.token, insurance)),
      cash_premiums_units: asString(await insurance.cashPremiums()),
      inherited_unbacked_rejected: inheritedUnbackedRejected,
    });
  }

  const normal = await deployFixture(ethers, artifacts, "A1_P3D");
  const normalCreated = await createDeposit(normal, REQUIRED_DEPOSIT);
  const maxLoan = await normal.insurance.getMaxLoanAmount(normalCreated.id);
  await (
    await normal.insurance.connect(normal.patient).requestPolicyLoan(normalCreated.id, 1_000n * DEC)
  ).wait();
  let normalClaimRejected = false;
  let normalClaimRejection = "";
  try {
    await normal.insurance.connect(normal.patient).submitClaim.staticCall(
      normalCreated.id,
      50_000n * DEC,
      "D",
      "",
    );
  } catch (error) {
    normalClaimRejected = true;
    normalClaimRejection = errorText(error);
  }

  const debt = await deployFixture(ethers, artifacts, "A1_P3D");
  const debtCreated = await createDeposit(debt, 50_000n * DEC, 1);
  await (await debt.insurance.setOracleMode(false)).wait();
  const claimId = await debt.insurance.connect(debt.patient).submitClaim.staticCall(
    debtCreated.id,
    50_000n * DEC,
    "D",
    "",
  );
  await (await debt.insurance.connect(debt.patient).submitClaim(
    debtCreated.id,
    50_000n * DEC,
    "D",
    "",
  )).wait();
  await (await debt.insurance.approveClaim(claimId)).wait();
  await setTime(provider, debtCreated.maturity + 86_400n);
  let maturityRejected = false;
  let maturityRejection = "";
  try {
    await debt.insurance.processMaturityRefund.staticCall(debtCreated.id);
  } catch (error) {
    maturityRejected = true;
    maturityRejection = errorText(error);
  }

  rows.push({
    arm: "A1_P3D",
    scenario: "normal_cash_loan",
    admission_deposit_units: asString(REQUIRED_DEPOSIT),
    max_loan_units: asString(maxLoan),
    loan_units: asString(1_000n * DEC),
    claim_gate_rejected: normalClaimRejected,
    claim_gate_rejection: normalClaimRejection,
  });
  rows.push({
    arm: "A1_P3D",
    scenario: "maturity_against_approved_debt",
    admission_deposit_units: asString(50_000n * DEC),
    approved_unpaid_units: asString(await debt.insurance.approvedUnpaid()),
    maturity_gate_rejected: maturityRejected,
    maturity_gate_rejection: maturityRejection,
  });

  const result = {
    engine: "hardhat-evm (solc 0.8.20)",
    tolerance: 0,
    scenario: "E3 P3 liveness boundary",
    coverage_units: asString(COVERAGE),
    required_deposit_units: asString(REQUIRED_DEPOSIT),
    rows,
    assertions: {
      a0_zero_rejected: rows[0].accepted === false,
      a1_below_rejected: rows.find((row) => row.deposit_case === "below").accepted === false,
      a1_exact_accepted: rows.find((row) => row.deposit_case === "exact").accepted === true,
      a1_above_accepted: rows.find((row) => row.deposit_case === "above").accepted === true,
      a1_inherited_unbacked_rejected: rows.find((row) => row.deposit_case === "exact").inherited_unbacked_rejected === true,
      normal_cash_loan_claim_gate: normalClaimRejected,
      maturity_gate_against_approved_debt: maturityRejected,
    },
  };
  result.assertions.all_controls_pass = Object.values(result.assertions).every(Boolean);
  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  fs.writeFileSync(OUT, JSON.stringify(result, null, 2));
  console.log(JSON.stringify(result, null, 2));
  if (!result.assertions.all_controls_pass) process.exitCode = 1;
}

async function tokenBalance(ethers, token, insurance) {
  return token.balanceOf(await insurance.getAddress());
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
