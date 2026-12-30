# Changelog

## 1.3.0 — 2026-12-30

### Added
- `formalize_request` MCP tool: turns a natural-language request into a Research Request Card with restatement (area + inferred goal), user context, missing-information checks, a keyword-level operational-signal check, and three faithful mathematical reformulations. When real-target/credential/deploy-attack wording is detected it flags the wording, produces no operational steps, and withholds the handoff prompt; it never advises hiding intent.
- `decompose_problem`: optional `scope` argument (≤ 500 chars, copied verbatim) and a Scope header in the output and every handoff card (default: pure-mathematics / theoretical analysis only; no real-system, credential, or deployment operations requested).
- `references/request-phrasing.md`: how to phrase legitimate cryptography-math requests to reduce false refusals, with before/after examples, refusal triage checklist, Codex/ChatGPT/API context tips, and an honest research-context template.
- Skill section "先澄清请求与表述（降低误拒）", `formalize_request` tool row and example, `scope` documented for `decompose_problem`.
- README (bilingual): feature highlights, tools table, request-card examples, and a section on getting past over-refusal legitimately (not a jailbreak; never hides intent).
- Tests: new coverage for `formalize_request` (card sections, missing info, operational-signal withholding, validation), scope headers, about list, and MCP tools/list (12 tools).
- Review hardening: ASCII goal keywords match on word boundaries (so "improve" no longer matches "prove" and "account" no longer matches "count"), and the bare single-character 界 is no longer a "bound" keyword (use 上界/下界; avoids 世界 false positives); `scope` rejects newlines, Unicode line separators and triple backticks and is limited to 500 raw characters; `formalize_request` schemas declare `maxLength` 6000/1000; signal-branch caveat and conditional usage notes; docs wording harmonized (five-part template; handoff generated when no operational signals are detected). 45 tests total.

### Changed
- `plugin.json` version 1.3.0; server version 1.3.0; descriptions and default prompts updated.
- README version references and repository layout updated (server/formalize_data.py, request-phrasing.md).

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
