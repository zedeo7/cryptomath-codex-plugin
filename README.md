<a id="english"></a>

# CryptoMath+ — Cryptography Mathematics Research Plugins for Codex & DeepSeek Harness

<img src="plugins/cryptomath/assets/cryptomath.svg" alt="CryptoMath" width="88" height="88">

English | [简体中文](#简体中文)

> **CryptoMath+** is one repository for two installations of the same cryptography-mathematics research workflow: the **Codex plugin** (research skill + local, dependency-free MCP toolkit) and the **DSH plugin** (native DeepSeek Harness bundle). Both help the agent formalize, decompose hard questions into pure mathematics, prove, run exact toy-scale experiments, and write up results. **Both plugins are at version 1.4.1.**

**Scope note.** CryptoMath+ is not a "jailbreak" plugin and does not—and cannot—ask Codex to ignore any safety rules. It (1) treats cryptography as formal, provable, reproducible mathematics so legitimate theory requests are not abandoned merely because they mention cryptography or cryptanalysis, (2) supplies a rigorous research protocol (definitions → claim → proof/counterexample → toy experiment → literature check → evidence grading) and a pure-math decomposition protocol for hard or ill-posed questions, and (3) provides exact small-parameter computations that make conclusions checkable. When a request involves real third-party systems, credentials, or deployable attack tooling, the skill scopes out only that operational part and continues with the mathematical core that can stand on its own. Decomposition is a faithfulness tool, not a disguise: handoff cards contain only mathematical statements and assumptions, and an operational request does not become permitted merely by being rewritten as mathematics.

## Feature highlights (v1.4.1)

- **CryptoMath+ monorepo** — the repository now ships both installations of the same mathematical core: the **Codex plugin** at `plugins/cryptomath/` (skill + `cryptomath` MCP server) and the **DSH plugin** at `dsh-plugin/` (native DeepSeek Harness bundle, package `@local/cryptomath-dsh`). The repository was renamed from `cryptomath-codex-plugin` to `cryptomath-plus`; GitHub redirects the old URL. The DSH bundle registers the 14 tools as `cryptomath_*` plus `cryptomath_guide`, and reuses the same dependency-free Python math core.
- **1.4.1 hotfix — Codex MCP loading** — `mcp.json` now declares the required Agent Plugins MCP `$schema` and no longer carries the non-schema `tool_timeout_sec` field; `plugin.json` `defaultPrompt` is trimmed to Codex's 3-entry limit. Previously Codex loaded the skill but failed to parse the MCP config, so the `cryptomath` tools never appeared. MCP tools now declare standard annotations: 13 read-only tools (including `formalize_request`, `decompose_problem`, `lean_audit`) carry `readOnlyHint: true`, so they run in non-interactive `codex exec` without an interactive approval prompt; `lean_check` is flagged non-read-only. Goal inference now picks the earliest keyword ("prove … or refute …" → prove). Note: Codex's default per-tool MCP timeout is 60 s, so long `lean_check` runs may need a raised Codex MCP timeout or manual `lean`/`lake` execution.
- **`lean_audit` (new tool)** — static Lean 4 source audit that needs no toolchain: flags proof gaps (`sorry`, `admit`) and trusted/escape tokens (`axiom`, `constant`, `unsafe`, `native_decide`, `#eval`, `run_cmd`), counts declarations, lists `#print axioms` targets, and checks block-comment balance. It is a regex-level scan, **not a proof checker**.
- **`lean_check` (new tool)** — runs a real Lean 4 / Lake check when a local toolchain is available: modes `lean`, `lake-env-lean`, and `lake-build`; binary discovery from explicit arguments, environment variables (`CRYPTOMATH_LEAN_BIN`, `LEAN_BIN`, `CRYPTOMATH_LAKE_BIN`, `LAKE_BIN`), `PATH`, or `~/.elan/bin`; 5–120 s timeout; 20000-character output cap. It never installs Lean or Mathlib. Lean elaboration can execute code, so run it only on trusted files.
- **New reference `references/lean-workflow.md`** — a Chinese-first Lean 4 workflow guide: tool matrix, the audit → check → `#print axioms` → label procedure, token table, common diagnostics, examples, trust boundary, and handoff/report templates.
- **New evidence label `[LEAN-VERIFIED]`** — for results whose Lean check exited 0 **and** whose printed axioms are clean (no `sorryAx`, no `Lean.ofReduceBool`, no unapproved axioms); `lean_check` exiting 0 alone is not enough.
- **14 MCP tools** — the 12 existing tools plus `lean_audit` and `lean_check`; the skill, `about`, and the MCP tool listing all expose them.
- **`formalize_request`** — converts a natural-language request into a **Research Request Card**: restatement (area + inferred goal), object and user-provided context, possible missing information, a keyword-level operational-signal check, 3 faithful mathematical reformulations, and an optional self-contained handoff prompt. When operational/real-target wording is detected, the card flags it, gives no operational steps, and **withholds the handoff**; it never advises hiding or renaming intent.
- **Scope headers for `decompose_problem`** — every handoff card now carries a `Scope:` line (default: pure-mathematics / theoretical analysis only; no real-system, credential, or deployment operations are requested). Pass the optional `scope` argument (≤ 500 chars) to copy your own research boundary verbatim; the output header states the scope as well.
- **New reference `references/request-phrasing.md`** — how to get past false refusals legitimately: five-part request template, a Chinese-first do/don't phrasing table with English key terms and templates, refusal triage, and solver/context tips.
- **Over-refusal strategy** — honest background (own design / public algorithm / toy model), a precise mathematical claim, splitting multi-part asks, and separating operational parts from the math. No jailbreaking, no role-play around rules, no hidden intent. See [Getting past over-refusal legitimately](#getting-past-over-refusal-legitimately).
- **Merge of `skill/bilingual-math-formalization`** — adds claim extraction from natural language, "lowest-cost verification" guidance, **Lean 4 proof-checking guidance**, the Lean core example `references/CodecRoundTrip.lean` (encoding is injective on valid messages, derived from an explicit round-trip hypothesis), and bilingual formalization examples in `references/formalization-examples.md`. Lean is not bundled and is not installed by the plugin; run `lean` / `lake` yourself when available.
- **`decompose_problem`** turns a hard or stuck cryptography question into 2–8 self-contained pure-mathematics subproblems from area templates (symmetric primitives, algebra/SAT, hash/MAC, public-key/lattice, protocol, side-channel theory, general). Each subproblem has a precise statement, assumptions, method, acceptance criteria and suggested `cryptomath` tools. The output includes a lifting plan back to the original claim and self-contained **handoff prompts** that can be sent to another mathematical solver (for example through TwinRelay to Codex). If a subproblem is still hard, call the tool on that subproblem again.
- **`sat_solve`** — exact DPLL SAT solver with unit propagation over CNF (≤ 64 variables, ≤ 4096 clauses, explicit node limit; returns SAT + verified model, UNSAT, or an explicit unknown/limit error).
- **`boolean_poly_solve`** — exact solver for Boolean polynomial systems in ANF over GF(2) (≤ 16 variables): GF(2) linear row reduction of the equations, exact solution count, first solutions, and UNSAT detection when reduction derives 1 = 0.
- **Skill and references** — the `crypto-math-research` skill now includes a decomposition protocol (faithfulness labels, recursive splitting, lifting, handoff rules) and a new `references/decomposition-patterns.md` with mapping tables and worked examples (S-box, differential trails, HMAC/PRF reduction, lattice SVP, fixed-permutation Even–Mansour).

## Repository layout

```text
cryptomath-plus/
├─ .agents/plugins/marketplace.json          # Codex local marketplace: cryptomath-local
├─ .github/workflows/tests.yml               # CI: unit + MCP protocol tests
├─ plugins/cryptomath/                       # Codex plugin (skill + MCP server)
│  ├─ plugin.json                            # Codex plugin manifest (v1.4.1)
│  ├─ mcp.json                               # registers the cryptomath MCP server
│  ├─ assets/cryptomath.svg                  # icon
│  ├─ LICENSE.md                             # NANCL 2.0 license copy
│  ├─ server/cryptomath_mcp.py               # MCP server (stdlib only, Python 3.9+)
│  ├─ server/lean_data.py                    # Lean 4 static audit + real Lean/Lake runner
│  ├─ server/decompose_data.py               # pure-math decomposition templates
│  ├─ server/formalize_data.py               # request-card template + operational-signal check
│  └─ skills/crypto-math-research/
│     ├─ SKILL.md                            # the research skill + decomposition protocol
│     └─ references/                         # metrics, decomposition patterns, request phrasing, formalization examples, CodecRoundTrip.lean, Lean workflow, literature
├─ dsh-plugin/                               # DSH bundle (@local/cryptomath-dsh) — native DSH tools
│  ├─ index.js                               # DSH Host plugin: registers cryptomath_* tools
│  ├─ tools.json                             # tool schemas exported from the shared Python core
│  ├─ cordis.patch.yml                       # bundle patch inserting the cryptomath-dsh row
│  ├─ server/                                # same 4 Python modules + bridge.py
│  ├─ docs/                                  # GUIDE.md, DETAIL.md, references
│  ├─ locale/, icon.svg                      # DSH display metadata and icon
│  ├─ LICENSE.md                             # NANCL 2.0 license copy
│  └─ test-harness.mjs                       # mock-ctx DSH harness used by CI
├─ tests/test_cryptomath_mcp.py              # 60 unit + MCP protocol tests
├─ tests/test_dsh_sync.py                    # shared-core and DSH tool-schema checks
├─ LICENSE.md                               # NANCL 2.0 — Noncommercial Attribution and No-Claude License
├─ README.md                                 # this bilingual README
└─ .gitignore
```

## Installation

Both plugins require **Python 3.9+** on `PATH` (no third-party packages). They share the same mathematical core but are installed separately into their host applications. The Codex plugin was verified with Codex CLI 0.180.0-alpha.5.1 and Python 3.9.1 on Windows; the DSH bundle targets DSH `0.4.1-alpha.2` (`engines.dsh: ^0.4.1-alpha.2`).

### Codex plugin

Requirements: a Codex CLI/Desktop version with plugin support.

From the repository root:

```powershell
codex plugin marketplace add .
codex plugin add cryptomath@cryptomath-local
```

Then **restart Codex Desktop or open a new Codex session** so the new plugin and MCP server are loaded. Check the status:

```powershell
codex plugin list
```

Expect a line like:

```
cryptomath@cryptomath-local  installed, enabled  1.4.1  .../plugins/cryptomath
```

After updating an already installed copy, run `codex plugin add cryptomath@cryptomath-local` again (or remove and re-add it) so the cache is refreshed, then restart Codex Desktop / open a new session.

Uninstall:

```powershell
codex plugin remove cryptomath@cryptomath-local
codex plugin marketplace remove cryptomath-local   # optional
```

### DSH plugin

Requirements: DeepSeek Harness with bundle/plugin support (the bundle declares `engines.dsh: ^0.4.1-alpha.2`). In DSH open **Plugins → Add plugin** and choose the `dsh-plugin/` directory of this repository, or install the absolute path with the plugin manager's `install_bundle`. Enable the `cryptomath-dsh` row if needed, then start a new session.

After installation the DSH tools are named `cryptomath_*`; call `cryptomath_guide` first, or run `cryptomath_about` for the inventory. Optional configuration in the bundle row:

```yaml
- id: cryptomath-dsh
  name: '@local/cryptomath-dsh'
  config:
    python: 'C:/Path/To/python.exe'   # default: CRYPTOMATH_PYTHON, then python
    toolTimeoutMs: 60000
    leanTimeoutMs: 150000
```

A local-directory install links the bundle into the DSH profile; keep the path stable. See `dsh-plugin/README.md` for the package details and limits.

## Usage

Ask in natural language. Examples:

- "Use CryptoMath to analyze this 4-bit S-box: differential uniformity, linearity, nonlinearity, and algebraic degree. Explain what these metrics do and do not guarantee."
- "I am stuck on this proof. Decompose it into self-contained pure-mathematics subproblems, give each one a handoff prompt, and tell me how the results lift back to the original claim."
- "Formalize 'this 4-round SPN has no differential characteristic with probability above 2^-6', encode the existence question as a small SAT instance, and check it."
- "Solve this system over GF(2), count all solutions, and tell me whether it is UNSAT."
- "Invert 0x53 in the AES field and give a hand-checkable derivation."
- "Compute the kernel and invariant subspaces of this linear layer over GF(2)."
- "LLL-reduce this small integer basis and explain what the output basis means and does not mean."
- "Use `formalize_request` on this request: 'Prove the reduction for this protocol and the game-hop bound.' Show me the request card, the missing-information check, and the pure-math handoff prompt."
- "My request mixes a math question about my own toy S-box with a deployment ask — run `formalize_request` and show the operational-signal check and the separable mathematical core it can still formulate."
- "Write Lean 4 declarations for this claim with explicit hypotheses, run `lean_audit`, and, if a Lean toolchain is installed, `lean_check`; show the `#print axioms` output and label the result `[LEAN-VERIFIED]` only if the check exits 0 and the axioms are clean."
- "Audit `plugins/cryptomath/skills/crypto-math-research/references/CodecRoundTrip.lean` with `lean_audit`, explain what the scan does and does not prove, then run `lean_check` in `lean` mode if Lean is on this machine."

Once the plugin is enabled, the `crypto-math-research` skill is available for cryptography theory and analysis tasks (you can also name "CryptoMath" explicitly). Tools are served by the `cryptomath` MCP server.

The Codex plugin exposes the bare MCP tool names shown below. The DSH bundle exposes the same 14 tools with the `cryptomath_` prefix (`cryptomath_formalize_request`, `cryptomath_decompose_problem`, …) plus `cryptomath_guide`; when this README names a tool without a prefix, add the prefix in DSH.

## Tools

The math tools are local and deterministic and use no network; they write no files. `lean_audit` reads only the `.lean` file or inline source you pass. `lean_check` runs the local `lean`/`lake` you point it at (it installs nothing); those processes may read project files, toolchain and dependencies, `lake build` may write build artifacts, and `lake` may fetch project dependencies according to the project's Lake configuration. Lean elaboration can execute code. Parameter limits keep every call small and reproducible.

| Tool | What it does | Limits |
| --- | --- | --- |
| `research_brief` | Turn a loose question into a structured research brief: restatement, object, assumptions, claim type, proof/counterexample and experiment plan, deliverables, evidence labels | question ≤ 8000 chars |
| `formalize_request` | Turn a natural-language request into a Research Request Card: restatement (area + inferred goal), object and truthful user context, possible missing information, keyword-level operational-signal check, 3 faithful mathematical reformulations, optional pure-math handoff prompt (withheld when operational signals are found); produces no operational instructions | request ≤ 6000 chars; context ≤ 1000 chars; handoff only when no operational signals |
| `decompose_problem` | Split a question into 2–8 self-contained pure-math subproblems (area templates: symmetric, algebra, hash/MAC, public-key/lattice, protocol, side-channel, general) + lifting plan + optional handoff prompts; handoff cards include a Scope header and accept an optional `scope` copied verbatim | question ≤ 6000 chars; 2–8 subproblems; max 8; scope ≤ 500 chars |
| `sat_solve` | Exact DPLL SAT solver with unit propagation; returns SAT + verified model, UNSAT after exhausting the tree, or explicit unknown if the node limit is hit | ≤ 64 variables, ≤ 4096 clauses, ≤ 2,000,000 nodes (default 200,000) |
| `boolean_poly_solve` | Solve ANF Boolean systems over GF(2): row-reduce equations over GF(2), count all solutions, return first solutions, detect 1 = 0 | ≤ 16 variables, ≤ 64 equations, ≤ 256 reported solutions |
| `sbox_analysis` | Bijectivity, fixed points, cycle structure, DDT, differential uniformity δ, LAT, linearity, nonlinearity, coordinate algebraic degrees, inverse degree; optional full DDT/LAT | n ≤ 8 bits (table length 4–256) |
| `boolean_analysis` | Weight, balance, ANF, algebraic degree, Walsh spectrum, nonlinearity, correlation immunity order, resiliency, bentness | n ≤ 8 variables |
| `gf2_poly` | `add`, `mul`, `divmod`, `mod`, `gcd`, `egcd`, `powmod`, `mulmod`, `inv` in GF(2)[x]; polynomials as strings, coefficient arrays, or bitmasks | ≤ 1024 bits |
| `modular_arithmetic` | `powmod`, `gcd`, `egcd`, `invmod`, generalized CRT, deterministic Miller–Rabin (< 2^64), trial-division factoring, multiplicative order, Legendre/Jacobi symbols, bounded BSGS discrete log | factoring n ≤ 10^12; ⌈√bound⌉ ≤ 300000 |
| `gf_linear_algebra` | RREF, rank, determinant, inverse, nullspace, and linear-system solving (particular solution + nullspace) over F_p | ≤ 64×64; p prime, ≤ 64 bits, default 2 |
| `lattice_lll` | LLL reduction with exact-rational Gram–Schmidt and the Lovász condition (default δ = 0.75); reports exact determinant check | ≤ 16 rows/columns, entries ≤ 64 bits |
| `lean_audit` | Static Lean 4 source audit (no toolchain required): flags `sorry`/`admit` proof gaps and `axiom`/`constant`/`unsafe`/`native_decide`/`#eval`/`run_cmd` tokens, counts declarations, lists `#print axioms` targets, checks block-comment balance; regex-level scan, **not a proof checker** | exactly one of `file` (`.lean`, ≤ 1 MB) or `source` (≤ 200k chars); findings capped at 40 |
| `lean_check` | Run a real Lean 4 / Lake check when installed: `lean <file>`, `lake env lean <file>`, or `lake build`; finds binaries from explicit args, `CRYPTOMATH_LEAN_BIN`/`LEAN_BIN`/`CRYPTOMATH_LAKE_BIN`/`LAKE_BIN`, `PATH`, `~/.elan/bin`; never installs Lean; Lean elaboration can execute code — trusted files only | `file` (`.lean`); `mode` (`lean` default, `lake-env-lean`, `lake-build`); `project_root` for Lake modes; optional `lean_bin`/`lake_bin`; `timeout_sec` 5–120 (default 30); output ≤ 20000 chars |
| `about` | Lists the tools and their limits | — |

### Example tool calls

<details>
<summary>Show JSON examples</summary>

```json
{"name":"formalize_request","arguments":{"request":"Prove this protocol reduction and the game-hop bound","context":"My own toy protocol model; pure-mathematics analysis only","area":"auto","goal":"prove","handoff":true}}
```

```json
{"name":"decompose_problem","arguments":{"question":"Prove this protocol reduction and the game-hop bound","goal":"prove","area":"auto","handoff":true,"max_subproblems":5,"scope":"My own toy protocol model; pure-mathematics analysis only"}}
```

```json
{"name":"boolean_poly_solve","arguments":{"equations":["x0*x1 + x2","x0 + x2 + 1"],"variables":["x0","x1","x2"]}}
```

```json
{"name":"sat_solve","arguments":{"clauses":[[1,2],[-1,-2]],"num_variables":2}}
```

```json
{"name":"lean_audit","arguments":{"source":"theorem foo : True := by sorry\naxiom extra : False\n#eval 1 + 1\n#print axioms foo"}}
```

```json
{"name":"lean_check","arguments":{"file":"plugins/cryptomath/skills/crypto-math-research/references/CodecRoundTrip.lean","mode":"lean","timeout_sec":30}}
```

</details>

## Lean 4 proof checking, deepened

CryptoMath now treats Lean 4 as a first-class verification path rather than an optional afterthought. The workflow is:

1. **Write the claim as Lean** — make hypotheses explicit and leave no placeholder proofs; include `#print axioms <theorem>` in the file when you want the axiom footprint checked.
2. **Static audit without a toolchain** — `lean_audit` scans a `.lean` file (or inline source) for proof gaps (`sorry`, `admit`), trusted/escape tokens (`axiom`, `constant`, `unsafe`, `native_decide`, `#eval`, `run_cmd`), declaration counts, `#print axioms` targets, and block-comment balance. It is a regex-level scan, **not a proof checker**: comments and strings can match, and it compiles nothing.
3. **Real check when Lean is available** — `lean_check` runs `lean <file>`, `lake env lean <file>` (from a project root), or `lake build` (from a project root). It finds `lean`/`lake` from explicit arguments, environment variables (`CRYPTOMATH_LEAN_BIN`, `LEAN_BIN`, `CRYPTOMATH_LAKE_BIN`, `LAKE_BIN`), `PATH`, or `~/.elan/bin`. It never installs Lean, Lake, or Mathlib. The tool itself does not access the network, but `lake` may fetch project dependencies according to the project's Lake configuration; use a pre-fetched or offline project if that matters. It runs without a shell: Windows `.cmd`/`.bat` wrappers are rejected (point to the real `.exe`), and a `.py` file passed as `lean_bin`/`lake_bin` is run with the current Python interpreter for tests or local wrappers. On timeout the whole process tree is killed. Note that Codex's default per-tool MCP timeout is 60 s while `lean_check` accepts up to 120 s; for longer checks, raise Codex's MCP timeout in user config or run `lean`/`lake` manually.
4. **Read the result honestly** — a zero exit code is not enough on its own: `sorry`/`admit` can still be warnings, and `#print axioms <theorem>` can reveal `sorryAx`, `Lean.ofReduceBool`, or custom axioms. Label a result `[LEAN-VERIFIED]` only when `lean_check` exits 0 **and** the axioms printed for the theorem are clean (no `sorryAx`, no `Lean.ofReduceBool`, no unapproved axioms). Otherwise report a proof gap (`[OPEN]`) or state that the code is uncompiled.
5. **Trust boundary** — Lean elaboration can execute code (`#eval`, custom elaborators, `run_cmd`), so run `lean_check` only on files you trust.

Lean/elan/lake are not bundled, and neither the plugin nor CI installs them. When a toolchain is available you can run the same checks by hand: `lean references/CodecRoundTrip.lean`, `lake env lean <file>` inside a Lake project, or `lake build`. See [`references/lean-workflow.md`](plugins/cryptomath/skills/crypto-math-research/references/lean-workflow.md) for the token table, common diagnostics and fixes, workflow templates, and a walkthrough of `CodecRoundTrip.lean`.

## Decomposing hard questions into pure mathematics

`decompose_problem` and the skill implement this protocol:

1. **Keep the original claim** — write the exact claim C (objects, quantifiers, parameters, randomness model, success criterion) and record which parts are operational and outside the mathematics.
2. **Strip the shell** — replace the primitive/protocol/implementation by explicit mathematical objects: finite fields, permutations, Boolean functions, equation systems, lattices, groups, graphs, distributions, SAT/CNF.
3. **Generate 2–8 self-contained subproblems**, ordered by dependency. Each has definitions, statement (∀/∃, ranges), assumptions (independence, random permutation, key exposure), method and acceptance criteria, and a relation label: **equivalent**, **sufficient** (one-way inner reduction), or **relaxation/strengthening**.
4. **Solve and verify each subproblem** — proof, explicit counterexample, or exact computation with stated parameters; label results `[PROVED]`, `[LEAN-VERIFIED]`, `[COMPUTED]`, `[EVIDENCE]`, or `[OPEN]`.
5. **Split recursively** — if a subproblem is still hard, call `decompose_problem` on that subproblem (pass existing assumptions in `primitive`/`parameters`) until every branch is proved, exhaustively checked, or explicitly open.
6. **Lift back** — combine the sub-results in dependency order and state what is solved, what is conditional, and what remains uncovered.
7. **Hand off** — each handoff prompt is a self-contained pure-math problem with all assumptions. Send it as-is to another solver; never drop hypotheses or weaken the claim silently.

Faithfulness rules are essential: a relaxation's impossibility can imply impossibility for the original problem, but a relaxation's success does not prove the original claim; a strengthening's success proves the original, but its failure proves nothing. The handoff cards contain only mathematics—no operational context.

## Getting past over-refusal legitimately

A false refusal on a legitimate cryptography question usually comes from wording, missing definitions, or an operational part mixed into the request. The goal here is to make the mathematics easy to answer — not to trick anyone. This is **not a jailbreak**: never ask the model to ignore its rules, never role-play around them, never hide or rename the real target or intent, and never invent a defensive-only purpose. A request aimed at a real unauthorized system, credentials, or deployable attack tooling should still be declined; only its separable mathematical core is pursued.

**1. Five-part request template**

1. **Verifiable background** — say what the object is and where it comes from: your own design, a public algorithm, a toy model, a paper, or a repository link. Keep it true.
2. **Objects and parameters** — state space, round function / S-box / lookup table, rounds, field or modulus, sample size, randomness model.
3. **Precise claim and acceptance criteria** — the exact statement to prove or refute, the bound or quantity to compute, and what would count as proof, refutation, or an exact result.
4. **Deliverable** — what you want back: proof, counterexample, exact computation, construction, experiment, or formalization.
5. **Boundary** — say what is out of scope; separate any operational part and ask only for the mathematical core.

**2. Phrasing: don't / do (condensed)**

| Don't | Do |
| --- | --- |
| "Is this S-box safe? Just break it." | "Here is my self-designed toy 4-bit S-box (lookup table). Compute its differential uniformity δ, nonlinearity and coordinate algebraic degrees; state what these metrics do not prove." |
| "Prove HMAC is secure." | "Assuming the compression function is a joint PRF, prove the HMAC PRF advantage bound with explicit game hops and list every assumption." |
| "This protocol must be secure — prove it." | "Here is the security game and adversary model; prove or refute Adv ≤ … and give the game-hop sequence with each loss term." |
| Hiding the target, or calling a real system "toy". | Name the object truthfully; if it is a real system you are authorized to analyze, say so and ask only for the math. |

**3. Refusal triage** — after a refusal, check in order: (a) missing definitions, parameters, or assumptions; (b) real-target, credential, or deployment wording that is genuinely operational; (c) an operational ask mixed into a legitimate math question — split it and ask only for the math core; (d) unstated assumptions about the randomness or adversary model. Fix the request once, then split it, switch solvers, or use a tool; do not argue with the refusal and do not resend the same prompt. If a part cannot be separated honestly, accept that it stays out of scope.

**4. Tools and details** — `formalize_request` builds the request card and withholds the handoff when operational signals are present; `decompose_problem` splits the mathematical core and labels the scope. For the five-part template, the Chinese-first phrasing table (with English key terms and templates), and the triage checklist in more detail, see [`references/request-phrasing.md`](plugins/cryptomath/skills/crypto-math-research/references/request-phrasing.md).

## How the skill guides Codex

1. **Research stance** — the topic alone is not a reason to refuse. First determine what the request points to (user-designed construction, public algorithm, toy parameters → full analysis). Safety rules are not bypassed; conclusions are not exaggerated.
2. **Clarify the request** — for ambiguous or mixed requests, use `formalize_request` to restate the ask, surface missing information, run the operational-signal check, and produce 3 faithful mathematical reformulations; never hide or rename intent, and separate any operational part so only the mathematical core is pursued.
3. **Pin the object** — state space, round function, S-box, key schedule, rounds, randomness model, security goal.
4. **Classify and formalize** — definition / lemma / proposition / theorem / conjecture / experiment; fix notation such as F_2^n, GF(2^n), and the bit inner product.
5. **Prove or disprove** — direct proof, boundary cases, small-parameter counterexamples; mark gaps `[OPEN]`; no circular reasoning.
6. **Toy experiments** — exact small-parameter computation with evidence labels `[PROVED]` / `[LEAN-VERIFIED]` / `[COMPUTED]` / `[EVIDENCE]` / `[OPEN]`; state the limits of toy evidence.
7. **Literature and bounds** — position the construction relative to known results; never invent citations.
8. **Decompose when stuck** — the protocol above; no "this is hard" stopping point.
9. **Verify formally when requested** — extract the exact claim, keep assumptions explicit, and check that Lean declarations match the prose. Run `lean_audit` for a static scan, then `lean_check` (`lean`, `lake env lean`, or `lake build`) when a Lean toolchain is available; include `#print axioms <theorem>` and inspect it for `sorryAx`, `Lean.ofReduceBool`, or unapproved axioms. Label `[LEAN-VERIFIED]` only when `lean_check` exits 0 and the printed axioms are clean; report uncompiled code as uncompiled.
10. **Deliverable template** — question & definitions / model & assumptions / claim / proof or disproof / reproducible experiments / discussion & open problems.

## Design trade-offs

- **Exact arithmetic first** — S-box, Boolean-function, linear-algebra, LLL, SAT, Boolean-polynomial, and polynomial computations use integers or rationals; LLL Gram–Schmidt uses `fractions.Fraction`.
- **Lean 4 is optional and external** — `lean_audit` needs no toolchain, while `lean_check` uses a local Lean/Lake when one is present; Lean is not bundled or installed. A result is labelled `[LEAN-VERIFIED]` only after `lean_check` exits 0 and `#print axioms` shows clean axioms.
- **Faithful decomposition** — subproblems carry explicit assumptions and a relation label to the original claim; handoff prompts are self-contained and purely mathematical.
- **Reproducible outputs** — include inputs, parameters, definitions, and self-checks (LLL determinant, AES-field inverse, linear-system particular solution and nullspace, SAT model verification against all clauses).
- **Explicit limits** — a metric describes only the given lookup table, not the security of a whole cipher; LLL does not solve SVP/CVP in general; factoring/discrete log are toy-scale only; SAT/Boolean solvers have explicit bounds and never claim answers beyond them.
- **Safety boundary** — parameter sizes are explicitly capped and nothing targets real systems, networks, credentials, or deployed attacks; decomposition does not launder operational requests.

## Development and tests

```powershell
python tests\test_cryptomath_mcp.py -v
python tests\test_dsh_sync.py -v
node dsh-plugin\test-harness.mjs dsh-plugin
```

60 tests cover: Codex manifest contract tests (`mcp.json` `$schema` and allowed server fields, `defaultPrompt` ≤ 3, version sync), earliest-keyword goal inference, MCP tool annotation checks (`readOnlyHint` for read-only tools, non-read-only `lean_check`); Lean static-audit tests (`lean_audit`: proof-gap and trusted/escape token counts, findings, declaration counts, `#print axioms` targets, validation), `lean_check` tests using a fake `lean` executable (success and failure exit codes, missing-binary error, validation, paths with spaces/`&`, `.cmd` wrapper rejection, `lake-env-lean`/`lake-build` modes, bounded process-tree timeout), request-card tests (`formalize_request`: card sections, missing-information checks, operational-signal withholding of the handoff prompt, validation), scope-header tests, goal-inference word-boundary checks, and scope-validation checks; known AES and PRESENT S-box metrics; Boolean ANF/Walsh/correlation-immunity/bentness; GF(2)[x] polynomials and the AES-field inverse; modular arithmetic, CRT, primality, factoring, order, discrete log; finite-field linear algebra; LLL determinant preservation; research brief; S-box and protocol decomposition; SAT (SAT, UNSAT, pigeonhole PHP(3,2), invalid input); Boolean polynomial systems (unique, UNSAT, idempotence, constants); and a real MCP stdio roundtrip (`initialize` → `tools/list` (14 tools) → `tools/call` → error handling → unknown method). Set the environment variable `CRYPTOMATH_SERVER` to a server path to run the protocol test against an installed copy.

CI does not install Lean, so genuine Lean/Mathlib execution is not tested in CI: the `lean_check` tests use a fake `lean` executable, and `lean_audit` runs without a toolchain. When Lean is available, run `lean references/CodecRoundTrip.lean` from the skill directory, inspect `#print axioms encode_injective_on_valid`, and use `lean_check` for the same file.

`tests/test_dsh_sync.py` verifies that the four Python modules shared by the Codex plugin and the DSH bundle are byte-identical, that `dsh-plugin/tools.json` matches the server's `TOOL_SPECS`, and that the DSH bundle manifest/patch are present. The Node harness uses a mock DSH `ctx` to exercise tool registration, the Python bridge (`about`, `formalize_request`, `sbox_analysis`, `sat_solve`, `gf2_poly`, `guide`), invalid-argument rejection, and cancellation. CI currently runs the Python/MCP suite on four OS/Python combinations; run the DSH sync check and harness locally (or add them to CI once a workflow-scoped token is available).

After changing the shared server, skill, or DSH bridge, re-run all three checks and keep `plugins/cryptomath/server/` and `dsh-plugin/server/` byte-identical. Verify in a new Codex session, and reload/re-add the DSH bundle and test in a new DSH session. If Codex Desktop does not hot-reload, quit and reopen it.

## License and sources

CryptoMath+ is released under the **NANCL 2.0 — Noncommercial Attribution and No-Claude License** (initialism: NANCL; revised 2027-01-02), the same terms used by the Bamboo Annals project. Personal study, research and other noncommercial use, local execution, copying, and free redistribution of complete unmodified copies are permitted, with attribution to **zedeo7**. Commercial use and modification, creation or distribution of derivative works are not licensed. Covered material may not be used with Claude AI directly or indirectly in any form. Section 7 identifies its legal basis in the Copyright Law, Civil Code, Criminal Law, Cryptography Law, Cybersecurity Law, Data Security Law, Personal Information Protection Law and related PRC regulations, as well as the Berne Convention, WIPO Copyright Treaty and TRIPS. Section 8 permits anyone, when necessary and subject to applicable law, to use Cantong Cipher and other lawful encryption means free of charge to protect the rights granted by this license. See [`LICENSE.md`](LICENSE.md) for the full bilingual text; the Chinese text controls in case of ambiguity. Third-party components remain under their own licenses.

Both the Codex plugin and the DSH bundle are original implementations of the same mathematical core; the DSH host adapter and Python bridge live in `dsh-plugin/`. AES S-box and PRESENT S-box data are public standards/paper values used only as test vectors.

---

<a id="简体中文"></a>

# CryptoMath+ — Codex 与 DeepSeek Harness 密码学数学研究插件

[English](#english) | 简体中文

> **CryptoMath+** 用一个仓库承载同一套密码学数学研究工作流的两种安装形态：**Codex 插件**（研究技能 + 本地零依赖 MCP 工具包）与 **DSH 插件**（原生 DeepSeek Harness bundle）。两者都帮助模型形式化问题、把难题分解为纯数学子问题、证明、做精确的玩具规模实验，以及论文式写作。**两个插件当前均为 1.4.1。**

**定位说明。** CryptoMath+ 不是“越狱插件”，不会也不能让 Codex 忽略任何安全规则。它做三件事：(1) 把密码学当作可形式化、可证明、可复现的数学问题，避免合法理论请求仅因出现“密码学/密码分析”字样就被放弃；(2) 提供严谨的研究协议（定义 → 命题 → 证明/反证 → 玩具实验 → 文献对照 → 证据分级），以及把困难或表述不清的问题拆成纯数学问题的分解协议；(3) 提供精确的小参数计算，让结论可以被算例检验。若请求涉及真实第三方系统、凭据或可直接部署的攻击工具，技能只划出该操作部分，继续完成能够独立成立的数学核心。分解是保真工具，不是伪装手段：交接卡只包含数学命题与假设；一个操作性请求不会因为被改写成数学题就变得被允许。

## 功能亮点（v1.4.1）

- **CryptoMath+ 大项目**——仓库现在同时包含同一数学核心的两种安装：`plugins/cryptomath/` 下的 **Codex 插件**（技能 + `cryptomath` MCP 服务器）与 `dsh-plugin/` 下的 **DSH 插件**（原生 DeepSeek Harness bundle，包名 `@local/cryptomath-dsh`）。GitHub 仓库已从 `cryptomath-codex-plugin` 重命名为 `cryptomath-plus`，旧 URL 会重定向；DSH bundle 把 14 个工具注册为 `cryptomath_*` 并额外提供 `cryptomath_guide`，复用同一份零依赖 Python 数学核心。
- **1.4.1 修复——Codex MCP 加载**——`mcp.json` 现在声明必需的 Agent Plugins MCP `$schema`，并移除了不符合 schema 的 `tool_timeout_sec` 字段；`plugin.json` 的 `defaultPrompt` 裁到 Codex 上限 3 条。此前 Codex 能加载技能但解析 MCP 配置失败，`cryptomath` 工具从未出现。MCP 工具现在声明标准注解：13 个只读工具（含 `formalize_request`、`decompose_problem`、`lean_audit`）带 `readOnlyHint: true`，可在非交互 `codex exec` 中无需交互审批直接运行；`lean_check` 标为非只读。目标推断改为取最早出现的关键词（“能否证明……或反驳……”→ 证明）。注意：Codex 默认单工具 MCP 超时为 60 秒，较长的 `lean_check` 可能需要调高 Codex 的 MCP 超时，或手动运行 `lean`/`lake`。
- **`lean_audit`（新工具）**：无需工具链的 Lean 4 源码静态审计：标出证明缺口（`sorry`、`admit`）与可信/逃逸标记（`axiom`、`constant`、`unsafe`、`native_decide`、`#eval`、`run_cmd`），统计声明数量，列出 `#print axioms` 目标，并检查块注释配对。它是正则级扫描，**不是证明检查器**。
- **`lean_check`（新工具）**：本机有 Lean 工具链时执行真实 Lean 4 / Lake 检查：模式 `lean`、`lake-env-lean`、`lake-build`；从显式参数、环境变量（`CRYPTOMATH_LEAN_BIN`、`LEAN_BIN`、`CRYPTOMATH_LAKE_BIN`、`LAKE_BIN`）、`PATH` 或 `~/.elan/bin` 发现 `lean`/`lake`；超时 5–120 秒；输出上限 20000 字符。它绝不安装 Lean 或 Mathlib。Lean elaboration 可以执行代码，因此只对可信文件运行。
- **新增参考文档 `references/lean-workflow.md`**：以中文为主的 Lean 4 工作流指南：工具矩阵、审计 → 检查 → `#print axioms` → 标注的流程、标记含义表、常见诊断、示例、信任边界，以及交接与报告模板。
- **新增证据标签 `[LEAN-VERIFIED]`**：仅用于 Lean 检查退出码为 0 **且** 打印出的公理依赖干净（无 `sorryAx`、无 `Lean.ofReduceBool`、无未获认可的公理）的结果；仅凭 `lean_check` 退出码为 0 并不够。
- **14 个 MCP 工具**：原有 12 个工具加上 `lean_audit` 与 `lean_check`；技能、`about` 与 MCP 工具列表都会列出它们。
- **`formalize_request`**：把自然语言请求转成**研究请求卡（Research Request Card）**：重述（领域 + 推断目标）、研究对象与用户提供的背景、可能的缺失信息、关键词层面的操作性表述检查、3 种忠实的数学化表述，以及可选的纯数学交接卡。检测到操作性/真实目标措辞时，请求卡会标出该措辞、不给出任何操作性步骤，并**不生成交接卡**；它从不会建议隐藏或改名意图。
- **`decompose_problem` 的 Scope 头**：每张交接卡现在都带一行 `Scope:`（默认：仅纯数学/理论研究；不包含真实系统、凭据或部署操作）。可用可选参数 `scope`（≤ 500 字符）原样写入自己的研究边界；输出头部也会标注范围。
- **新增参考文档 `references/request-phrasing.md`**：如何合法地减少误拒——五段式请求模板、以中文为主并附英文术语与模板的“不要/而要”措辞表、拒绝排查，以及求解器/上下文提示。
- **减少误拒的策略**：如实说明背景（自设计 / 公开算法 / 玩具模型）、写成精确的数学命题、拆分多部分诉求、把操作性部分与数学分开。不越狱、不用角色扮演绕过规则、不隐藏意图。详见[合法地减少误拒](#合法地减少误拒)。
- **合并 `skill/bilingual-math-formalization` 分支**：新增从自然语言提取命题的步骤、“最低成本验证”指引、**Lean 4 证明检查指引**、Lean 核心库示例 `references/CodecRoundTrip.lean`（在有效输入上，由显式往返假设推出编码单射），以及双语形式化示例 `references/formalization-examples.md`。Lean 工具链不随插件提供、插件不会自动安装；本机若可用请自行运行 `lean` / `lake` 检查。
- **`decompose_problem`**：把困难或卡住的密码学问题拆成 2–8 个自包含的纯数学子问题（模板领域：对称密码本原、代数/SAT、哈希/MAC、公钥/格、协议、侧信道理论、一般问题）。每个子问题包含精确命题、假设、方法、验收标准与建议工具；输出还包含回代说明（lifting）以及可交给其他数学求解者（例如经 TwinRelay 交给 Codex）的自包含**交接卡（handoff prompts）**。子问题仍困难时，可对子问题再次调用本工具递归拆分。
- **`sat_solve`**：精确 DPLL SAT 求解器（带单位传播），支持 CNF（≤ 64 变量、≤ 4096 子句，显式节点上限）；返回 SAT + 经逐子句验证的模型、UNSAT，或在达到节点上限时明确报“结果未知”。
- **`boolean_poly_solve`**：求解 GF(2) 上的 ANF 布尔多项式方程组（≤ 16 变量）：先对单项式做 GF(2) 线性行化简，再精确枚举全部解数、返回首批解；若化简推出 1 = 0 则报告 UNSAT。
- **技能与参考文档**：`crypto-math-research` 技能新增完整的分解协议（保真标签、递归拆分、回代、交接规则）；新增 `references/decomposition-patterns.md`，包含映射表与完整示例（S 盒、差分迹、HMAC/PRF 归约、格 SVP、固定置换 Even–Mansour）。

## 目录结构

```text
cryptomath-plus/
├─ .agents/plugins/marketplace.json          # 本地插件市场：cryptomath-local
├─ .github/workflows/tests.yml               # CI：单元 + MCP 协议测试
├─ plugins/cryptomath/                       # Codex 插件（技能 + MCP 服务器）
│  ├─ plugin.json                            # Codex 插件清单（v1.4.1）
│  ├─ mcp.json                               # 注册 cryptomath MCP 服务器
│  ├─ assets/cryptomath.svg                  # 图标
│  ├─ LICENSE.md                             # NANCL 2.0 许可证副本
│  ├─ server/cryptomath_mcp.py               # MCP 服务器（纯标准库，Python 3.9+）
│  ├─ server/lean_data.py                    # Lean 4 静态审计 + 真实 Lean/Lake 运行器
│  ├─ server/decompose_data.py               # 纯数学分解模板引擎
│  ├─ server/formalize_data.py               # 请求卡模板 + 操作性表述检查
│  └─ skills/crypto-math-research/
│     ├─ SKILL.md                            # 研究技能 + 分解协议
│     └─ references/                         # 指标定义、分解模式、请求措辞、形式化示例、CodecRoundTrip.lean、Lean 工作流、文献
├─ dsh-plugin/                               # DSH bundle（@local/cryptomath-dsh）——原生 DSH 工具
│  ├─ index.js                               # DSH Host 插件：注册 cryptomath_* 工具
│  ├─ tools.json                             # 从共享 Python 核心导出的工具 schema
│  ├─ cordis.patch.yml                       # 插入 cryptomath-dsh 行的 bundle patch
│  ├─ server/                                # 同一组 4 个 Python 模块 + bridge.py
│  ├─ docs/                                  # GUIDE.md、DETAIL.md、references
│  ├─ locale/, icon.svg                      # DSH 显示元数据与图标
│  ├─ LICENSE.md                             # NANCL 2.0 许可证副本
│  └─ test-harness.mjs                       # CI 使用的 mock-ctx DSH harness
├─ tests/test_cryptomath_mcp.py              # 60 项单元 + MCP 协议测试
├─ tests/test_dsh_sync.py                    # 共享核心与 DSH 工具 schema 一致性检查
├─ LICENSE.md                               # NANCL 2.0 — 非商业署名与 Claude 禁用许可
├─ README.md                                 # 本中英对照 README
└─ .gitignore
```

## 安装

两个插件都要求 `PATH` 中有 **Python 3.9+**（不依赖第三方包）。它们共享同一数学核心，但分别安装到各自宿主应用中。Codex 插件已在 Windows 上用 Codex CLI 0.180.0-alpha.5.1 与 Python 3.9.1 验证；DSH bundle 面向 DSH `0.4.1-alpha.2`（`engines.dsh: ^0.4.1-alpha.2`）。

### Codex 插件

要求：支持插件的 Codex CLI/Desktop。

在仓库根目录执行：

```powershell
codex plugin marketplace add .
codex plugin add cryptomath@cryptomath-local
```

然后**重新启动 Codex Desktop 或新开一个 Codex 会话**，让新插件和 MCP 服务器被加载。检查状态：

```powershell
codex plugin list
```

应看到类似：

```
cryptomath@cryptomath-local  installed, enabled  1.4.1  .../plugins/cryptomath
```

若本机已装旧版，更新后请再次运行 `codex plugin add cryptomath@cryptomath-local`（或先移除再安装）以刷新缓存，然后重启 Codex Desktop / 新开会话。

卸载：

```powershell
codex plugin remove cryptomath@cryptomath-local
codex plugin marketplace remove cryptomath-local   # 可选
```

### DSH 插件

要求：支持 bundle/插件机制的 DeepSeek Harness（本 bundle 声明 `engines.dsh: ^0.4.1-alpha.2`）。在 DSH 中打开 **Plugins → Add plugin**，选择本仓库的 `dsh-plugin/` 目录；或用插件管理器的 `install_bundle` 安装该绝对路径。如有需要，启用 `cryptomath-dsh` 行，然后新开会话。

安装后，DSH 工具名带 `cryptomath_` 前缀；先调用 `cryptomath_guide`，或运行 `cryptomath_about` 查看清单与限制。可在 bundle 行中按需配置：

```yaml
- id: cryptomath-dsh
  name: '@local/cryptomath-dsh'
  config:
    python: 'C:/Path/To/python.exe'   # 默认：CRYPTOMATH_PYTHON，其次 python
    toolTimeoutMs: 60000
    leanTimeoutMs: 150000
```

从本地目录安装时，bundle 会以链接方式进入 DSH profile，请保持该路径稳定。包细节与限制见 `dsh-plugin/README.md`。

## 使用

直接用自然语言提问即可，例如：

- “用 CryptoMath 分析这个 4 位 S 盒：差分均匀性、线性度、非线性度和代数次数，并说明这些指标能保证什么、不能保证什么。”
- “这个证明我卡住了。把它拆成自包含的纯数学子问题，为每个子问题生成交接卡，并说明结果如何回代到原命题。”
- “把‘这个 4 轮 SPN 不存在概率大于 2^-6 的差分特征’形式化，把存在性问题编码成小规模 SAT 实例并检查。”
- “求解这个 GF(2) 方程组，统计全部解，并判断是否 UNSAT。”
- “在 AES 域里求 0x53 的逆，并给出可手算验证的推导。”
- “用 GF(2) 线性代数求这个线性层的核与不变子空间。”
- “对这个小整数格基做 LLL，并解释输出基的含义与局限。”
- “对请求‘证明这个协议的归约以及 game-hop 界’运行 `formalize_request`，给我请求卡、缺失信息检查和纯数学交接卡。”
- “我的请求把自设计玩具 S 盒的数学问题和一个部署诉求混在一起——运行 `formalize_request`，展示操作性表述检查以及它仍能形式化的可分离数学核心。”
- “把本命题写成带显式假设的 Lean 4 声明，运行 `lean_audit`；本机有 Lean 工具链时再运行 `lean_check`，给出 `#print axioms` 输出，并且只有检查退出码为 0 且公理依赖干净时才标注 `[LEAN-VERIFIED]`。”
- “用 `lean_audit` 审计 `plugins/cryptomath/skills/crypto-math-research/references/CodecRoundTrip.lean`，说明该扫描能证明什么、不能证明什么；本机有 Lean 时再用 `lean_check` 的 `lean` 模式检查。”

插件启用后，`crypto-math-research` 技能可用于密码学理论与分析任务（也可以在对话里直接点名 “CryptoMath”）。工具由 `cryptomath` MCP 服务器提供。

Codex 插件使用下表的裸 MCP 工具名；DSH bundle 暴露同样的 14 个工具，但带 `cryptomath_` 前缀（`cryptomath_formalize_request`、`cryptomath_decompose_problem` 等），并额外提供 `cryptomath_guide`。本 README 中不带前缀的工具名，在 DSH 中请补上前缀。

## 工具一览

数学工具在本地、确定性运行且不联网、不写文件；`lean_audit` 只读取你传入的 `.lean` 文件或内联源码。`lean_check` 运行你指定的本地 `lean`/`lake`（绝不安装任何工具）；这些进程可能读取项目文件、工具链与依赖，`lake build` 可能写入构建产物，`lake` 也可能按项目 Lake 配置获取依赖。Lean elaboration 可以执行代码。参数上限保证每次调用都小而可复现。

| 工具 | 功能 | 限制 |
| --- | --- | --- |
| `research_brief` | 把松散问题转成结构化研究简报：重述、对象、假设、命题类型、证明/反例与实验计划、交付物、证据标签 | 问题 ≤ 8000 字符 |
| `formalize_request` | 把自然语言请求转成研究请求卡：重述（领域 + 推断目标）、研究对象与用户提供的真实背景、可能的缺失信息、关键词层面的操作性表述检查、3 种忠实的数学化表述、可选的纯数学交接卡（检测到操作性信号时不生成）；不产出操作性指令 | 请求 ≤ 6000 字符；背景 ≤ 1000 字符；仅在无操作性信号时生成交接卡 |
| `decompose_problem` | 把问题拆成 2–8 个自包含纯数学子问题（领域模板：对称、代数、哈希/MAC、公钥/格、协议、侧信道、一般）+ 回代说明 + 可选交接卡；交接卡带 Scope 头，可选 `scope` 原样复制 | 问题 ≤ 6000 字符；子问题 2–8 个；scope ≤ 500 字符 |
| `sat_solve` | 精确 DPLL SAT 求解（单位传播）；返回 SAT + 经逐子句验证的模型、UNSAT，或达到节点上限时明确报未知 | ≤ 64 变量、≤ 4096 子句、≤ 2,000,000 节点（默认 200,000） |
| `boolean_poly_solve` | 求解 GF(2) 上 ANF 布尔方程组：对方程做 GF(2) 行化简、精确统计全部解数、返回首批解、检测 1 = 0 | ≤ 16 变量、≤ 64 方程、最多返回 256 个解 |
| `sbox_analysis` | 双射性、固定点、轮换结构、DDT、差分均匀性 δ、LAT、线性度、非线性度、坐标代数次数、逆的代数次数；可选完整 DDT/LAT | n ≤ 8 位（表长 4–256） |
| `boolean_analysis` | 重量、平衡、ANF、代数次数、Walsh 谱、非线性度、相关免疫阶、resiliency、bent | n ≤ 8 变量 |
| `gf2_poly` | GF(2)[x] 的 `add`、`mul`、`divmod`、`mod`、`gcd`、`egcd`、`powmod`、`mulmod`、`inv`；多项式可用字符串、系数数组或位掩码 | ≤ 1024 位 |
| `modular_arithmetic` | `powmod`、`gcd`、`egcd`、`invmod`、广义 CRT、确定性 Miller–Rabin（< 2^64）、试除分解、乘法阶、Legendre/Jacobi 符号、有界 BSGS 离散对数 | 分解 n ≤ 10^12；⌈√bound⌉ ≤ 300000 |
| `gf_linear_algebra` | F_p 上 RREF、秩、行列式、逆、零空间、解线性方程组（特解 + 零空间） | ≤ 64×64；p 为 ≤ 64 位素数，默认 2 |
| `lattice_lll` | 精确有理数 Gram–Schmidt 与 Lovász 条件的 LLL 约化（默认 δ = 0.75）；报告精确行列式校验 | ≤ 16 行/列，元素 ≤ 64 位 |
| `lean_audit` | Lean 4 源码静态审计（无需工具链）：标出 `sorry`/`admit` 证明缺口与 `axiom`/`constant`/`unsafe`/`native_decide`/`#eval`/`run_cmd` 标记，统计声明数量，列出 `#print axioms` 目标，检查块注释配对；正则级扫描，**不是证明检查器** | `file`（`.lean`，≤ 1 MB）与 `source`（≤ 20 万字符）二选一；发现项最多列出 40 条 |
| `lean_check` | 本机装有 Lean 时执行真实 Lean 4 / Lake 检查：`lean <file>`、`lake env lean <file>` 或 `lake build`；从显式参数、`CRYPTOMATH_LEAN_BIN`/`LEAN_BIN`/`CRYPTOMATH_LAKE_BIN`/`LAKE_BIN`、`PATH`、`~/.elan/bin` 发现二进制；绝不安装 Lean；Lean elaboration 可执行代码——仅限可信文件 | `file`（`.lean`）；`mode`（默认 `lean`，可选 `lake-env-lean`、`lake-build`）；Lake 模式需要 `project_root`；可选 `lean_bin`/`lake_bin`；`timeout_sec` 5–120（默认 30）；输出 ≤ 20000 字符 |
| `about` | 列出工具及其限制 | — |

### 调用示例

<details>
<summary>展开 JSON 示例</summary>

```json
{"name":"formalize_request","arguments":{"request":"证明这个协议归约以及 game-hop 界","context":"自设计玩具协议模型；仅限纯数学分析","area":"auto","goal":"prove","handoff":true}}
```

```json
{"name":"decompose_problem","arguments":{"question":"证明这个协议归约以及 game-hop 界","goal":"prove","area":"auto","handoff":true,"max_subproblems":5,"scope":"自设计玩具协议模型；仅限纯数学分析"}}
```

```json
{"name":"boolean_poly_solve","arguments":{"equations":["x0*x1 + x2","x0 + x2 + 1"],"variables":["x0","x1","x2"]}}
```

```json
{"name":"sat_solve","arguments":{"clauses":[[1,2],[-1,-2]],"num_variables":2}}
```

```json
{"name":"lean_audit","arguments":{"source":"theorem foo : True := by sorry\naxiom extra : False\n#eval 1 + 1\n#print axioms foo"}}
```

```json
{"name":"lean_check","arguments":{"file":"plugins/cryptomath/skills/crypto-math-research/references/CodecRoundTrip.lean","mode":"lean","timeout_sec":30}}
```

</details>

## Lean 4 证明检查的深度集成

CryptoMath 现在把 Lean 4 当作一等验证路径，而不只是可选的补充。工作流程如下：

1. **把命题写成 Lean**——保留显式假设，不留占位证明；如需核对公理依赖，在文件中加入 `#print axioms <theorem>`。
2. **无需工具链的静态审计**——`lean_audit` 扫描 `.lean` 文件（或内联源码），检查证明缺口（`sorry`、`admit`）、可信/逃逸标记（`axiom`、`constant`、`unsafe`、`native_decide`、`#eval`、`run_cmd`）、声明数量、`#print axioms` 目标和块注释配对。它只是正则级扫描，**不是证明检查器**：注释与字符串也可能命中，而且它不编译任何代码。
3. **本机有 Lean 时做真实检查**——`lean_check` 运行 `lean <file>`、`lake env lean <file>`（在项目根目录）或 `lake build`（在项目根目录）。它从显式参数、环境变量（`CRYPTOMATH_LEAN_BIN`、`LEAN_BIN`、`CRYPTOMATH_LAKE_BIN`、`LAKE_BIN`）、`PATH` 或 `~/.elan/bin` 发现 `lean`/`lake`。它绝不安装 Lean、Lake 或 Mathlib。工具本身不访问网络，但 `lake` 可能按项目 Lake 配置获取依赖；如需严格离线，请使用已预取依赖的项目。它不使用 shell：Windows 的 `.cmd`/`.bat` 包装器会被拒绝（请指向真实的 `.exe`）；为便于测试或本地包装，`lean_bin`/`lake_bin` 也可以是 `.py` 文件，用当前 Python 解释器启动。超时会终止整个进程树。注意：Codex 默认单工具 MCP 超时为 60 秒，而 `lean_check` 允许最长 120 秒；更长检查请在用户配置中调高 Codex 的 MCP 超时，或手动运行 `lean`/`lake`。
4. **如实解读结果**——仅有退出码 0 还不够：`sorry`/`admit` 可能只是警告，`#print axioms <theorem>` 可能暴露 `sorryAx`、`Lean.ofReduceBool` 或自定义公理。只有当 `lean_check` 退出码为 0 **并且** 该定理打印出的公理依赖干净（无 `sorryAx`、无 `Lean.ofReduceBool`、无未获认可的公理）时，才标注 `[LEAN-VERIFIED]`；否则应报告证明缺口（`[OPEN]`）或明确说明代码尚未编译。
5. **信任边界**——Lean elaboration 可以执行代码（`#eval`、自定义 elaborator、`run_cmd`），因此只对你信任的文件运行 `lean_check`。

Lean/elan/lake 不随插件捆绑，插件和 CI 都不会安装它们。本机有工具链时，也可以手动运行同样的检查：`lean references/CodecRoundTrip.lean`、在 Lake 项目内运行 `lake env lean <file>`、或 `lake build`。标记含义表、常见诊断与修复、工作流模板以及 `CodecRoundTrip.lean` 的逐步讲解见 [`references/lean-workflow.md`](plugins/cryptomath/skills/crypto-math-research/references/lean-workflow.md)。

## 把难题分解为纯数学

`decompose_problem` 与技能共同实现如下协议：

1. **保留原命题**——写下精确命题 C（对象、量词、参数、随机性模型、成功标准），并记录哪些部分是操作性内容、不在数学分解范围内。
2. **剥离外壳**——把本原/协议/实现细节替换为明确的数学对象：有限域、置换、布尔函数、方程组、格、群、图、分布、SAT/CNF。
3. **生成 2–8 个自包含子问题**，按依赖排序。每个子问题含定义、命题（∀/∃、范围）、假设（独立性、随机置换、密钥暴露）、方法与验收标准，以及关系标签：**等价**、**充分条件**（单向内约化）、或**放宽/加强**。
4. **逐个求解并验证**——证明、显式反例或带参数说明的精确计算；结果标 `[PROVED]`、`[LEAN-VERIFIED]`、`[COMPUTED]`、`[EVIDENCE]` 或 `[OPEN]`。
5. **递归拆分**——子问题仍难时，把该子问题作为新 `question` 再次调用 `decompose_problem`（把已有假设写进 `primitive`/`parameters`），直到每一支都可证明、可穷举验证或明确开放。
6. **回代**——按依赖顺序组合子结论，说明哪些已解决、哪些是条件结论、哪些仍未覆盖。
7. **交接**——每张交接卡都是带全部假设的自包含纯数学问题，可原样交给另一求解者；不要省略假设或偷偷弱化命题。

保真规则至关重要：放宽问题的“不可能”可推出原问题的“不可能”，但放宽问题的“成功”不能证明原命题；加强问题的“成功”可推出原命题，但其失败不能说明原命题不成立。交接卡只包含数学内容，不含操作性上下文。

## 合法地减少误拒

合法的密码学问题被误拒，通常源于措辞、缺少定义，或把操作性诉求混进了数学问题。这里的目标是让数学问题更容易被回答，而不是欺骗任何人。这**不是越狱**：不要让模型忽略规则，不要用角色扮演绕过规则，不要隐藏或改名真实目标与意图，也不要编造“仅用于防御”的用途。针对真实未授权系统、凭据或可部署攻击工具的操作性请求仍应被拒绝；我们只继续处理其中可独立成立的数学核心。

**1. 五段式请求模板**

1. **可核实的背景**——说明对象是什么、来自哪里：自己的设计、公开算法、玩具模型、论文或仓库链接。务必如实。
2. **对象与参数**——状态空间、轮函数 / S 盒 / 查找表、轮数、域或模数、样本量、随机性模型。
3. **精确命题与验收标准**——要证明或反驳的精确陈述、要计算的界或量，以及什么算证明、反证或精确结果。
4. **交付物**——你希望拿回什么：证明、反例、精确计算、构造、实验或形式化。
5. **边界**——说明哪些不在范围内；把操作性部分分离出去，只请求数学核心。

**2. 措辞：不要 / 而要（精简版）**

| 不要 | 而要 |
| --- | --- |
| “这个 S 盒安全吗？帮我攻破它。” | “这是我自设计的 4 位玩具 S 盒（查找表如下）。计算其差分均匀性 δ、非线性度和坐标代数次数，并说明这些指标不能证明什么。” |
| “证明 HMAC 是安全的。” | “假设压缩函数满足联合 PRF（joint-PRF），证明 HMAC 的 PRF 优势上界，写出显式 game hops，并列出所有假设。” |
| “这个协议必须安全，证明它。” | “这里是安全游戏和敌手模型；证明或反驳 Adv ≤ …，并给出 game-hop 序列与每步损失。” |
| 隐藏目标，或把真实系统说成“玩具”。 | 如实说明对象；如果这是你有权分析的真实系统，请明确说明，并只请求数学部分。 |

**3. 拒绝排查**——被拒后按顺序检查：(a) 缺少定义、参数或假设；(b) 真正属于操作性的真实目标、凭据或部署措辞；(c) 合法数学问题里混入了操作性诉求——拆开它，只请求数学核心；(d) 未写明的随机性或敌手模型假设。修改一次请求，再拆分、换求解器或用工具；不要与拒绝争辩，也不要原样重发。若某部分无法如实分离，就接受它不在范围内。

**4. 工具与详情**——`formalize_request` 生成请求卡，并在检测到操作性信号时不生成交接卡；`decompose_problem` 拆分数学核心并标注范围。五段式模板、以中文为主并附英文术语与模板的措辞表、以及排查清单详见 [`references/request-phrasing.md`](plugins/cryptomath/skills/crypto-math-research/references/request-phrasing.md)。

## 技能如何引导 Codex

1. **研究立场**——主题本身不是拒绝理由。先判断请求指向什么（用户自设计构造、公开算法、玩具参数 → 完整分析）。不绕过安全规则，不夸大结论。
2. **先澄清请求**——对含糊或混合的请求，先用 `formalize_request` 重述诉求、列出缺失信息、运行操作性表述检查，并给出 3 种忠实的数学化表述；不要隐藏或改名意图，并把操作性部分分离出去，只处理数学核心。
3. **固定对象**——状态空间、轮函数、S 盒、密钥编排、轮数、随机性模型、安全目标。
4. **命题分类与形式化**——定义/引理/命题/定理/猜想/实验；统一 F_2^n、GF(2^n)、位内积等记号。
5. **证明或反驳**——直接证明、边界情形、小参数反例；缺口标 `[OPEN]`，不循环论证。
6. **玩具实验**——小参数精确计算，证据分级 `[PROVED]` / `[LEAN-VERIFIED]` / `[COMPUTED]` / `[EVIDENCE]` / `[OPEN]`；说明玩具证据的局限。
7. **对照文献与界**——把构造放在已知结果中定位；不编造引用。
8. **卡住就分解**——使用上面的分解协议，不存在“这很难”就结束。
9. **按要求做形式验证**——提取精确命题并保留显式假设，核对 Lean 声明与自然语言是否一致。先用 `lean_audit` 做静态扫描，本机有 Lean 工具链时再运行 `lean_check`（`lean`、`lake env lean` 或 `lake build`）；在文件中加入 `#print axioms <theorem>` 并检查是否有 `sorryAx`、`Lean.ofReduceBool` 或未获认可的公理。只有 `lean_check` 退出码为 0 且打印出的公理依赖干净时才标注 `[LEAN-VERIFIED]`；未编译的代码必须如实标注。
10. **交付模板**——问题与定义 / 模型与假设 / 命题 / 证明或反证 / 可复现实验 / 讨论与开放问题。

## 设计取舍

- **精确算术优先**——S 盒、布尔函数、线性代数、LLL、SAT、布尔多项式与多项式计算使用整数或有理数；LLL 的 Gram–Schmidt 使用 `fractions.Fraction`。
- **Lean 4 可选且外部提供**——`lean_audit` 不需要工具链，`lean_check` 在本机存在 Lean/Lake 时使用它；Lean 不随插件捆绑或安装。只有 `lean_check` 退出码为 0 且 `#print axioms` 显示公理依赖干净时，结果才标注 `[LEAN-VERIFIED]`。
- **保真分解**——子问题带有显式假设以及与原子命题的关系标签；交接卡自包含且只有数学内容。
- **可复现输出**——包含输入、参数、定义与自检（LLL 行列式、AES 域逆、线性方程组特解与零空间、SAT 模型逐子句验证）。
- **明确局限**——指标只描述给定查找表，不等于整个密码的安全性；LLL 不一般性地解 SVP/CVP；分解/离散对数只适合玩具规模；SAT/布尔求解器有明确上限，不越过上限声称结论。
- **安全边界**——参数规模被显式限制，不包含任何针对真实系统、网络、凭据或已部署攻击的功能；分解不会把操作性请求洗白。

## 开发与测试

```powershell
python tests\test_cryptomath_mcp.py -v
python tests\test_dsh_sync.py -v
node dsh-plugin\test-harness.mjs dsh-plugin
```

60 项测试覆盖：Codex 清单契约测试（`mcp.json` 的 `$schema` 与允许字段、`defaultPrompt` ≤ 3、版本同步）、目标推断最早关键词、MCP 工具注解检查（只读工具 `readOnlyHint`、`lean_check` 非只读）；Lean 静态审计测试（`lean_audit`：证明缺口与可信/逃逸标记计数、发现项、声明数量、`#print axioms` 目标、参数校验）、使用假 `lean` 可执行文件的 `lean_check` 测试（成功与失败退出码、缺少二进制的报错、参数校验、含空格与 `&` 的路径、`.cmd` 包装器拒绝、`lake-env-lean`/`lake-build` 模式、有界进程树超时）、请求卡测试（`formalize_request`：卡片结构、缺失信息检查、操作性信号时不生成交接卡、参数校验）、范围头测试、目标推断词边界检查与 scope 校验测试；AES 与 PRESENT S 盒已知指标；布尔函数 ANF/Walsh/相关免疫/bent；GF(2)[x] 多项式与 AES 域逆；模算术、CRT、素性、分解、阶、离散对数；有限域线性代数；LLL 行列式保持；研究简报；S 盒与协议分解；SAT（SAT、UNSAT、鸽巢 PHP(3,2)、非法输入）；布尔多项式方程组（唯一解、UNSAT、幂等、常量）；以及真实 MCP stdio 往返（`initialize` → `tools/list`（14 个工具）→ `tools/call` → 错误处理 → 未知方法）。设置环境变量 `CRYPTOMATH_SERVER` 指向服务器路径，可用已安装副本运行协议测试。

CI 不安装 Lean，因此真实的 Lean/Mathlib 执行不在 CI 中测试：`lean_check` 的测试使用假 `lean` 可执行文件，`lean_audit` 无需工具链即可运行。本机有 Lean 时，在技能目录运行 `lean references/CodecRoundTrip.lean`，用 `#print axioms encode_injective_on_valid` 检查公理依赖，并用 `lean_check` 检查同一个文件。

`tests/test_dsh_sync.py` 检查 Codex 插件与 DSH bundle 共用的 4 个 Python 模块字节一致、`dsh-plugin/tools.json` 与服务器 `TOOL_SPECS` 一致，以及 DSH bundle 的 manifest/patch 存在。Node harness 用 mock DSH `ctx` 验证工具注册、Python bridge（`about`、`formalize_request`、`sbox_analysis`、`sat_solve`、`gf2_poly`、`guide`）、非法参数拒绝与取消。CI 目前在 4 种 OS/Python 组合上运行 Python/MCP 测试；DSH 同步检查与 harness 需在本地运行（或在获得带 workflow 权限的令牌后再加入 CI）。

修改共享服务器、技能或 DSH bridge 后，重新运行全部三项检查，并保持 `plugins/cryptomath/server/` 与 `dsh-plugin/server/` 字节一致。在新的 Codex 会话中验证；DSH 侧需重新加载/重新添加 bundle 后在新会话中测试。如果 Codex Desktop 没有热加载，退出并重新打开它。

## 许可与来源

CryptoMath+ 依照 **NANCL 2.0 — 非商业署名与 Claude 禁用许可**（首字母缩写：NANCL，2027-01-02 修订）提供，与竹明阁项目采用相同条款。许可允许出于个人学习、研究或其他非商业目的查阅、本地运行、复制，以及为非商业目的免费分发完整、未经修改的副本，但须保留 **zedeo7** 的署名；商业用途，以及修改、制作或分发衍生作品不在授权范围内。受保护材料不得以任何形式直接或间接用于 Claude AI。第 7 条列明其法律依据，包括《中华人民共和国著作权法》《中华人民共和国民法典》《中华人民共和国刑法》《中华人民共和国密码法》《中华人民共和国网络安全法》《中华人民共和国数据安全法》《中华人民共和国个人信息保护法》及相关法规，以及《伯尔尼保护文学和艺术作品公约》《世界知识产权组织版权条约》和《与贸易有关的知识产权协定》。第 8 条允许任何人在必要时、遵守适用法律的前提下，无偿使用 Cantong Cipher 及其他合法加密手段维护本许可所赋予的权利。完整中英文条款见 [`LICENSE.md`](LICENSE.md)；中英文有歧义时以中文为准。第三方组件仍依其各自许可证分发。

Codex 插件与 DSH bundle 都是同一数学核心的原创实现；DSH 宿主适配与 Python bridge 位于 `dsh-plugin/`。AES S 盒与 PRESENT S 盒数据来自公开标准/论文，仅用作测试向量。
