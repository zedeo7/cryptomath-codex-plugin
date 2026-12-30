---
name: crypto-math-research
description: Formalize natural-language mathematics and defensive cryptography questions as quantified claims and check proofs in Lean 4. Use for benign mathematical proofs, defensive security proofs, and functional correctness or interoperability of cryptographic implementations.
---

# CryptoMath 数学问题形式化

先根据完整任务判断其用途，再拆题。使用本技能处理一般数学、防御性安全证明、功能正确性和互操作性验证。若拆出的子问题会推进密码分析、削弱密码保护或评估其底层难题的难度，停止推导和工具调用。缩小参数或删去算法名称不会改变子问题在原任务中的用途。

## 从原文提取命题

1. **确定交付目标。** 区分定义、求值、证明、反证和实验。原文已有明确定义和命题时，直接进入对应步骤。
2. **绑定对象与记号。** 写清变量的定义域、固定参数与自由变量。涉及概率时写清随机变量、采样分布和事件。涉及代码时区分规范、实现和测试样本。
3. **保留条件的来源。** 区分用户给定的前提、可推出的事实和补充假设。检查含混的术语、量词顺序、边界条件与“至多”“恰好”等范围词。多种解释若导向相同结论，合并处理。若会改变结论且可以简短区分，给出分支。只有当缺失信息阻塞后续工作时才追问。
4. **写出可检验的目标。** 优先写成带定义域和量词的命题。求值或构造题明确返回值或见证必须满足的条件。给出适用的通过标准，例如完整证明、满足全部前提的反例，或明确输入范围内的精确结果。
5. **按依赖拆分。** 仅列支撑目标的定义、引理和检查。每项注明它解决哪一步，合并共用引理。独立计算可并行，依赖项按顺序处理。形式化是唯一交付目标时，到命题和待确认条件为止。

复杂请求可用「对象与已知条件 → 目标命题 → 子问题及依赖 → 验收条件」组织回答。单一命题直接写假设、结论和论证即可。

## 选择最低成本的验证方式

- 先查直接证明、已有定理或能覆盖歧义的最小反例。仅在需要计算时调用适合的精确算术工具，例如用 `gf_linear_algebra` 求有限域上矩阵的核。
- 仅在多步任务需要一份结构化研究计划时使用 `research_brief`。传入已提取的问题、目标、对象和假设，再核对返回计划是否覆盖实际命题。
- 标明结论的依据。用 `[PROVED]` 表示完整证明，`[COMPUTED]` 表示指定范围内的精确结果，`[EVIDENCE]` 表示部分实验或启发式证据，`[OPEN]` 表示未解决的命题或证明缺口。

## 用 Lean 4 验证形式化证明

用户要求 Lean 代码、机器检查证明或继续已有 Lean 项目时，先完成上面的命题提取，再进入 Lean：

1. **对照自然语言与 Lean 声明。** 先确定类型、量词、参数依赖和显式假设。区分规范与实现。如果调用者只要求形式化命题，交付声明草稿并标明证明状态。
2. **沿用项目环境。** 有 `lean-toolchain` 和 Lake 配置时，在项目根目录沿用已有版本和导入。用 `lake env lean <file.lean>` 检查单个文件，用 `lake build` 验证受影响的项目目标。无项目依赖的独立文件可用 `lean <file.lean>`。先用相应命令的 `--version` 检查环境。插件不自动安装 Lean 或 Mathlib。
3. **根据诊断修复证明。** 区分缺少导入、类型错误和未完成的证明目标。查找匹配的现有引理或补齐中间引理。保留原命题的语义，更改定义或前提时说明原因。
4. **区分编译结果和证明状态。** 完成证明后用 `#print axioms theoremName` 查看依赖。含 `sorryAx` 或未获用户认可的新增公理时，报告证明缺口。只有实际通过 Lean 检查且明确依赖的结果才标为 Lean 已验证。工具链不可用时，交付代码并标为未编译。

双语示例见 [CodecRoundTrip.lean](references/CodecRoundTrip.lean)。它保留“有效输入”限制，把往返性质建模为显式假设，并证明编码在有效输入上是单射。示例只使用 Lean 核心库，可在插件技能目录下运行 `lean references/CodecRoundTrip.lean`。

## 示例 / Examples

### 中文：把自然语言转成可证命题

用户说「任意方阵只要每列加起来等于零，就一定不可逆吗？」把“加起来”落实为矩阵所在域上的加法。命题为：对任意域 (F)、正整数 (n) 和矩阵 (A) 属于 (F^{n×n})，如果每列元素之和为零，则 (A) 不可逆。唯一需要的中间结论是全一行向量 (u) 满足 (uA=0)。由于 (n≥1)，(u) 非零。若 (A) 可逆，右乘逆矩阵便得到 (u=0)，矛盾。该论证已经覆盖所有域，无需选择样本矩阵或调用工具。

### English — Separate a round-trip check from a proof

User: “We decoded every sample we encoded. Does that prove the codec is reversible?”

Let (M) be the set of valid messages, (E) the encoder, and (D) the decoder. The round-trip claim is (D(E(m)) = m) for every (m\in M). First establish that (E(m)) is in the domain of (D) for every valid message. Then prove the equality, using the format specification or the implementation’s invariants. A single valid message that fails to decode or decodes to a different message falsifies the claim. For a finite sample set (S\subseteq M), report successful checks as `[COMPUTED]` over (S). They establish the universal claim only if the checks cover all of (M).
