# Changelog

## Unreleased — CryptoMath+ monorepo (2027-01-02)

### Added
- Merged the native DeepSeek Harness plugin into the monorepo at `dsh-plugin/` (package `@local/cryptomath-dsh`, version 1.4.1). It registers the 14 CryptoMath tools as `cryptomath_*` through `ctx.tools.register`, adds `cryptomath_guide`, and forwards calls to the shared dependency-free Python core through `server/bridge.py`.
- `tests/test_dsh_sync.py`: verifies that the four shared Python modules are byte-identical between `plugins/cryptomath/server/` and `dsh-plugin/server/`, that `dsh-plugin/tools.json` matches `TOOL_SPECS`, and that the DSH bundle manifest/patch are present.

### License
- Added `LICENSE.md` at the repository root and identical copies under `plugins/cryptomath/` and `dsh-plugin/`, using **NANCL 2.0** (Noncommercial Attribution and No-Claude License), the same terms as Bamboo Annals under the new acronym.
- Updated README/DETAIL license wording; `tests/test_dsh_sync.py` now verifies the three license copies are identical.
- Revised NANCL 2.0 (2027-01-02): expanded into eight sections with definitions; refined the grant, attribution, termination and warranty wording; added a legal-basis section citing PRC laws and the Berne Convention, WIPO Copyright Treaty and TRIPS; and added Section 8 permitting free use of Cantong Cipher and other lawful encryption means, when necessary, to protect license rights.
- Reformatted all NANCL 2.0 license copies into a standardized legal-document layout: added a terms-and-conditions heading, an acceptance preamble, definitions 1.8–1.11, Section 9 (General Provisions), closing heading and an application appendix. Existing sections 1–8 and their wording were retained.

### Changed
- Repository renamed on GitHub from `cryptomath-codex-plugin` to `cryptomath-plus`; project branding is now **CryptoMath+**. The README was reorganized around both plugins while keeping the original technical content.
- Codex plugin display name, developer name, descriptions, prompts, and metadata now use CryptoMath+ and link to the new repository (plugin/tool identifiers and version 1.4.1 are unchanged).
- DSH bundle README, detail page, locale metadata, package metadata, and icon integration updated for the monorepo layout and new repository URL.

### Notes
- The existing GitHub release `v1.4.1` predates the four post-release commits (`48885ea`) and does not contain this monorepo merge; a new version/release should be cut when its packaged artifacts are needed.

## 1.4.1 — 2026-12-30


### Fixed
- `mcp.json`: added the required `"$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"` and removed the non-schema `tool_timeout_sec` field. Codex had warned `failed to parse plugin MCP config: missing field $schema` and loaded only the skill, so no CryptoMath MCP tools were available. Verified after reinstall with Codex CLI 0.180.0-alpha.5.1: the skill and the `cryptomath` MCP tools now load (tool calls succeed); the pre-existing TwinRelay plugin has the same `$schema` omission.
- MCP tool annotations: 13 read-only tools (including `formalize_request`, `decompose_problem`, `lean_audit`) now declare `readOnlyHint: true` (plus `destructiveHint: false`, `openWorldHint: false`), and `lean_check` is marked non-read-only. This lets read-only tools run in non-interactive `codex exec` / bridge sessions without an interactive approval prompt, while `lean_check` still needs approval when the client requires it.
- `plugin.json`: `defaultPrompt` reduced from 6 to 3 entries (Codex supports at most 3; it previously ignored the entire list).
- `formalize_request`: goal inference now chooses the earliest matching keyword, so “能否证明……？或者能否反驳它？” is classified as prove rather than disprove; bare “定义/define” no longer count as formalize triggers (they occur inside statements such as “定义为…”), so the P_T question is classified as prove rather than formalize.
- Docs: version/test-count updates (59 tests) and a note that Codex's default per-tool MCP timeout is 60 s while `lean_check` accepts up to 120 s; because the Agent Plugins schema cannot set `tool_timeout_sec` in `mcp.json`, raise Codex's MCP timeout in user config or run `lean`/`lake` manually for longer checks.
- Tests: Codex manifest contract tests (`mcp.json` `$schema` and allowed server fields, `defaultPrompt` ≤ 3, version sync), earliest-keyword goal inference, and MCP tool annotation tests (`readOnlyHint` for read-only tools, non-read-only `lean_check`); 60 tests total.

### Known limitation (unchanged)
- `formalize_request` matches operational-signal keywords literally: negated scope phrases such as “不涉及真实系统、凭据或部署操作” are still flagged and the handoff is withheld (the output says so). For a clean card, phrase the context without signal words (e.g. “仅做纯数学/理论研究”).

## 1.4.0 — 2026-12-30

### Added
- `lean_audit` MCP tool: static Lean 4 source audit that works without any Lean toolchain — flags `sorry`/`admit` proof gaps and `axiom`/`constant`/`unsafe`/`native_decide`/`#eval`/`run_cmd` tokens, counts declarations, lists `#print axioms` targets, and checks block-comment balance. Explicitly not a proof checker (regex/line scan).
- `lean_check` MCP tool: real Lean 4 / Lake verification when a local toolchain is available — modes `lean`, `lake-env-lean`, `lake-build`; discovers lean/lake from explicit args, `CRYPTOMATH_LEAN_BIN`/`LEAN_BIN`/`CRYPTOMATH_LAKE_BIN`/`LAKE_BIN`, PATH, or `~/.elan/bin`; never installs Lean/Mathlib; 5–120 s timeout that kills the whole process tree, 20,000-char output cap (including the truncation note); clear error when no toolchain is present; no shell is used (Windows `.cmd`/`.bat` wrappers are rejected; a `.py` wrapper runs under the current Python interpreter for tests/local wrappers); trust boundary documented (Lean elaboration can execute code).
- `references/lean-workflow.md`: static-vs-real workflow, token table, diagnostics/fixes table, `CodecRoundTrip.lean` walkthrough, Lake layout, trust/security notes, handoff and report templates, limitations.
- `[LEAN-VERIFIED]` evidence label: requires `lean_check` exit code 0 AND clean `#print axioms` (no `sorryAx`, `Lean.ofReduceBool`, or unapproved axioms); static audit or exit 0 alone is not enough.
- SKILL.md: expanded Lean 4 workflow (declarations → `lean_audit` → `lean_check` → `#print axioms` → label), `lean_audit`/`lean_check` tool rows and examples, updated self-check.
- README (bilingual): v1.4.0 feature highlights, Lean tool rows, 'Lean 4 proof checking, deepened' section, examples, evidence labels.
- Tests: new coverage for `lean_audit` (tokens, declaration counts, `#print axioms` targets, clean `CodecRoundTrip.lean`, validation), `lean_check` (fake `.py` Lean exit 0/1 wrappers on all platforms, missing toolchain, invalid inputs, paths with spaces/`&`, `.cmd` rejection, `lake-env-lean`/`lake-build` modes, bounded process-tree timeout), about list, and MCP tools/list (14 tools). 57 tests total.
- Review hardening: removed all `cmd.exe` usage (`.cmd`/`.bat` wrappers are rejected instead of invoked), so file paths cannot inject cmd metacharacters; `lean_check` uses `Popen` with process-tree termination on timeout and a bounded output drain; `mcp.json` tool timeout raised to 150 s; Windows timeout cleanup resolves `taskkill` via `%SystemRoot%\System32\taskkill.exe`; env-var values are no longer echoed in missing-toolchain errors; `lake-env-lean`/`lake-build` no longer require a discoverable `lean`; output fences adapt to embedded backticks; schemas add `oneOf` for `lean_audit` (`file` xor `source`), `maxLength` 500 on `lean_bin`/`lake_bin`, and a conditional `project_root` requirement for Lake modes.

### Changed
- `plugin.json` version 1.4.0; server version 1.4.0; descriptions and default prompts updated.
- `about` text now notes Lean tools and that `lean_audit` reads only the passed `.lean` file or source while `lean_check` runs local lean/lake (which may read project files and write build artifacts); Lean/Lake are never installed.
- `references/request-phrasing.md`: evidence labels and self-check include `[LEAN-VERIFIED]`.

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
