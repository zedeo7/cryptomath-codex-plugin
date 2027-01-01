# CryptoMath+（DSH 版）

把密码学问题当作可形式化、可证明、可复现的数学问题来处理：先澄清并形式化命题，再选择最低成本的验证方式（证明、反例、小参数精确计算、Lean 4 检查），最后按证据等级交付。

## 提供的工具

全部工具以 `cryptomath_` 为前缀；`cryptomath_guide` 返回完整研究工作流。

| 工具 | 用途 |
| --- | --- |
| `cryptomath_guide` | 读取完整研究指南：何时用哪个工具、证据标签、分解协议、Lean 验证规则 |
| `cryptomath_formalize_request` | 把自然语言请求变成研究请求卡：重述、缺失信息、操作性表述检查、忠实数学化表述与纯数学 Handoff |
| `cryptomath_research_brief` | 生成结构化研究计划 |
| `cryptomath_decompose_problem` | 把难题拆成 2–8 个自包含纯数学子问题并生成 Handoff 卡 |
| `cryptomath_sbox_analysis` | 小 S 盒的精确 DDT、LAT、差分均匀性、非线性度、代数次数 |
| `cryptomath_boolean_analysis` | 布尔函数 ANF、Walsh 谱、非线性度、相关免疫等 |
| `cryptomath_gf2_poly` | GF(2)[x] 多项式算术 |
| `cryptomath_modular_arithmetic` | 初级数论：幂模、gcd、CRT、素性、分解、离散对数等 |
| `cryptomath_gf_linear_algebra` | 有限域上的 RREF、秩、行列式、逆、核与线性方程组 |
| `cryptomath_lattice_lll` | 小维数整数格 LLL 约化 |
| `cryptomath_sat_solve` | CNF 的精确 DPLL 求解 |
| `cryptomath_boolean_poly_solve` | GF(2) 上 ANF 布尔方程组精确求解 |
| `cryptomath_lean_audit` | Lean 4 源码静态审计（sorry/axiom/unsafe 等）；不是证明检查器 |
| `cryptomath_lean_check` | 调用本机 Lean/Lake 做真实检查；从不安装工具链 |
| `cryptomath_about` | 查看工具清单与限制 |

## 使用建议

1. 先调用 `cryptomath_guide`，再按问题选择 `cryptomath_formalize_request` 或 `cryptomath_decompose_problem`。
2. 能用定义、证明或最小反例解决的，不要先做大规模计算；需要精确计算时写明参数与范围。
3. 结论标注 `[PROVED]` / `[LEAN-VERIFIED]` / `[COMPUTED]` / `[EVIDENCE]` / `[OPEN]`。仅当 `lean_check` 退出码为 0 且 `#print axioms` 干净时才标 `[LEAN-VERIFIED]`。
4. 范围说明只写可核实的背景；若请求涉及真实系统、凭据或部署操作，只处理可独立成立的数学核心。

## 依赖与限制

- 需要本机有 Python 3.9+（代码零第三方依赖）。可用 `CRYPTOMATH_PYTHON` 环境变量或插件配置 `python` 指定解释器。
- `lean_check` 需要本机已有 Lean/Lake 工具链；插件不下载、不安装 Lean 或 Mathlib。
- `cryptomath_formalize_request` 的操作性表述检查是字面关键词匹配，否定句里的词也可能触发标记；可用“仅做纯数学/理论研究”等写法避免误报。
- 数学功能与 Codex 插件 v1.4.1 同源，属于 CryptoMath+ 大项目；共享的 Python 核心由 `tests/test_dsh_sync.py` 校验保持一致，DSH 层只负责参数转发与结果显示。
- Windows 下默认命令为 `python`；若系统只有 `py` 或虚拟环境，请在插件配置中改 `python`。

## 示例

```text
cryptomath_sbox_analysis { "sbox": [12,5,6,11,9,0,10,13,3,14,15,8,4,7,1,2] }
cryptomath_sat_solve { "clauses": [[1,2], [-1,-2]], "num_variables": 2 }
cryptomath_formalize_request { "request": "证明这个协议归约与 game-hop 界", "goal": "prove" }
```