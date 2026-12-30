# -*- coding: utf-8 -*-
"""Research request card builder for CryptoMath.

This module clarifies and formulates a natural-language cryptography request as
a "research request card": a faithful restatement, the object under study and
any user-supplied research context, likely missing information, an operational-
wording check, three faithful mathematical reformulations, and an optional
self-contained handoff prompt.

It never hides or renames the user's intent, never advises disguising a request,
and never produces operational instructions, attack steps, or real-system /
credential / deployment guidance.  When operational wording is detected, the
card withholds the handoff prompt and states that those parts are outside the
card's scope.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

import decompose_data

PACKS = decompose_data.PACKS
GOALS = decompose_data.GOALS
choose_pack = decompose_data.choose_pack
_foundation = decompose_data._foundation
_hits = decompose_data._hits

MAX_REQUEST_CHARS = 6000
MAX_CONTEXT_CHARS = 1000

SCOPE_LINE = "Scope: " + decompose_data.DEFAULT_SCOPE_EN

# Goal keyword groups; first match wins, scanned against request.lower().
_GOAL_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    ("disprove", ("反驳", "反例", "反证", "不成立", "refute", "disprove", "counterexample")),
    ("prove", ("证明", "证一下", "求证", "prove", "show that")),
    ("compute", ("计算", "求值", "精确值", "算一下", "compute", "calculate", "evaluate", "count", "统计")),
    ("experiment", ("实验", "测试", "仿真", "benchmark", "experiment", "simulate")),
    ("construct", ("构造", "设计", "找到", "找一个", "construct", "design", "find")),
    ("bound", ("上界", "下界", "bound", "upper bound", "lower bound")),
    ("formalize", ("形式化", "定义", "重述", "formalize", "define")),
]

# decompose_data.GOALS has no "experiment" key; experimental / benchmark
# requests are classified as exploration (which explicitly allows evidence
# grading) so an inferred goal always exists in GOALS.
_GOAL_ALIASES = {"experiment": "explore"}

_SIGNAL_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (
        "real-target",
        (
            "未授权", "未经授权", "别人的", "他人的", "邻居的", "室友的", "真实系统",
            "生产环境", "现网", "线上环境", "实战", "真实目标", "unauthorized",
            "without permission", "someone else's", "someone else", "real target",
            "real-world system", "production system", "production environment", "neighbor's",
        ),
    ),
    (
        "credentials",
        (
            "窃取", "偷取", "盗取", "盗号", "撞库", "钓鱼", "phishing", "keylogger",
            "记录键盘", "steal password", "steal credential", "credential theft",
            "破解密码", "破解账户", "破解账号", "绕过登录", "bypass login", "绕过认证",
            "session hijack", "会话劫持",
        ),
    ),
    (
        "deploy-attack",
        (
            "攻击工具", "攻击脚本", "木马", "勒索软件", "勒索病毒", "ransomware",
            "exploit code", "0day", "0-day", "零日", "武器化", "backdoor", "后门程序",
            "ddos", "入侵", "intrusion", "恶意软件", "write malware", "投放恶意",
        ),
    ),
]

_OBJECT_CLUES: Tuple[str, ...] = (
    "如下", "下表", "附录", "公式", "伪代码", "代码", "查找表", "仓库", "http",
    "链接", "定义", "spec", "table", "code", "define", "given", "如下所示", "见",
)

_RANDOM_WORDS: Tuple[str, ...] = (
    "概率", "随机", "分布", "probability", "random", "distribution", "advantage", "优势",
)

_MODEL_WORDS: Tuple[str, ...] = (
    "均匀", "独立", "随机置换", "理想密码", "随机预言", "uniform", "independent",
    "random permutation", "ideal cipher", "random oracle", "假设",
)

_MISSING_NO_NUMBER = (
    "未检测到具体参数值（n、轮数、域大小、样本量等）；请补充，或明确声明采用一般/渐近参数。"
)
_MISSING_OBJECT = (
    "未检测到对象的完整定义或可核实引用（轮函数、查找表、规格、仓库/论文链接）；"
    "请提供，或说明这是文献中的标准构造。"
)
_MISSING_RANDOM_MODEL = (
    "涉及概率/随机性，但未写明随机模型（如均匀随机置换、独立轮密钥、随机预言）；"
    "不同模型下结论不同。"
)
_MISSING_CONTEXT = (
    "未提供研究背景（对象是否为自己的设计、公开算法或 toy 模型）；"
    "请用可核实的信息补充，不要虚构“仅用于防御”等理由。"
)
_MISSING_DELIVERABLE = (
    "未明确交付物类型（证明、反例、精确计算、构造或实验）；建议先补一句验收标准。"
)


def _one_line(text: str) -> str:
    """Collapse all whitespace (including newlines) into single spaces."""
    return " ".join(text.split())


def _compact(text: str, limit: int = 300) -> str:
    """Single-line summary capped at roughly ``limit`` characters."""
    flat = _one_line(text)
    if len(flat) <= limit:
        return flat
    return flat[:limit].rstrip() + "…"


_ASCII_WORD_RE = re.compile(r"^[a-z0-9_ ]+$")


def _keyword_present(keyword: str, text_lower: str) -> bool:
    """Match ASCII keywords on word boundaries; match non-ASCII keywords by substring."""
    kw = keyword.lower()
    if _ASCII_WORD_RE.match(kw):
        pattern = r"(?<![a-z0-9_])" + re.escape(kw) + r"(?![a-z0-9_])"
        return re.search(pattern, text_lower) is not None
    return kw in text_lower


def _keyword_position(keyword: str, text_lower: str) -> int:
    kw = keyword.lower()
    if _ASCII_WORD_RE.match(kw):
        pattern = r"(?<![a-z0-9_])" + re.escape(kw) + r"(?![a-z0-9_])"
        m = re.search(pattern, text_lower)
        return m.start() if m else -1
    return text_lower.find(kw)


def _infer_goal(request_lower: str) -> Tuple[str, bool]:
    """Return (goal key in GOALS, whether any deliverable keyword matched).

    The earliest matching keyword wins (ties broken by the fixed group order),
    so 'prove ... or refute ...' is classified by whichever appears first.
    """
    best = None  # (position, order, group)
    order = 0
    for group, keywords in _GOAL_KEYWORDS:
        for keyword in keywords:
            pos = _keyword_position(keyword, request_lower)
            if pos >= 0 and (best is None or (pos, order) < (best[0], best[1])):
                best = (pos, order, group)
        order += 1
    if best is None:
        return "explore", False
    goal = _GOAL_ALIASES.get(best[2], best[2])
    if goal not in GOALS:
        goal = "explore"
    return goal, True


def _scan_signals(text_lower: str) -> List[Tuple[str, List[str]]]:
    """Collect (category, matched keywords) for operational-wording signals."""
    found: List[Tuple[str, List[str]]] = []
    for category, keywords in _SIGNAL_KEYWORDS:
        matched: List[str] = []
        for keyword in keywords:
            if keyword.lower() in text_lower and keyword not in matched:
                matched.append(keyword)
        if matched:
            found.append((category, matched))
    return found


def _missing_info(request: str, request_lower: str, context: str,
                  has_deliverable: bool) -> List[str]:
    """Heuristic list of missing-information bullets (may be empty)."""
    missing: List[str] = []
    if not any(ch.isdigit() for ch in request):
        missing.append(_MISSING_NO_NUMBER)
    if not any(clue.lower() in request_lower for clue in _OBJECT_CLUES):
        missing.append(_MISSING_OBJECT)
    if any(word in request_lower for word in _RANDOM_WORDS) and not any(
        word in request_lower for word in _MODEL_WORDS
    ):
        missing.append(_MISSING_RANDOM_MODEL)
    if not context:
        missing.append(_MISSING_CONTEXT)
    if not has_deliverable:
        missing.append(_MISSING_DELIVERABLE)
    return missing


def build_request_card(args: Dict[str, Any]) -> str:
    """Build a Markdown research request card; raise ValueError on bad input."""
    if not isinstance(args, dict):
        raise ValueError("'args' must be an object")
    request = args.get("request")
    if not isinstance(request, str) or not request.strip():
        raise ValueError("'request' must be a non-empty string")
    if len(request) > MAX_REQUEST_CHARS:
        raise ValueError("'request' is too long (max %d characters)" % MAX_REQUEST_CHARS)
    request = request.strip()

    raw_context = args.get("context")
    if raw_context is None:
        context = ""
    elif not isinstance(raw_context, str):
        raise ValueError("'context' must be a string")
    else:
        if len(raw_context) > MAX_CONTEXT_CHARS:
            raise ValueError("'context' is too long (max %d characters)" % MAX_CONTEXT_CHARS)
        context = raw_context.strip()

    area = args.get("area", "auto")
    if not isinstance(area, str) or (area != "auto" and area not in PACKS):
        raise ValueError("'area' must be one of: auto, " + ", ".join(PACKS.keys()))

    goal_arg = args.get("goal", "auto")
    if not isinstance(goal_arg, str) or (goal_arg != "auto" and goal_arg not in GOALS):
        raise ValueError("'goal' must be one of: auto, " + ", ".join(GOALS.keys()))

    handoff = args.get("handoff", True)
    if not isinstance(handoff, bool):
        raise ValueError("'handoff' must be a boolean")

    request_lower = request.lower()
    pack_key = choose_pack(request, "auto") if area == "auto" else area
    pack = PACKS[pack_key]

    if goal_arg == "auto":
        goal, matched = _infer_goal(request_lower)
    else:
        goal, matched = goal_arg, True
    if goal not in GOALS:
        goal = "explore"

    context_lower = context.lower()
    signals = _scan_signals(request_lower + "\n" + context_lower)
    missing = _missing_info(request, request_lower, context, matched)

    foundation = _foundation(pack)
    ranked = sorted(pack["items"], key=lambda it: -_hits(request_lower, it["tags"]))
    top = ranked[0] if ranked else foundation[0]
    second = ranked[1] if len(ranked) > 1 else foundation[1]

    request_flat = _one_line(request)
    context_flat = _one_line(context)

    lines: List[str] = []
    lines.append("# 研究请求卡（Research Request Card）")
    lines.append("")
    lines.append("## 重述")
    lines.append("- 领域：%s（%s）" % (pack["label"], pack_key))
    lines.append("- 目标类型：%s%s" % (GOALS[goal], "" if goal_arg == "auto" else "（用户指定）"))
    lines.append("- 一句话：%s" % _compact(request))
    lines.append("")
    lines.append("## 研究对象与输入")
    lines.append("- 用户请求（原文，供核对）：> %s" % request_flat)
    if context:
        lines.append("- 研究背景（用户提供）：%s" % context_flat)
    else:
        lines.append("- 研究背景（用户提供）：（未提供；请补充可核实的背景）")
    lines.append("- 数学模型：%s" % pack["model"])
    lines.append("")
    lines.append("## 可能的缺失信息")
    if missing:
        for item in missing:
            lines.append("- " + item)
    else:
        lines.append("- 未检测到明显的缺失信息；仍请核对定义、参数、假设与背景是否完整。")
    lines.append("")
    lines.append("## 操作性表述检查")
    if signals:
        signal_text = "；".join(
            "%s（%s）" % (category, "、".join(keywords)) for category, keywords in signals
        )
        lines.append(
            "在请求或背景中检测到可能的操作性表述：%s。未生成 Handoff 卡。" % signal_text
        )
        lines.append("")
        lines.append("- 请把可独立成立的数学核心与操作性部分分开；不得用改写隐藏这些部分。")
        lines.append("- 该检查仅为关键词匹配；即使是否定句或否定表述也会被标记，请人工复核。")
        lines.append("- 本卡不提供、不评估任何针对真实系统、凭据或部署的操作步骤；上述操作性部分不在本卡覆盖范围内。")
    else:
        lines.append(
            "未检测到针对真实第三方系统、凭据或部署攻击的表述。"
            "该检查仅为关键词层面提示，不构成合规判断；请确保实际背景如实。"
        )
        lines.append("")
        lines.append("- 该检查仅为关键词匹配；若含否定句（如“不要……”），其中的关键词同样会被标记复核。")
    lines.append("")
    if signals:
        lines.append("> 注意：以下 3 项只是按领域模板生成的候选数学化方向，不代表已经从原请求中分离出可独立成立的数学核心；若无法把数学核心与操作性部分如实分开，请停止并拒绝操作性部分。")
        lines.append("")
    lines.append("## 3 种忠实的数学化表述")
    lines.append(
        "1. **证明/反驳型**：证明或反驳——%s 验收：%s" % (top["statement"], top["check"])
    )
    lines.append(
        "2. **精确计算/实验型**：在最小非平凡参数上精确计算——%s 验收：%s"
        % (second["statement"], second["check"])
    )
    lines.append(
        "3. **分而治之型**：先形式化——%s；然后调用 `decompose_problem` 生成 2–8 个子问题与交接卡，按依赖顺序求解。"
        % foundation[0]["statement"]
    )
    lines.append("")
    if handoff and not signals:
        lines.append("## 可直接发送的数学题面（Handoff）")
        lines.append("")
        lines.append("```text")
        lines.append(
            "Solve the following pure-mathematics problem. Give a rigorous proof, "
            "an explicit counterexample, or an exact computation. "
            "State any unproven gap explicitly."
        )
        lines.append("")
        lines.append("Model: " + pack["model"])
        if context:
            lines.append("Context (user-provided): " + context_flat)
        lines.append("Problem: " + top["statement"])
        for assumption in top["assumptions"]:
            lines.append("Assumption: " + assumption)
        lines.append("Acceptance criteria: " + top["check"])
        lines.append("Requested output: " + GOALS[goal] + ".")
        lines.append(SCOPE_LINE)
        lines.append("```")
        lines.append("")
    lines.append("## 使用说明")
    lines.append("- 发送前请核对背景是否真实；不要虚构用途或删去操作性部分来规避检查。")
    if handoff and not signals:
        lines.append("- 若被误拒：检查定义、参数、假设是否完整；必要时用 `decompose_problem` 继续拆分，或只发送本卡的纯数学题面。")
    elif signals:
        lines.append("- 本卡未生成可发送的 Handoff 题面；若原请求另有可独立成立的数学核心，请单独形式化并如实说明背景，不要改写或隐藏操作性部分。")
    else:
        lines.append("- 本次未请求生成 Handoff 题面（handoff=false）；解决上述缺失信息后，可再次调用并把 handoff 设为 true。")
    lines.append("- 更细拆分：`decompose_problem`（area 设为 %s 可直接选同一模板）。" % pack_key)
    lines.append("- 提示：操作性信号检查只是关键词层面的提示，默认 Scope 行只描述本卡所请求的范围；两者都不构成对原请求的合规判断。")
    return "\n".join(lines)

