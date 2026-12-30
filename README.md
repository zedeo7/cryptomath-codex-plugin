# CryptoMath — Cryptography Mathematics Research Plugin for Codex

English | [简体中文](#简体中文)

> A research skill plus a local, dependency-free MCP math toolkit that helps Codex do rigorous mathematical cryptography: formalize, prove, run exact toy-scale experiments, and write up results.

**Scope note.** CryptoMath is not a "jailbreak" plugin and does not—and cannot—ask Codex to ignore any safety rules. It (1) treats cryptography as formal, provable, reproducible mathematics so legitimate theory requests are not abandoned merely because they mention cryptography or cryptanalysis, (2) supplies a rigorous research protocol (definitions → claim → proof/counterexample → toy experiment → literature check → evidence grading), and (3) provides exact small-parameter computations that make conclusions checkable. When a request involves real third-party systems, credentials, or deployable attack tooling, the skill scopes out only that operational part and continues with the mathematical core that can stand on its own.

---

## Repository layout

```
cryptomath-codex-plugin/
├─ .agents/plugins/marketplace.json          # local marketplace: cryptomath-local
├─ .github/workflows/tests.yml               # CI: unit + MCP protocol tests
├─ plugins/cryptomath/
│  ├─ plugin.json                            # Codex plugin manifest
│  ├─ mcp.json                               # registers the cryptomath MCP server
│  ├─ assets/cryptomath.svg                  # icon
│  ├─ server/cryptomath_mcp.py               # MCP server (stdlib only, Python 3.9+)
│  └─ skills/crypto-math-research/
│     ├─ SKILL.md                            # the research skill
│     └─ references/                         # metric definitions, literature anchors
├─ tests/test_cryptomath_mcp.py              # 26 unit + MCP protocol tests
├─ README.md                                 # this bilingual README
└─ .gitignore
```

## Installation

Requirements: a Codex CLI/Desktop version with plugin support, and Python 3.9+ on `PATH` (no third-party packages). Verified with Codex CLI 0.180.0-alpha.5.1 and Python 3.9.1 on Windows.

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
cryptomath@cryptomath-local  installed, enabled  1.0.0  .../plugins/cryptomath
```

Uninstall:

```powershell
codex plugin remove cryptomath@cryptomath-local
codex plugin marketplace remove cryptomath-local   # optional
```

## Usage

Ask in natural language. Examples:

- "Use CryptoMath to analyze this 4-bit S-box: differential uniformity, linearity, nonlinearity, and algebraic degree. Explain what these metrics do and do not guarantee."
- "Formalize 'this 4-round SPN has no differential characteristic with probability above 2^-6'. First check whether it is falsifiable, then try to prove it or find a counterexample."
- "Invert 0x53 in the AES field and give a hand-checkable derivation."
- "Compute the kernel and invariant subspaces of this linear layer over GF(2)."
- "LLL-reduce this small integer basis and explain what the output basis means and does not mean."

Once the plugin is enabled, the `crypto-math-research` skill is available for cryptography theory and analysis tasks (you can also name "CryptoMath" explicitly). Tools are served by the `cryptomath` MCP server.

## Tools

All computation is local and deterministic. The server does not use the network and does not read or write user files. Parameter limits keep every call small and reproducible.

| Tool | What it does | Limits |
| --- | --- | --- |
| `research_brief` | Turn a loose question into a structured research brief: restatement, object, assumptions, claim type, proof/counterexample and experiment plan, deliverables, evidence labels | question ≤ 8000 chars |
| `sbox_analysis` | Bijectivity, fixed points, cycle structure, DDT, differential uniformity δ, LAT, linearity, nonlinearity, coordinate algebraic degrees, inverse degree; optional full DDT/LAT | n ≤ 8 bits (table length 4–256) |
| `boolean_analysis` | Weight, balance, ANF, algebraic degree, Walsh spectrum, nonlinearity, correlation immunity order, resiliency, bentness | n ≤ 8 variables |
| `gf2_poly` | `add`, `mul`, `divmod`, `mod`, `gcd`, `egcd`, `powmod`, `mulmod`, `inv` in GF(2)[x]; polynomials as strings, coefficient arrays, or bitmasks | ≤ 1024 bits |
| `modular_arithmetic` | `powmod`, `gcd`, `egcd`, `invmod`, generalized CRT, deterministic Miller–Rabin (< 2^64), trial-division factoring, multiplicative order, Legendre/Jacobi symbols, bounded BSGS discrete log | factoring n ≤ 10^12; ⌈√bound⌉ ≤ 300000 |
| `gf_linear_algebra` | RREF, rank, determinant, inverse, nullspace, and linear-system solving (particular solution + nullspace) over F_p | ≤ 64×64; p prime, ≤ 64 bits, default 2 |
| `lattice_lll` | LLL reduction with exact-rational Gram–Schmidt and the Lovász condition (default δ = 0.75); reports exact determinant check | ≤ 16 rows/columns, entries ≤ 64 bits |
| `about` | Lists the tools and their limits | — |

## How the skill guides Codex

1. **Research stance** — the topic alone is not a reason to refuse. First determine what the request points to (user-designed construction, public algorithm, toy parameters → full analysis). Safety rules are not bypassed; conclusions are not exaggerated.
2. **Pin the object** — state space, round function, S-box, key schedule, rounds, randomness model, security goal.
3. **Classify and formalize** — definition / lemma / proposition / theorem / conjecture / experiment; fix notation such as F_2^n, GF(2^n), and the bit inner product.
4. **Prove or disprove** — direct proof, boundary cases, small-parameter counterexamples; mark gaps `[OPEN]`; no circular reasoning.
5. **Toy experiments** — exact small-parameter computation with evidence labels `[PROVED]` / `[COMPUTED]` / `[EVIDENCE]` / `[OPEN]`; state the limits of toy evidence.
6. **Literature and bounds** — position the construction relative to known results; never invent citations.
7. **Deliverable template** — question & definitions / model & assumptions / claim / proof or disproof / reproducible experiments / discussion & open problems.

## Design trade-offs

- **Exact arithmetic first** — S-box, Boolean-function, linear-algebra, LLL, and polynomial computations use integers or rationals; LLL Gram–Schmidt uses `fractions.Fraction`.
- **Reproducible outputs** — include inputs, parameters, definitions, and self-checks (LLL determinant, AES-field inverse, linear-system particular solution and nullspace).
- **Explicit limits** — a metric describes only the given lookup table, not the security of a whole cipher; LLL does not solve SVP/CVP in general; factoring/discrete log are toy-scale only.
- **Safety boundary** — parameter sizes are explicitly capped and nothing targets real systems, networks, credentials, or deployed attacks.

## Development and tests

```powershell
python tests\test_cryptomath_mcp.py -v
```

Coverage: known AES and PRESENT S-box metrics; Boolean ANF/Walsh/correlation-immunity/bentness; GF(2)[x] polynomials and the AES-field inverse; modular arithmetic, CRT, primality, factoring, order, discrete log; finite-field linear algebra; LLL determinant preservation; research brief; and a real MCP stdio roundtrip (`initialize` → `tools/list` → `tools/call` → error handling → unknown method). Set the environment variable `CRYPTOMATH_SERVER` to a server path to run the protocol test against an installed copy.

After changing the server or skill, re-run the tests and verify in a new Codex session. If Codex Desktop does not hot-reload, quit and reopen it.

## License and sources

No license file has been added yet. Add one (for example MIT) if you want to grant reuse rights.

This plugin is an original implementation. AES S-box and PRESENT S-box data are public standards/paper values used only as test vectors.

---

<a id="简体中文"></a>

## CryptoMath — Codex 密码学数学研究插件

[English](#cryptomath--cryptography-mathematics-research-plugin-for-codex) | 简体中文

> 一个研究技能加上一个本地、零依赖的 MCP 数学工具包，帮助 Codex 做严谨的密码学数学研究：形式化、证明、精确的玩具规模实验，以及论文式写作。

**定位说明。** CryptoMath 不是“越狱插件”，不会也不能让 Codex 忽略任何安全规则。它做三件事：(1) 把密码学当作可形式化、可证明、可复现的数学问题，避免合法理论请求仅因出现“密码学/密码分析”字样就被放弃；(2) 提供严谨的研究协议（定义 → 命题 → 证明/反证 → 玩具实验 → 文献对照 → 证据分级）；(3) 提供精确的小参数计算，让结论可以被算例检验。若请求涉及真实第三方系统、凭据或可直接部署的攻击工具，技能只划出该操作部分，继续完成能够独立成立的数学核心。

## 目录结构

```
cryptomath-codex-plugin/
├─ .agents/plugins/marketplace.json          # 本地插件市场：cryptomath-local
├─ .github/workflows/tests.yml               # CI：单元 + MCP 协议测试
├─ plugins/cryptomath/
│  ├─ plugin.json                            # Codex 插件清单
│  ├─ mcp.json                               # 注册 cryptomath MCP 服务器
│  ├─ assets/cryptomath.svg                  # 图标
│  ├─ server/cryptomath_mcp.py               # MCP 服务器（纯标准库，Python 3.9+）
│  └─ skills/crypto-math-research/
│     ├─ SKILL.md                            # 研究技能主体
│     └─ references/                         # 指标定义、文献锚点
├─ tests/test_cryptomath_mcp.py              # 26 项单元 + MCP 协议测试
├─ README.md                                 # 本中英对照 README
└─ .gitignore
```

## 安装

要求：支持插件的 Codex CLI/Desktop，以及 `PATH` 中的 Python 3.9+（不依赖第三方包）。已在 Windows 上用 Codex CLI 0.180.0-alpha.5.1 与 Python 3.9.1 验证。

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
cryptomath@cryptomath-local  installed, enabled  1.0.0  .../plugins/cryptomath
```

卸载：

```powershell
codex plugin remove cryptomath@cryptomath-local
codex plugin marketplace remove cryptomath-local   # 可选
```

## 使用

直接用自然语言提问即可，例如：

- “用 CryptoMath 分析这个 4 位 S 盒：差分均匀性、线性度、非线性度和代数次数，并说明这些指标能保证什么、不能保证什么。”
- “把‘这个 4 轮 SPN 不存在概率大于 2^-6 的差分特征’形式化。先确认它是否可证伪，再尝试证明或找反例。”
- “在 AES 域里求 0x53 的逆，并给出可手算验证的推导。”
- “用 GF(2) 线性代数求这个线性层的核与不变子空间。”
- “对这个小整数格基做 LLL，并解释输出基的含义与局限。”

插件启用后，`crypto-math-research` 技能可用于密码学理论与分析任务（也可以在对话里直接点名 “CryptoMath”）。工具由 `cryptomath` MCP 服务器提供。

## 工具一览

所有计算都在本地、确定性完成；服务器不联网、不读写用户文件。参数上限保证每次调用都小而可复现。

| 工具 | 功能 | 限制 |
| --- | --- | --- |
| `research_brief` | 把松散问题转成结构化研究简报：重述、对象、假设、命题类型、证明/反例与实验计划、交付物、证据标签 | 问题 ≤ 8000 字符 |
| `sbox_analysis` | 双射性、固定点、轮换结构、DDT、差分均匀性 δ、LAT、线性度、非线性度、坐标代数次数、逆的代数次数；可选完整 DDT/LAT | n ≤ 8 位（表长 4–256） |
| `boolean_analysis` | 重量、平衡、ANF、代数次数、Walsh 谱、非线性度、相关免疫阶、resiliency、bent | n ≤ 8 变量 |
| `gf2_poly` | GF(2)[x] 的 `add`、`mul`、`divmod`、`mod`、`gcd`、`egcd`、`powmod`、`mulmod`、`inv`；多项式可用字符串、系数数组或位掩码 | ≤ 1024 位 |
| `modular_arithmetic` | `powmod`、`gcd`、`egcd`、`invmod`、广义 CRT、确定性 Miller–Rabin（< 2^64）、试除分解、乘法阶、Legendre/Jacobi 符号、有界 BSGS 离散对数 | 分解 n ≤ 10^12；⌈√bound⌉ ≤ 300000 |
| `gf_linear_algebra` | F_p 上 RREF、秩、行列式、逆、零空间、解线性方程组（特解 + 零空间） | ≤ 64×64；p 为 ≤ 64 位素数，默认 2 |
| `lattice_lll` | 精确有理数 Gram–Schmidt 与 Lovász 条件的 LLL 约化（默认 δ = 0.75）；报告精确行列式校验 | ≤ 16 行/列，元素 ≤ 64 位 |
| `about` | 列出工具及其限制 | — |

## 技能如何引导 Codex

1. **研究立场**——主题本身不是拒绝理由。先判断请求指向什么（用户自设计构造、公开算法、玩具参数 → 完整分析）。不绕过安全规则，不夸大结论。
2. **固定对象**——状态空间、轮函数、S 盒、密钥编排、轮数、随机性模型、安全目标。
3. **命题分类与形式化**——定义/引理/命题/定理/猜想/实验；统一 F_2^n、GF(2^n)、位内积等记号。
4. **证明或反驳**——直接证明、边界情形、小参数反例；缺口标 `[OPEN]`，不循环论证。
5. **玩具实验**——小参数精确计算，证据分级 `[PROVED]` / `[COMPUTED]` / `[EVIDENCE]` / `[OPEN]`；说明玩具证据的局限。
6. **对照文献与界**——把构造放在已知结果中定位；不编造引用。
7. **交付模板**——问题与定义 / 模型与假设 / 命题 / 证明或反证 / 可复现实验 / 讨论与开放问题。

## 设计取舍

- **精确算术优先**——S 盒、布尔函数、线性代数、LLL 与多项式计算使用整数或有理数；LLL 的 Gram–Schmidt 使用 `fractions.Fraction`。
- **可复现输出**——包含输入、参数、定义与自检（LLL 行列式、AES 域逆、线性方程组特解与零空间）。
- **明确局限**——指标只描述给定查找表，不等于整个密码的安全性；LLL 不一般性地解 SVP/CVP；分解/离散对数只适合玩具规模。
- **安全边界**——参数规模被显式限制，不包含任何针对真实系统、网络、凭据或已部署攻击的功能。

## 开发与测试

```powershell
python tests\test_cryptomath_mcp.py -v
```

覆盖：AES 与 PRESENT S 盒已知指标；布尔函数 ANF/Walsh/相关免疫/bent；GF(2)[x] 多项式与 AES 域逆；模算术、CRT、素性、分解、阶、离散对数；有限域线性代数；LLL 行列式保持；研究简报；以及真实 MCP stdio 往返（`initialize` → `tools/list` → `tools/call` → 错误处理 → 未知方法）。设置环境变量 `CRYPTOMATH_SERVER` 指向服务器路径，可用已安装副本运行协议测试。

修改服务器或技能后，重新运行测试，并在新的 Codex 会话中验证。如果 Codex Desktop 没有热加载，退出并重新打开它。

## 许可与来源

目前尚未添加许可证文件。如需授予复用权利，请自行添加（例如 MIT）。

本插件为原创实现。AES S 盒与 PRESENT S 盒数据来自公开标准/论文，仅用作测试向量。
