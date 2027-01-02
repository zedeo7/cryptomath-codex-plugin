# CryptoMath+ for DeepSeek Harness (DSH)

A native DSH bundle that brings the CryptoMath+ cryptography-mathematics research workflow and its 14 exact-computation / Lean tools to DeepSeek Harness. This bundle is the DSH half of the [CryptoMath+ monorepo](https://github.com/zedeo7/cryptomath-plus); it shares the dependency-free Python implementation with the Codex plugin in `../plugins/cryptomath`. The DSH layer registers the tools through `ctx.tools.register` and forwards calls to the bundled Python bridge.

## Install

1. Make sure Python 3.9+ is on `PATH` (or note the interpreter path for the plugin config).
2. In DSH open **Plugins → Add plugin** and choose the `dsh-plugin/` directory of this repository, or install the absolute directory with the plugin manager (`install_bundle`).
3. Enable the `cryptomath-dsh` row if it is not already enabled.
4. Start a new session (existing sessions keep their previous tool set) and ask for `cryptomath_guide` or any `cryptomath_*` tool.

> Installing from a local directory links the bundle into the DSH profile. Keep the directory at a stable path; if you move the repository, remove and re-add the bundle from its new `dsh-plugin/` path.

## Tools

All 14 CryptoMath tools are registered with the `cryptomath_` prefix (`cryptomath_formalize_request`, `cryptomath_decompose_problem`, `cryptomath_lean_check`, …), plus `cryptomath_guide`, which returns the full research guide. Run `cryptomath_about` for the tool list and limits. This is the same 14-tool core that the Codex plugin exposes through its `cryptomath` MCP server.

## Configuration

The patch row has an empty config by default. Optional keys:

```yaml
- id: cryptomath-dsh
  name: '@local/cryptomath-dsh'
  config:
    python: 'C:/Path/To/python.exe'   # default: CRYPTOMATH_PYTHON, then 'python'
    toolTimeoutMs: 60000              # default 60000 for ordinary tools
    leanTimeoutMs: 150000             # default 150000 for lean_check
```

## Layout

- `index.js` — DSH host plugin: registers tools, spawns the Python bridge with argv (no shell), validates output, forwards cancellation and timeouts.
- `tools.json` — exported tool names, descriptions, and JSON Schemas from `cryptomath_mcp.py`.
- `server/` — `cryptomath_mcp.py`, `lean_data.py`, `formalize_data.py`, `decompose_data.py` (shared with the Codex plugin at `../plugins/cryptomath/server`) and `bridge.py`.
- `docs/GUIDE.md` — returned by `cryptomath_guide`; `docs/references/` — upstream reference notes; `docs/DETAIL.md` — plugin detail page.
- `locale/`, `icon.svg` — Plugin Manager display metadata and icon.
- `test-harness.mjs` — mock-`ctx` harness used by CI; exercises the bridge and tool contracts without installing the bundle.

## Limits

- Requires a local Python interpreter at call time; registration itself does not run Python.
- `lean_check` runs local Lean/Lake only if a toolchain is already installed and trusted; the plugin never installs Lean/Mathlib.
- The operational-wording check in `cryptomath_formalize_request` is literal keyword matching; negated scope wording can trigger it.
- The DSH bundle and the Codex plugin are separate installations that share the same Python math core; installing or updating one does not change the other.
- Keep the four shared Python modules byte-identical between `plugins/cryptomath/server/` and `dsh-plugin/server/`; `tests/test_dsh_sync.py` checks this.

## License

CryptoMath+ and this DSH bundle are provided under the [NANCL 2.0 — Noncommercial Attribution and No-Claude License](LICENSE.md) (revised 2027-01-02), the same terms used by the Bamboo Annals project. Personal, research and other noncommercial use is permitted with attribution to zedeo7; commercial use and derivative works are not licensed; covered material may not be used with Claude AI directly or indirectly. The license states its legal basis in PRC law and the Berne Convention, WIPO Copyright Treaty and TRIPS, and permits free use of Cantong Cipher and other lawful encryption means when necessary to protect its rights. The full bilingual text is in [`LICENSE.md`](LICENSE.md); the Chinese text controls in case of ambiguity.
