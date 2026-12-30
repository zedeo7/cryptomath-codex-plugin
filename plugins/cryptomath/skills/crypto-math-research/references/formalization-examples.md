# 形式化示例 / Formalization Examples

本文件给出中英双语示例，说明如何从自然语言请求中提取可检验的数学命题。它们是对 `SKILL.md`“从原文提取命题”的补充；Lean 4 证明示例见同目录的 `CodecRoundTrip.lean`。

---

## 中文：把自然语言转成可证命题

用户说「任意方阵只要每列加起来等于零，就一定不可逆吗？」

把“加起来”落实为矩阵所在域上的加法。命题为：对任意域 F、正整数 n 和矩阵 A ∈ F^{n×n}，如果每列元素之和为零，则 A 不可逆。

唯一需要的中间结论是：全 1 行向量 u 满足 uA = 0。由于 n ≥ 1，u 非零。若 A 可逆，右乘 A^{-1} 便得到 u = 0，矛盾。

该论证已经覆盖所有域，无需选择样本矩阵或调用工具。

**要点**：先把“加起来”绑定到域结构；再把问题写成带量词的全称命题；最后给出覆盖全称范围的证明，而不是只测若干矩阵。

---

## English — Separate a round-trip check from a proof

User: "We decoded every sample we encoded. Does that prove the codec is reversible?"

Let M be the set of valid messages, E the encoder, and D the decoder. The round-trip claim is D(E(m)) = m for every m ∈ M. First establish that E(m) is in the domain of D for every valid message. Then prove the equality, using the format specification or the implementation's invariants.

A single valid message that fails to decode or decodes to a different message falsifies the claim. For a finite sample set S ⊆ M, report successful checks as `[COMPUTED]` over S. They establish the universal claim only if the checks cover all of M.

**Takeaway**: separate the specification from the test sample; a finite test is not a universal proof unless it exhausts the domain.

---

## Lean 4 example: injectivity from a round-trip hypothesis

`CodecRoundTrip.lean` formalizes the implication behind the English example:

- `valid : Message → Prop` restricts attention to valid messages;
- `encode : Message → Wire`, `decode : Wire → Option Message`;
- the round-trip property is an explicit hypothesis `∀ m, valid m → decode (encode m) = some m`;
- the theorem `encode_injective_on_valid` proves that `encode` is injective on valid messages.

Run it from the skill directory with `lean references/CodecRoundTrip.lean` (Lean core only; no Mathlib needed). Inspect proof dependencies with `#print axioms encode_injective_on_valid`; if `sorryAx` or an unapproved axiom appears, report the proof gap.

---

## 命题提取检查表 / Claim-extraction checklist

- [ ] 交付类型：定义 / 求值 / 证明 / 反证 / 实验？
- [ ] 每个符号的定义域、固定参数与自由变量是否写清？
- [ ] 概率陈述中是否写明随机变量、采样分布与事件？
- [ ] 每个前提的来源（用户给定 / 可推出 / 补充假设）是否标明？
- [ ] 命题是否带量词，并且可证伪（能说出反例长什么样）？
- [ ] 有限样本检验是否被标注为 `[COMPUTED] over S`，而非全称证明？
- [ ] 若使用 Lean：声明是否与自然语言一致？检查是否实际运行、`#print axioms` 是否干净？
