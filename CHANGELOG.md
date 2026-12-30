# Changelog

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
