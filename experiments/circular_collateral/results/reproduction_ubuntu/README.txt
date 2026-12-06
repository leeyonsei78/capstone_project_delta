# Independent Ubuntu reproduction

- Source: clean clone at commit `7098fed642c5a9db6fc02419c7d14ea76659dfce`.
- Host: VirtualBox Ubuntu VM `pentest-lab`, accessed through SSH `127.0.0.1:2222`.
- Initial toolchain: Python 3.12.3, Node 18.19.1, Foundry 1.10.1, solc 0.8.20.
- Final Hardhat compatibility check: Node v22.14.0, direct project-directory `npm test`: **185 passing**.
- E1 Python: 3,000 runs; B0 I2=1.0, I3=0.893, I4=1.0, I5=1.0; payment failure rate=0.899945.
- E2 Hardhat cross-check: 6 masks × 20 fields, integer tolerance 0, `all_match=true`.
- E1 selected cross-check: 30 runs, 8 fields, integer tolerance 0, `all_match=true` in both Hardhat and Foundry.
- Foundry pass group: Spike-0 4; Crosscheck30 1; E2 2; PatchedRegression 3; FundedInterest 5; Underwriting 1; RepairGas 1.
- Intended invariant detection is retained: I1 passes; I2/I3/I4 detect the preregistered baseline defects and are not counted as ordinary regression failures.
- `run_all.sh` required execution-time CRLF normalization with `tr -d '\r'`; the source file was not changed.
- The clean commit lacked `harness/package.json`; a VM-only dependency manifest was used to install OpenZeppelin and is not part of the source commit.

The complete untrimmed transcript is `ubuntu_reproduction.log`. Independent result snapshots are in `evidence/`; their SHA-256 values are also listed in `SHA256SUMS.txt` and at the end of the transcript.
