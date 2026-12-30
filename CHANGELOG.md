# Changelog

## 1.2.0 — 2026-12-30

### Added (merged from the `skill/bilingual-math-formalization` branch)
- Claim-extraction guidance in the skill: fix the deliverable type, bind objects and notation, preserve the source of each condition, write a testable target, split by dependency.
- "Lowest-cost verification" guidance: try direct proof, a known theorem, or a minimal counterexample first; use `research_brief` only for multi-step planning; distinguish finite-sample `[COMPUTED]` evidence from universal proofs.
- Lean 4 proof-checking instructions: align the natural-language claim with the Lean declaration, reuse the project toolchain (`lean` / `lake env lean` / `lake build`), repair diagnostics, inspect `#print axioms` for `sorryAx` or unapproved axioms, and never claim a proof is Lean-verified unless the check actually ran.
- `references/CodecRoundTrip.lean`: a Lean core-library proof that the encoder is injective on valid messages, derived from an explicit round-trip hypothesis. Not compiled in CI (Lean is not bundled).
- `references/formalization-examples.md`: bilingual worked examples (matrix column sums imply singularity; round-trip tests do not prove a codec reversible) and a claim-extraction checklist.
- README: Lean guidance, updated repository layout and version references; the branch's stricter "stop if a subproblem advances cryptanalysis" rule was intentionally not adopted, so the plugin keeps the v1.1 research scope (self-designed/public primitives and toy parameters are legitimate theory; operational misuse stays out of scope).

### Changed
- `SKILL.md` merged: v1.1.0 research stance, workflow and pure-math decomposition protocol plus the branch's claim-extraction, lowest-cost verification, Lean 4 section, and bilingual examples.
- `plugin.json` version bumped to 1.2.0; descriptions updated.

## 1.1.0 — 2026-12-30

### Added
- `decompose_problem` MCP tool: selects from seven pure-math decomposition packs (symmetric primitives, algebra/SAT, hash/MAC, public-key/lattice, protocol, side-channel theory, general), produces 2–8 self-contained subproblems with assumptions, acceptance criteria and suggested tools, a lifting plan, and self-contained handoff prompts.
- `sat_solve` MCP tool: exact DPLL SAT solver with unit propagation over CNF (≤ 64 variables, ≤ 4096 clauses, explicit node limit; SAT model verification, UNSAT, or explicit unknown).
- `boolean_poly_solve` MCP tool: GF(2) linear row reduction plus exhaustive solution counting for ANF Boolean systems (≤ 16 variables), with UNSAT detection via `1 = 0`.
- Skill section "把难题化为纯数学子问题" with a 7-step decomposition protocol: keep the original claim, strip the shell, generate subproblems, solve and verify, split recursively, lift back, hand off.
- `references/decomposition-patterns.md`: mapping table, faithfulness labels (equivalent / sufficient / relaxation / strengthening), handoff-card rules, and worked examples (S-box, differential trails, HMAC/PRF reduction, lattice SVP, fixed-permutation Even–Mansour).
- `tests`: 10 new tests (36 total) for decomposition selection/validation, SAT (SAT/UNSAT/PHP(3,2)/invalid), Boolean polynomial systems (unique/UNSAT/idempotence/constants), and MCP `tools/list` count.

### Changed
- Skill `SKILL.md` rewritten with clean text notation and the decomposition protocol; tool table and examples updated.
- `plugin.json` version bumped to 1.1.0; manifest descriptions and default prompts updated.
- README rewritten as an aligned English / 简体中文 document covering v1.1.0.

## 1.0.0 — 2026-12-30

- Initial release: research skill, 8 local math tools (research_brief, sbox_analysis, boolean_analysis, gf2_poly, modular_arithmetic, gf_linear_algebra, lattice_lll, about), 26 tests, local marketplace manifest, GitHub Actions workflow.
