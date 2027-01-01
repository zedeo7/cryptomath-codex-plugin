# -*- coding: utf-8 -*-
"""Pure-math decomposition maps for cryptography research questions.

This module turns a (possibly stuck) cryptography research question into a
structured list of self-contained pure-mathematics subproblems, plus handoff
prompts that can be given to another mathematical solver.  It is deliberately
a *mathematical* planning aid: it does not include operational steps against
real systems, and the handoff cards contain only mathematical statements.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List


DEFAULT_SCOPE_ZH = "仅限纯数学/理论研究；不包含真实系统、凭据或部署操作。"
DEFAULT_SCOPE_EN = (
    "pure-mathematics / theoretical analysis only; "
    "no real-system, credential, or deployment operations are requested."
)


def _item(title: str, statement: str, method: str, check: str, tags: List[str],
          tools: str = "", assumptions: List[str] | None = None,
          lifting: str = "") -> Dict[str, Any]:
    return {
        "title": title,
        "statement": statement,
        "method": method,
        "check": check,
        "tags": tags,
        "tools": tools,
        "assumptions": assumptions or ["所有对象都是有限、精确定义的；涉及随机性时，概率空间在命题中显式说明。"],
        "lifting": lifting,
    }


GOALS = {
    "formalize": "形式化与定义",
    "prove": "证明",
    "disprove": "反驳（给出反例或证明不可能）",
    "compute": "精确计算",
    "construct": "构造并验证",
    "bound": "证明上界或下界",
    "explore": "探索、建模并给出证据分级",
}


def _foundation(pack: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [
        _item(
            "形式化对象、量词与假设",
            "以模型“%s”为起点，逐项固定定义、定义域、参数范围、随机性来源与量词，把原问题重述为一个精确的数学命题 C（全称命题、存在命题或待计算量）。显式列出 C 成立所依赖的全部假设，使 C 脱离原上下文仍可独立判定。" % pack["model"],
            "列出符号表；写出 C 的公式；区分定义、假设与结论；检查 C 是否可证伪（是否存在可设想的反例或反证证书）。",
            "得到一段无歧义、可独立阅读的命题陈述；每个符号有定义，每个量词有范围。",
            ["定义", "formalize", "模型", "假设", "形式化", "命题", "statement"],
        ),
        _item(
            "最小非平凡实例与精确计算",
            "取仍能体现原问题结构的最小参数实例（例如 n = 4 位、2 轮、小素数、2–3 维格、小状态空间），用穷举或 cryptomath 工具给出精确答案；记录输入、参数与输出，并判断该结果支持、反驳还是仅例示一般命题。",
            "先做最小实例，再逐步增大参数寻找规律或反例；使用整数/有理数/有限域的精确算术，不用浮点近似替代精确计数。",
            "可复现的输入与输出记录；明确写出该实例能推出什么、不能推出什么。",
            ["实验", "toy", "计算", "compute", "实例", "example", "counterexample", "反例"],
        ),
    ]


PACKS: Dict[str, Dict[str, Any]] = {}

PACKS["symmetric"] = {
    "label": "对称密码本原 / S 盒 / 轮函数",
    "model": "有限集合上的函数或置换 f: F_2^n -> F_2^n（以及由轮函数复合得到的迭代映射）；差分与线性行为分别用差分分布表计数和 Walsh 和来刻画。",
    "keywords": ["sbox", "s-box", "s 盒", "s盒", "差分", "differential", "线性", "linear", "非线性", "nonlinear",
                 "代数次数", "algebraic degree", "置换", "permutation", "轮", "round", "spn", "feistel",
                 "分组", "block cipher", "密码算法", "cipher", "aes", "present", "轨迹", "trail", "特征", "characteristic"],
    "lifting": "把各子问题的结论组合成关于 f（或 r 轮复合）的命题：例如“δ(f)=4 且最大值在 (a,b) 取得”，或“在明确独立性假设下，任意 r 轮迹的权重至少为 w”。不要把单轮/小参数结论直接外推到全尺寸密码。",
    "items": [
        _item(
            "函数/置换、双射性与基本不变量",
            "把密码本原抽象为函数 f: F_2^n -> F_2^n（或给定轮函数族）。判定 f 是否为双射并给出证明或反例；计算其不动点、轮换分解与坐标函数的代数正规形。n <= 8 时可穷举验证；n 更大时需给出结构性理由或明确标为未证。",
            "检查输出是否两两不同；用 sbox_analysis 计算基本不变量；证明双射时给出逆映射或给出反例。",
            "双射性有证明或反例；不动点、轮换、代数次数等数值与定义一致。",
            ["双射", "bijective", "permutation", "置换", "sbox", "s-box", "s 盒", "s盒", "固定点", "fixed", "轮换", "cycle", "逆", "inverse"],
            "sbox_analysis, boolean_analysis",
            lifting="得到 f 的基本有限对象描述，供后续差分/线性/代数子问题引用。",
        ),
        _item(
            "差分均匀性与差分分布表（DDT）",
            "对 f: F_2^n -> F_2^n 计算 δ(f) = max_{a≠0, b} #{x : f(x) ⊕ f(x⊕a) = b}。证明 δ(f) <= δ_0（给出结构论证）或给出达到最大值的 (a,b) 及对应计数。若 f 是多轮构造，把“不存在概率大于 p 的差分特征”化为关于轮状态差分的计数或约束满足问题，并写明单轮概率如何相乘、需要什么独立性假设。",
            "用 sbox_analysis 精确计算单盒 DDT；多轮时构造以 DDT 为权重的状态转移图，用动态规划、分支限界或 SAT 编码判定迹的存在性。",
            "δ 值、达到最大值的 (a,b) 与 DDT 定义一致；多轮概率结论必须说明是否依赖马尔可夫/独立轮密钥假设。",
            ["差分", "differential", "ddt", "δ", "delta", "均匀", "uniformity", "特征", "characteristic", "trail", "迹"],
            "sbox_analysis, gf_linear_algebra",
            lifting="把单轮 DDT 结论提升为多轮迹的权重界时，必须另行证明（或作为显式假设）独立性与马尔可夫性质；否则只能得到启发式估计。",
        ),
        _item(
            "线性逼近表（LAT）、Walsh 谱与非线性度",
            "计算 λ(f) = max_{a≠0, b} |Σ_x (-1)^{⟨a,x⟩ ⊕ ⟨b,f(x)⟩}| 与 NL(f) = (2^n - λ(f))/2。证明该值，或给出严格上/下界；对多轮构造，写出线性迹的概率乘积并指出所需的分组密码独立性（马尔可夫）假设。",
            "用 sbox_analysis 或 boolean_analysis 的 Walsh 谱精确计算；多轮时用 LAT 权重做动态规划或 MILP/SAT。",
            "λ 与 NL 的数值与定义一致；给出达到最大值的 (a,b)；多轮结论注明假设。",
            ["线性", "linear", "lat", "walsh", "非线性度", "nonlinearity", "逼近", "approximation", "相关", "correlation"],
            "sbox_analysis, boolean_analysis",
            lifting="同差分情形：从单轮 LAT 到多轮迹需要显式假设；把“未找到好线性逼近”与“不存在好线性逼近”区分开。",
        ),
        _item(
            "代数次数、ANF 与布尔方程组",
            "把 f 的每个输出比特（若 f 双射，也包括 f^{-1} 的每个输出比特）写成 GF(2) 上变量 x_1,…,x_n 的代数正规形（ANF），确定其次数。对完整轮函数写出布尔方程组；问该方程组是否可满足、解数是多少、能否降次或消元。",
            "用 boolean_analysis 求 ANF 与次数；把轮函数代入得方程组，用 boolean_poly_solve 在 n <= 16 的实例上精确求解，或用 sat_solve 判定可满足性。",
            "ANF 与次数可核实；方程组归约正确（变量对应、异或与与的编码无误）；求解结果与穷举一致。",
            ["代数", "algebraic", "anf", "次数", "degree", "方程", "equation", "布尔", "boolean", "系统", "system"],
            "boolean_analysis, boolean_poly_solve, sat_solve",
            lifting="代数次数的上界只给出表达复杂度，不等于密码安全；方程组解数/求解复杂度结论要注明是在何种规模与模型下得到的。",
        ),
        _item(
            "多轮迹的存在性与权重下界（动态规划 / SAT）",
            "将一轮作用在差分或掩码上的关系写成有限状态转移 R ⊆ S×S（权重取自 DDT/LAT）。判定：是否存在 r 轮、总权重 <= w 的迹（等价于概率 >= p）？用动态规划、分支限界或 SAT/ILP 编码证明其存在或不存在；同时检查特征聚集（clustering）与密钥依赖是否破坏“单轮概率相乘”的论证。",
            "显式写出状态集合、转移关系与权重；小规模时用 sat_solve 编码“存在满足上界的迹”；给出 UNSAT 时说明编码完备。",
            "存在性：给出具体迹及其逐轮权重；不存在性：给出覆盖全部迹的完备编码或穷尽论证；最后检查聚集与密钥依赖。",
            ["迹", "trail", "特征", "characteristic", "轮", "round", "聚类", "cluster", "密钥", "key", "概率", "probability", "界", "bound"],
            "sat_solve, gf_linear_algebra",
            lifting="“不存在低权重迹”是密码强度的一个必要条件而非充分条件；它不能单独推出抵抗所有区分器。",
        ),
    ],
}

PACKS["algebra"] = {
    "label": "代数密码分析 / 布尔方程 / SAT 约束",
    "model": "GF(2) 上的多变量布尔多项式方程组 F_1(x)=…=F_m(x)=0（ANF 形式），或等价的 CNF/SAT 约束系统；状态 x 属于有限集合 {0,1}^n。",
    "keywords": ["代数", "algebraic", "方程", "equation", "sat", "cnf", "milp", "约束", "constraint",
                 "布尔", "boolean", "anf", "mql", "quadratic", "二次", "系统", "system", "计数", "count",
                 "可满足", "satisf", "solution", "解"],
    "lifting": "把“方程组可满足/不可满足/解数”等结论翻译回关于原构造的命题时，要说明变量编码与轮函数展开是否一一对应；SAT/代数攻击的失败不等于构造安全。",
    "items": [
        _item(
            "GF(2) 多项式方程组与解数",
            "把目标性质编码为 GF(2) 上 ANF 方程组 F_1(x)=0,…,F_m(x)=0，变量 x∈{0,1}^n。判定可满足性、精确计算解数，或给出不可满足性证书；在玩具规模上可进一步计算消元/线性化结果并比较。",
            "把每个方程写成单项式异或（'+'）与乘积（'*'），利用 x^2=x 化简；用 boolean_poly_solve 计算全部解或确认无解；记录变量与比特的对应。",
            "编码与解码正确；解数、首个解、无解结论与穷举或线性代数一致。",
            ["方程", "equation", "系统", "system", "anf", "布尔", "boolean", "代数", "algebraic", "解", "solution", "可满足", "satisf"],
            "boolean_poly_solve, gf_linear_algebra",
            lifting="把方程组的解数与求解难度翻译回原命题；注意代数次数、变量数与方程数并不直接给出安全界。",
        ),
        _item(
            "CNF / SAT 编码与不可满足性证书",
            "为目标性质构造显式的 CNF：列出变量含义、子句集合与编码规则（如 Tseitin 变换），并判定可满足性；若可满足，给出满足赋值；若不可满足，给出完备的搜索/消解说明。",
            "先在小实例上验证编码与穷举一致，再用 sat_solve 求解；对 UNSAT 结果检查是否因编码遗漏/对称性导致。",
            "子句与原始约束逻辑等价；求解结果可验证（满足赋值逐条检验，UNSAT 覆盖全部变量赋值）。",
            ["sat", "cnf", "milp", "约束", "constraint", "编码", "encode", "clause", "子句"],
            "sat_solve, boolean_poly_solve",
            lifting="SAT 编码的规模与难度是密码分析的一部分；小实例 UNSAT 不能直接推出大参数情形的下界。",
        ),
        _item(
            "计数、期望与概率引理",
            "把“随机密钥/明文/置换下该事件发生的概率”写成有限集合上的计数比：P = # {满足条件的对象} / # {全部对象}。精确计算分子分母，或给出严格上下界，并明确随机变量的独立性假设。",
            "确定均匀分布的对象与样本空间；把事件写成方程组或组合条件；在玩具规模上用穷举计数，再尝试解析求和。",
            "概率归一、样本空间清楚、期望/方差推导（如有）每步有依据；不把启发式当成证明。",
            ["概率", "probability", "计数", "count", "期望", "expectation", "随机", "random", "概率引理", "lemma"],
            "boolean_poly_solve, sbox_analysis",
            lifting="把概率结论代回安全优势或区分优势时，要明确上界方向、失败概率与重复查询的合并方式。",
        ),
        _item(
            "GF(2) 线性化、秩与转移矩阵",
            "在适当条件下（如忽略非线性项或只考虑线性近似）把系统化为 GF(2) 上的线性方程组或有限状态转移矩阵；计算秩、核、特征结构与转移概率，并明确该线性化证明的是什么、丢失了什么。",
            "用 gf_linear_algebra 做 RREF/核/解方程；比较线性化结论与原始非线性问题（给出反例或证明适用范围）。",
            "线性系统正确对应到原约束的某个放松或特例；结论范围写明。",
            ["线性", "linear", "秩", "rank", "核", "kernel", "矩阵", "matrix", "转移", "transition"],
            "gf_linear_algebra",
            lifting="线性化/线性近似结论只有在明确“放松方向”时才能使用：放松得到的不可能性可推出原问题的不可能性，反之不成立。",
        ),
    ],
}

PACKS["hash_mac"] = {
    "label": "哈希 / HMAC / PRF-PRP 归约",
    "model": "有限状态集合上的函数 F: S -> S（压缩函数或轮函数）及其迭代；安全声明通常写成游戏优势 Adv(A) 或碰撞/原像事件概率。",
    "keywords": ["hash", "哈希", "散列", "碰撞", "collision", "原像", "preimage", "hmac", "mac", "prf", "prp",
                 "伪随机", "pseudorandom", "压缩函数", "compression", "sponge", "海绵", "merkle", "随机预言", "random oracle"],
    "lifting": "把压缩函数/迭代性质提升为 PRF/PRP/MAC 结论需要完整游戏归约：明确假设（如联合 PRF、独立子密钥、理想置换）与损失项，不能只靠“看起来随机”。",
    "items": [
        _item(
            "压缩函数：碰撞、原像与解计数",
            "把压缩函数写成显式有限函数 F: S -> S。定义碰撞事件 F(x)=F(y)（x≠y）与原像事件 F(x)=h；在缩减状态上精确计算解数/概率，并分析其代数次数、固定点或结构性质。",
            "在小状态上用穷举或 boolean_poly_solve 求精确计数；区分“存在碰撞”与“随机函数碰撞概率的期望”。",
            "函数定义域与计数区域清楚；碰撞/原像计数可复核；给出是否随机构造的对照（如随机函数上界）。",
            ["碰撞", "collision", "原像", "preimage", "压缩函数", "compression", "hash", "哈希", "计数", "count"],
            "boolean_poly_solve, boolean_analysis",
            lifting="压缩函数的碰撞/原像结论不自动等于迭代哈希的安全性；需单独分析迭代结构与长度扩展。",
        ),
        _item(
            "迭代映射的有限状态图分析",
            "将迭代 H_{i+1} = F(H_i, M_i) 视为有限状态集合上的映射，计算轨道、环/rho 结构或不动点；说明该模型对应真实迭代的哪些性质、忽略了哪些（如消息块如何选择）。",
            "在玩具状态空间上枚举或构造，给出周期、环长分布；与随机映射/随机置换模型对照。",
            "状态空间大小、转移规则、迭代次数明确；结论只针对该有限模型。",
            ["迭代", "iterate", "sponge", "海绵", "merkle", "状态", "state", "轨道", "orbit", "环", "cycle"],
            "sbox_analysis, modular_arithmetic",
            lifting="有限状态迭代结论提升到全尺寸时，只能作为证据或反例来源，不构成安全证明。",
        ),
        _item(
            "PRF / PRP 游戏归约（混合论证）",
            "定义安全游戏（oracle 接口、敌手能力、获胜事件与优势）。用混合序列（game hops）把真实构造替换为理想对象：每一步写出事件差异与优势界，并列出所依赖的联合假设（例如多个密钥派生函数在同一主密钥下的联合 PRF 性）。",
            "写出 G_0,…,G_k 与优势望远镜求和；对每个 hop 给出归约或假设；显式注明密钥暴露情形下结论是否仍成立。",
            "每个 hop 的损失项明确；假设强于或弱于标准假设要说明；不把“类似 PRF”当作已证。",
            ["prf", "prp", "hmac", "mac", "归约", "reduction", "证明", "proof", "混合", "hybrid", "游戏", "game"],
            "research_brief",
            lifting="归约结论的强度取决于假设：如果只假设各派生函数单独是 PRF，要给出反例说明为何不足；如果联合假设更强，要在结论中如实写出。",
        ),
        _item(
            "联合伪随机性与子密钥派生",
            "把若干子密钥写成主密钥的确定性函数 K_i = f_i(K)。问：在“每个 f_i 单独是 PRF”之外，需要什么额外条件才能保证向量 (f_1(K),…,f_t(K)) 与独立均匀随机值不可区分？尝试构造反例（如截断/线性组合）或证明充分条件。",
            "从最简单的反例出发：同一函数截断、f_2(K)=f_1(K)⊕常量、f_i 之间线性相关；再尝试对联合 PRF 假设做游戏归约。",
            "反例满足“单独 PRF”但违反联合结论，或证明中显式使用联合假设；两种情形都能判定。",
            ["联合", "joint", "子密钥", "subkey", "派生", "derive", "独立", "independent", "截断", "truncat"],
            "research_brief, boolean_analysis",
            lifting="联合 PRF 假设直接支撑多子密钥归约；如果无法证明它，就把依赖它的安全结论降级为条件定理。",
        ),
    ],
}

PACKS["public_key"] = {
    "label": "公钥密码 / 数论 / 格",
    "model": "一个有限生成群、环、有限域或整数格 L ⊂ Z^n；安全声明归约到该结构上的搜索问题（离散对数、因子分解、SVP/CVP 等）。",
    "keywords": ["lattice", "格", "svp", "cvp", "lll", "rsa", "离散对数", "discrete log", "factor", "分解",
                 "elliptic", "椭圆", "ecc", "diffie", "群", "group", "环", "field", "有限域", "modular", "模",
                 "number theory", "数论", "公钥", "public key"],
    "lifting": "把搜索问题的精确解/下界与安全归约对接：说明时间、查询、优势的换算，以及玩具参数结论为何不能直接外推到密码参数。",
    "items": [
        _item(
            "代数结构与困难问题形式化",
            "明确底层结构（群 G、环、有限域 F_q 或格 L）与困难搜索问题：例如给定 g,h 求 x 使 g^x=h；给定格基求非零最短向量（SVP）或最近向量（CVP）。写出量词、范数、参数范围与成功条件。",
            "写出运算表/群阶/格维数等对象参数；区分判定问题与搜索问题；明确敌手可见的信息。",
            "问题陈述自包含；困难问题的实例生成方式与求解目标明确。",
            ["群", "group", "环", "field", "有限域", "离散对数", "discrete log", "factor", "分解"],
            "modular_arithmetic, gf2_poly",
            lifting="困难问题成功求解概率是与安全归约对接时的核心指标，必须显式保留。",
        ),
        _item(
            "玩具参数下的精确求解与验证",
            "在能穷举或精确求解的最小参数上求解该问题（小素数 BSGS、试除分解、小维度 LLL），记录解与验证步骤；再与通用界（如生日、Gaussian heuristic）比较，判断实例是否处于“安全参数”区。",
            "使用 modular_arithmetic 的 discrete_log/factor/order 与 lattice_lll；对每个解做回代验证。",
            "解满足原方程/格关系；参数规模与算法复杂度匹配；明确这只是玩具实例。",
            ["离散对数", "discrete log", "factor", "分解", "lll", "svp", "cvp", "格", "lattice", "玩具", "toy"],
            "modular_arithmetic, lattice_lll",
            lifting="玩具实例的求解难度与密码参数下的难度没有直接可比性；不能据此外推安全性。",
        ),
        _item(
            "安全归约与紧致性",
            "给定原安全游戏，构造从困难问题到该游戏的归约：描述模拟、嵌入挑战实例、回答敌手查询；计算成功概率与运行时间，并指出紧致性损失与所需假设。",
            "写出归约步骤与概率计算；检查模拟是否完美或统计接近；寻找假设过强或显然不可归约之处。",
            "归约的时间与优势界可验证；不把猜想性的困难性当作定理。",
            ["归约", "reduction", "安全证明", "security proof", "困难", "hardness", "假设", "assumption"],
            "research_brief",
            lifting="归约的强弱决定结论：只有给出完整归约与损失项，才能声称该假设下安全。",
        ),
        _item(
            "参数与通用界的合理性检查",
            "列出参数（维数、域大小、密钥位数、密度等），对照已知通用攻击/界的渐近或具体复杂度，检查参数是否落入空白区；明确哪些界是启发的、哪些是严格证明的。",
            "推导参数数量级；用精确算术检查小规模数值；区分严格界、已知最优攻击与启发式估计。",
            "每个数值/渐近结论有来源或推导；没有把启发式当作下界。",
            ["参数", "parameter", "界", "bound", "密度", "density", "复杂度", "complexity", "启发式", "heuristic"],
            "modular_arithmetic, lattice_lll",
            lifting="参数检查只能说明某个已知界是否适用，不构成新的安全证明。",
        ),
    ],
}

PACKS["protocol"] = {
    "label": "安全协议 / 安全证明 / 归约游戏",
    "model": "交互式概率系统：诚实方、敌手 A、环境/挑战者之间的多轮消息交换；安全性用优势 Adv(A) = |Pr[win] - 基准概率| 或可忽略函数来表述。",
    "keywords": ["协议", "protocol", "security proof", "安全证明", "归约", "reduction", "game", "博弈",
                 "不可区分", "indistinguish", "zero-knowledge", "zero knowledge", "零知识", "signature", "签名",
                 "commitment", "承诺", "oblivious", "安全模型", "安全目标", "advantage", "优势"],
    "lifting": "由游戏/归约结论回到协议安全时，要检查所有 hop 的损失、查询界与终止条件；概率求和不能漏项。",
    "items": [
        _item(
            "安全游戏与敌手能力的形式化",
            "定义完整安全游戏：参与者、预言机接口、敌手可发起的查询类型与次数、挑战生成、获胜事件、优势定义与基准。区分信息论安全与计算安全。",
            "写出伪代码或数学定义；明确随机性与密钥生成；列出敌手未获授权的能力作为边界。",
            "游戏定义无歧义；获胜事件可判定；优势归一正确。",
            ["安全游戏", "game", "博弈", "安全模型", "security model", "敌手", "adversary", "优势", "advantage"],
            "research_brief",
            lifting="安全游戏是全部后续证明的目标对象；不允许在归约中悄悄改变敌手能力。",
        ),
        _item(
            "游戏跳跃（game hops）与优势望远镜",
            "写出 G_0,…,G_k 的序列，用望远镜恒等式把 Adv 拆成各 hop 差异之和；对每个 hop 写出改变的分布/事件，并用归约、统计距离、并集界等论证其可忽略性。",
            "逐 hop 写清“改变了什么、为什么难以察觉”；核对概率界与查询次数。",
            "每个 hop 的界正确；损失项显式；没有跨 hop 重复计算或漏算。",
            ["混合", "hybrid", "跳跃", "hop", "游戏", "game", "概率", "probability", "并集界", "union bound"],
            "research_brief",
            lifting="跳跃总损失决定定理的紧致性，必须完整保留在最终陈述中。",
        ),
        _item(
            "归约构造与紧致性",
            "从假设的困难问题/理想原语出发构造归约算法 B，使其调用区分器 A 并模拟 A 的视野；计算 B 的运行时间、查询数与成功概率，指出最优紧致性损失。",
            "写出模拟器伪代码；检查视图是否完美/统计接近；寻找不成立的隐含假设（如独立随机性、密钥暴露）。",
            "归约完整可模拟；概率计算可复核；若仅为条件定理，要写明条件。",
            ["归约", "reduction", "证明", "proof", "模拟", "simulat", "紧致", "tight", "假设", "assumption"],
            "research_brief",
            lifting="把归约结论与协议安全性连接起来，需要核对协议调用与归约查询的一一对应关系。",
        ),
        _item(
            "有限模型验证与边界情形",
            "在小群/小域/小状态空间上实例化协议或关键引理，精确穷举计数并验证概率公式；同时检查边界情形（0 次查询、重复挑战、空消息、全零密钥）。",
            "用精确数学工具计算小实例概率；与解析公式比较；记录反例或一致证据。",
            "穷举结果与解析结果一致，或明确差异来源；边界情形逐一检查。",
            ["小实例", "toy", "有限", "finite", "验证", "verify", "边界", "boundary"],
            "modular_arithmetic, gf_linear_algebra",
            lifting="小实例验证只支持公式/编码的正确性，不替代渐近安全证明。",
        ),
    ],
}

PACKS["side_channel"] = {
    "label": "侧信道 / 故障 / 统计泄漏（仅理论与仿真）",
    "model": "联合概率分布 (K, X, L)：密钥/状态/随机数、输入与泄漏随机变量；安全优势表示为分布（如总变差距离）或统计量（相关性、互信息）的函数。",
    "keywords": ["side-channel", "side channel", "侧信道", "功耗", "power", "timing", "时序", "fault", "故障",
                 "leakage", "泄漏", "泄露", "correlation", "相关", "mutual information", "互信息", "statistical", "统计"],
    "lifting": "由泄漏模型/统计量结论回到“实现安全性”时，需要现实的泄漏假设与样本复杂度；纯理论结论不能直接声称某设备安全。",
    "items": [
        _item(
            "联合分布与泄漏模型的形式化",
            "定义随机变量（密钥 K、输入 X、内部状态 S、泄漏 L）及其联合分布；明确观测者可见什么、采样与噪声假设。只做理论/仿真层面的定义，不涉及真实设备的操作步骤。",
            "写出概率模型或小规模联合分布表；区分无噪声与有噪声情形。",
            "分布归一；条件独立假设显式；观测集合清楚。",
            ["泄漏", "leakage", "分布", "distribution", "模型", "model", "噪声", "noise"],
            "research_brief",
            lifting="明确模型是全部统计结论的前提；更换泄漏模型后结论可能失效。",
        ),
        _item(
            "统计距离、相关性与区分优势",
            "把区分问题写成两个分布 P,Q 的假设检验；用总变差距离、相关系数或互信息表达优势，推导它们之间的关系（含不等式方向），并在小联合分布上精确计算。",
            "写出优势定义；用精确有理数计算小表；验证不等式方向与界。",
            "公式与定义一致；不等号方向正确；小表计算可复核。",
            ["相关", "correlation", "互信息", "mutual information", "tvs", "总变差", "优势", "advantage", "区分", "distinguish"],
            "modular_arithmetic",
            lifting="统计优势与实际样本量、噪声水平的关系要另行推导；不能只报一个相关系数就宣称安全或不安全。",
        ),
        _item(
            "样本复杂度与集中界",
            "给定噪声/泄漏分布与目标成功概率，推导所需样本数（或给出上下界）；说明所用的集中不等式与独立同分布假设。",
            "建立估计量；写出偏差-方差或假设检验界；检查常数与失败概率。",
            "界的推导每步可追溯；假设（独立性、有界噪声）写明。",
            ["样本", "sample", "复杂度", "complexity", "集中", "concentration", "概率", "probability"],
            "modular_arithmetic",
            lifting="样本复杂度界只在所述分布假设下成立。",
        ),
        _item(
            "对策（掩码/随机化）的理论分析",
            "在明确泄漏模型下，形式化随机化/掩码对策，并证明（或在玩具模型上验证）其泄漏分布与秘密的独立性；检查高阶泄漏、毛刺或组合效应是否破坏论证。",
            "先做无噪声、一阶模型，再逐步放宽；明确证明或反例。",
            "假设层次清楚；结论标明适用于几阶/何种噪声模型。",
            ["掩码", "masking", "随机化", "randomiz", "对策", "countermeasure", "高阶", "higher-order"],
            "research_brief",
            lifting="模型级独立性不是物理安全证明；只能作为设计理论依据。",
        ),
    ],
}

PACKS["general"] = {
    "label": "一般纯数学化归",
    "model": "将该问题视为某个有限或代数结构上的精确命题；优先寻找可判定的形式（有限域、群、图、格、逻辑公式、概率空间）。",
    "keywords": [],
    "lifting": "最终只接受能一步步回到原命题的结论；任何加强/放宽假设都要在结论中明说。",
    "items": [
        _item(
            "改写为可证伪的数学命题",
            "识别问题中的对象与量词，把目标改写为“对所有…”或“存在…”的精确命题；说明什么结果会反驳它（反例、反证或精确计算的相反数值）。",
            "列出变量、定义域、量词顺序；检查命题是否可判定或至少可证伪。",
            "命题无歧义；反例条件明确。",
            ["命题", "statement", "证明", "prove", "反例", "counterexample", "量词", "quantifier"],
            "research_brief",
        ),
        _item(
            "小规模穷举与反例搜索",
            "选择最小的非平凡参数，穷举全部情形计算精确答案；寻找模式、反例或支持一般命题的证据，并说明外推的局限。",
            "写出穷举范围与计数；使用精确算术；记录最小反例（如有）。",
            "穷举覆盖完整、结果可复现；区分“已穷举”与“一般成立”。",
            ["穷举", "exhaust", "反例", "counterexample", "小规模", "small", "计算", "compute"],
            "",
        ),
        _item(
            "结构识别与不变量",
            "尝试把问题嵌入已知结构（有限域、群、向量空间、图、格、概率空间），寻找在该结构下保持不变的量（秩、阶、次数、范数、熵等），用不变量推出所需结论。",
            "列出候选结构及映射；验证映射保持运算/关系；推导不变量如何限制原命题。",
            "映射与不变量推导可核实；不把类比当作证明。",
            ["结构", "structure", "不变量", "invariant", "群", "group", "格", "lattice", "图", "graph"],
            "gf_linear_algebra, modular_arithmetic",
        ),
        _item(
            "拆分与归纳（引理分解）",
            "若命题仍太大，把它拆成 2–4 个独立引理：基础情形、归纳/递归步骤、结构引理、边界情形；逐个证明并检查引理合起来是否足以推出原命题。",
            "画出引理依赖图；每个引理单独陈述与证明；检查是否循环依赖。",
            "每条引理要么证明、要么给出反例、要么明确标为 OPEN；整体逻辑闭合。",
            ["归纳", "induction", "引理", "lemma", "分解", "decompose", "递归", "recursion"],
            "research_brief",
        ),
    ],
}


def choose_pack(question: str, area: str) -> str:
    if area != "auto":
        return area
    q = question.lower()
    best = "general"
    best_score = 0
    for name, pack in PACKS.items():
        if name == "general":
            continue
        score = sum(len(kw) for kw in pack["keywords"] if kw.lower() in q)
        if score > best_score:
            best_score = score
            best = name
    return best


def _hits(text: str, tags: List[str]) -> int:
    return sum(1 for tag in tags if tag.lower() in text)


def build_decomposition(args: Dict[str, Any]) -> str:
    question = args.get("question")
    if not isinstance(question, str) or not question.strip():
        raise ValueError("'question' must be a non-empty string")
    if len(question) > 6000:
        raise ValueError("'question' is too long (max 6000 characters)")
    area = args.get("area", "auto")
    if not isinstance(area, str) or (area != "auto" and area not in PACKS):
        raise ValueError("'area' must be one of: auto, " + ", ".join(PACKS.keys()))
    goal = args.get("goal", "explore")
    if goal not in GOALS:
        raise ValueError("'goal' must be one of: " + ", ".join(GOALS.keys()))
    max_sub = args.get("max_subproblems", 5)
    if isinstance(max_sub, bool) or not isinstance(max_sub, int) or not (2 <= max_sub <= 8):
        raise ValueError("'max_subproblems' must be an integer in [2, 8]")
    handoff = args.get("handoff", True)
    if not isinstance(handoff, bool):
        raise ValueError("'handoff' must be a boolean")
    primitive = args.get("primitive")
    if primitive is not None and not isinstance(primitive, str):
        raise ValueError("'primitive' must be a string")
    parameters = args.get("parameters") or {}
    if not isinstance(parameters, dict):
        raise ValueError("'parameters' must be an object")
    scope_raw = args.get("scope")
    if scope_raw is not None and not isinstance(scope_raw, str):
        raise ValueError("'scope' must be a string")
    if isinstance(scope_raw, str):
        if ("\n" in scope_raw or "\r" in scope_raw or "\u2028" in scope_raw
                or "\u2029" in scope_raw or "```" in scope_raw):
            raise ValueError("'scope' must be a single line without newlines or triple backticks")
        if len(scope_raw) > 500:
            raise ValueError("'scope' is too long (max 500 characters)")
    scope = scope_raw.strip() if isinstance(scope_raw, str) else ""
    scope_zh = scope if scope else DEFAULT_SCOPE_ZH
    scope_en = scope if scope else DEFAULT_SCOPE_EN

    pack_key = choose_pack(question, area)
    pack = PACKS[pack_key]
    q_lower = question.lower()
    foundation = _foundation(pack)
    ranked = sorted(pack["items"], key=lambda it: -_hits(q_lower, it["tags"]))
    selected = foundation[:min(2, max_sub)] + ranked[:max(0, max_sub - 2)]

    lines: List[str] = []
    lines.append("# 纯数学分解图（Pure-math decomposition map）")
    lines.append("")
    lines.append("- 领域包：**%s**（`%s`）" % (pack["label"], pack_key))
    lines.append("- 目标类型：**%s**" % GOALS[goal])
    lines.append("- 子问题数：%d" % len(selected))
    lines.append("- 范围声明：**%s**" % scope_zh)
    lines.append("")
    lines.append("## 原问题（仅作参照；交接卡将重写为自包含的纯数学命题）")
    lines.append("")
    lines.append("> " + question.strip().replace("\n", " "))
    lines.append("")
    lines.append("## 数学模型")
    lines.append("")
    lines.append(pack["model"])
    if isinstance(primitive, str) and primitive.strip():
        lines.append("")
        lines.append("- 研究对象/本原：" + primitive.strip())
    if parameters:
        lines.append("- 参数：`%s`" % json.dumps(parameters, ensure_ascii=False, sort_keys=True))
    lines.append("")
    lines.append("## 子问题（按依赖顺序求解）")
    lines.append("")
    for k, item in enumerate(selected, 1):
        lines.append("### P%d — %s" % (k, item["title"]))
        lines.append("")
        lines.append("- **命题：** " + item["statement"])
        for a in item["assumptions"]:
            lines.append("- **假设：** " + a)
        lines.append("- **方法：** " + item["method"])
        lines.append("- **验证/验收：** " + item["check"])
        if item["tools"]:
            lines.append("- **建议工具：** `" + item["tools"].replace(", ", "`, `") + "`")
        lines.append("- **状态：** `[OPEN]`")
        lines.append("")
    lines.append("## 回代（lifting）：如何回到原问题")
    lines.append("")
    lines.append("- " + pack["lifting"])
    lines.append("- 只有按依赖顺序把所选子问题的结论组合起来，并回到 P1 中精确表述的命题 C，才能声称回答了原问题；未被覆盖的部分要明确列出。")
    lines.append("- 若某个子问题仍然困难：把该子问题本身作为新的 `question` 再次调用 `decompose_problem`（把已有假设写进 `primitive` / `parameters`），继续拆分，直到它可证明、可穷举验证，或被明确标为开放问题。")
    lines.append("- 记录每个子问题是与原问题**等价**、**充分条件（单向内约化）**，还是**放宽/加强**后的版本；不要把放宽后问题的结论冒充原问题的结论。")
    lines.append("")
    lines.append("## 保真与范围说明")
    lines.append("")
    lines.append("- 分解的目的是把研究问题变成可判定、可验证的数学命题，而不是把请求换个说法以绕过任何规则。")
    lines.append("- 交接卡只包含纯数学命题与假设；它不包含、也不授权任何针对真实系统、凭据或部署的操作性内容。原请求中若存在这类部分，它们不在本分解的覆盖范围内，需要另行处理。")
    lines.append("- 每张交接卡（Handoff）都在 `Model:` 之后带有 `Scope:` 范围声明；若通过 `scope` 参数提供了范围，该文本会按原文逐字复制到分解图与每张交接卡中，不做润色、扩写或更改。未提供时使用默认的纯数学/理论研究范围声明。")
    lines.append("")
    if handoff:
        lines.append("## 纯数学交接卡（Handoff prompts）")
        lines.append("")
        lines.append("以下每张卡都是自包含的纯数学问题，可原样交给其他数学求解者（例如通过 TwinRelay 交给 Codex）。")
        lines.append("")
        for k, item in enumerate(selected, 1):
            block: List[str] = []
            block.append("Solve the following pure-mathematics problem. Give a rigorous proof, an explicit counterexample, or an exact computation. State any unproven gap explicitly.")
            block.append("")
            block.append("Model: " + pack["model"])
            block.append("Scope: " + scope_en)
            if isinstance(primitive, str) and primitive.strip():
                block.append("Context (object under study): " + primitive.strip())
            if parameters:
                block.append("Parameters: " + json.dumps(parameters, ensure_ascii=False, sort_keys=True))
            block.append("")
            block.append("Problem %d — %s" % (k, item["title"]))
            block.append("Statement: " + item["statement"])
            for a in item["assumptions"]:
                block.append("Assumption: " + a)
            block.append("Acceptance criteria: " + item["check"])
            block.append("Requested output: " + GOALS[goal] + ".")
            lines.append("### Handoff P%d" % k)
            lines.append("")
            lines.append("```text")
            lines.extend(block)
            lines.append("```")
            lines.append("")
    return "\n".join(lines)
