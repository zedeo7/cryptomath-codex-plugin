# CryptoMath 指标定义与输出解释

本文件固定 `cryptomath` 各工具使用的定义，避免不同文献约定造成的歧义。

## 1. S 盒（`sbox_analysis`）

设 $S:\mathbb{F}_2^n\to\mathbb{F}_2^n$，用查找表 `sbox[x]` 给出，$N=2^n$，$2\le n\le 8$。

- **双射性**：$x\mapsto S(x)$ 是置换，当且仅当输出两两不同。只有双射时才有逆、轮换分解和逆的代数次数。
- **固定点**：$S(x)=x$ 的 $x$。
- **轮换结构**：把置换分解为不交轮换，报告各轮换长度降序。
- **差分分布表（DDT）**：
  $$DDT[a][b]=\#\{x\in\mathbb{F}_2^n:\ S(x)\oplus S(x\oplus a)=b\},\quad a\ne 0.$$
  **差分均匀性** $\delta=\max_{a\ne 0,\,b}DDT[a][b]$。对置换，$\delta\ge 2$；$\delta=2$ 称为 APN（几乎完美非线性）。
- **线性逼近表（LAT）**：
  $$LAT[a][b]=\sum_{x}(-1)^{\langle a,x\rangle\oplus\langle b,S(x)\rangle}.$$
  工具按 FWHT 定义 $W_b(a)$，即行 $a$、列 $b$。**线性度** $\lambda=\max_{a\ne 0,\,b}|LAT[a][b]|$，相关度 $\lambda/N$。
- **非线性度** $NL=(N-\lambda)/2$。
- **代数次数**：把输出坐标 $S_j$ 展开为代数正规形（ANF），其次数即该项中变量个数；S 盒的次数是各坐标次数的最大值。双射时另报告 $S^{-1}$ 各坐标的次数。
- 工具输出解释：$\delta$ 越小、$\lambda$ 越小（$NL$ 越大）越好，但单个 S 盒指标不能决定整个密码的安全性；还需分析轮结构、密钥编排、特征聚集、固定点等。

## 2. 布尔函数（`boolean_analysis`）

真值表约定：`truth_table[i]` 是 $f(i)$ 的比特，$i$ 的第 $j$ 位是变量 $x_j$。

- **重量** $wt(f)=\#\{x:f(x)=1\}$；重量 $2^{n-1}$ 时**平衡**。
- **代数正规形（ANF）**：$f(x)=\bigoplus_{u} a_u \prod_{i:u_i=1}x_i$；次数为系数非零单项式的最大次数。
- **Walsh 谱**：$W[a]=\sum_x (-1)^{f(x)\oplus \langle a,x\rangle}$（包含 $a=0$ 的偏置项）。
- **非线性度** $NL=(2^n-\max_a|W[a]|)/2$。
- **相关免疫阶** $m$：对所有 $1\le wt(a)\le m$ 有 $W[a]=0$ 的最大 $m$。平衡且 $m$ 阶相关免疫称 $m$ 阶 **resilient**。
- **bent**：$n$ 为偶数且所有 $|W[a]|=2^{n/2}$。

## 3. $\mathbb{F}_2[x]$ 多项式（`gf2_poly`）

- 多项式可用字符串（如 `x^3 + x + 1`）、低位到高位的系数数组（如 `[1,1,0,1]`）或整数位掩码（如 `0b1011`）给出；系数都在 $\mathbb{F}_2$。
- 加减都是异或，乘法是进位无关乘法，`divmod` 是欧氏除法的商与余式，`egcd` 返回 $g,s,t$ 使 $sa+tb=g$。
- `inv` 求 $a^{-1}\bmod m$（要求 $\gcd(a,m)=1$）。AES 域取 $m=x^8+x^4+x^3+x+1$（位掩码 `0x11b`）。

## 4. 模算术（`modular_arithmetic`）

- `powmod`: $a^e\bmod m$。`gcd`/`egcd`: 整数最大公因数与 Bézout 系数。`invmod`: 模逆。
- `crt`: 广义中国剩余定理，允许模数不两两互素；不兼容时报告无解。
- `is_prime`: 对 $n<2^{64}$ 使用确定性 Miller-Rabin 基组。
- `factor`: 试除法分解，限制 $n\le 10^{12}$。`order`: 乘法阶，要求 $\gcd(a,m)=1$。
- `legendre`/`jacobi`: 符号 $(a/p)$、$(a/n)$。
- `discrete_log`: 素数模 $p$ 下用 baby-step giant-step 在 $[0,\text{bound})$ 找最小 $x$ 使 $g^x\equiv h\pmod p$，限制 $\lceil\sqrt{\text{bound}}\rceil\le 300000$。仅适合小规模示例与验证。

## 5. 有限域线性代数（`gf_linear_algebra`）

在素域 $\mathbb{F}_p$（默认 $p=2$）上做精确运算：RREF、秩、行列式、逆、零空间、解 $Ax=b$。`solve` 返回一个特解与零空间基，并检测不相容。矩阵元素先模 $p$ 归一化。

## 6. LLL（`lattice_lll`）

对整数格基做 LLL 约化：精确有理数 Gram-Schmidt，size-reduction 条件 $|\mu_{k,j}|\le 1/2$，Lovász 条件
$$\|b_k^*\|^2\ge(\delta-\mu_{k,k-1}^2)\|b_{k-1}^*\|^2.$$
输出与输入张成同一格；方阵时同时输出两边行列式绝对值以作校验。LLL 给出短而近似正交的基，并不一般性地解 SVP/CVP。

## 7. `research_brief`

把问题转成研究计划：问题重述、对象与目标、显式假设、形式化步骤、证明/反例尝试、玩具实验设计、交付物与证据标签。它是写作脚手架，不替代实际推导。
