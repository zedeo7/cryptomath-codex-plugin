#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CryptoMath MCP server (stdio, dependency-free).

Exact, small-scale mathematical tools for cryptography research:
  research_brief, formalize_request, decompose_problem, sat_solve,
  boolean_poly_solve, sbox_analysis, boolean_analysis, gf2_poly,
  modular_arithmetic, gf_linear_algebra, lattice_lll, lean_audit,
  lean_check, about.

Most tools are local and deterministic. lean_audit is a static scan of Lean
source; lean_check invokes a local Lean/Lake toolchain that the user already
has (the server never installs Lean or Mathlib). Parameter limits are explicit
so that every tool call stays cheap and reproducible.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from fractions import Fraction
from typing import Any, Dict, List, Optional, Tuple

_SERVER_DIR = os.path.dirname(os.path.abspath(__file__))
if _SERVER_DIR not in sys.path:
    sys.path.insert(0, _SERVER_DIR)
import decompose_data  # noqa: E402  (local module next to this file)
import formalize_data  # noqa: E402  (local module next to this file)
import lean_data  # noqa: E402  (local module next to this file)

SERVER_NAME = "cryptomath"
SERVER_VERSION = "1.4.1"
PROTOCOL_VERSION = "2024-11-05"

MAX_GF2_BITS = 1024
MAX_FACTOR_N = 10 ** 12
MAX_BSGS_STEPS = 300000
MAX_LLL_DIM = 16
MAX_MATRIX_DIM = 64
MAX_BOOLEAN_N = 8


class ToolError(Exception):
    """A user-facing validation or computation error."""


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _as_int(value: Any, name: str) -> int:
    if not _is_int(value):
        raise ToolError("%s must be an integer" % name)
    return value


def _as_int_list(value: Any, name: str) -> List[int]:
    if not isinstance(value, list) or not value:
        raise ToolError("%s must be a non-empty array of integers" % name)
    out = []
    for i, item in enumerate(value):
        out.append(_as_int(item, "%s[%d]" % (name, i)))
    return out


def _popcount(x: int) -> int:
    return bin(x).count("1")


def _fwht(values: List[int]) -> List[int]:
    """In-place style Walsh-Hadamard transform: W[a] = sum_x v[x] (-1)^<a,x>."""
    a = list(values)
    n = len(a)
    h = 1
    while h < n:
        step = h * 2
        for start in range(0, n, step):
            for j in range(start, start + h):
                u = a[j]
                v = a[j + h]
                a[j] = u + v
                a[j + h] = u - v
        h = step
    return a


# ---------------------------------------------------------------------------
# research_brief
# ---------------------------------------------------------------------------

def tool_research_brief(args: Dict[str, Any]) -> str:
    question = args.get("question")
    if not isinstance(question, str) or not question.strip():
        raise ToolError("'question' must be a non-empty string")
    if len(question) > 8000:
        raise ToolError("'question' is too long (max 8000 characters)")
    goal = args.get("goal")
    goals = ["formalize", "prove", "disprove", "experiment", "explore", "survey"]
    if goal is None:
        goal_text = "formalize + explore (infer the precise claim first)"
    elif isinstance(goal, str) and goal.lower() in goals:
        goal_text = goal.lower()
    else:
        raise ToolError("'goal' must be one of: %s" % ", ".join(goals))
    primitive = args.get("primitive")
    assumptions = args.get("assumptions") or []
    if not isinstance(assumptions, list) or not all(isinstance(x, str) for x in assumptions):
        raise ToolError("'assumptions' must be an array of strings")
    artifacts = args.get("artifacts") or []
    if not isinstance(artifacts, list) or not all(isinstance(x, str) for x in artifacts):
        raise ToolError("'artifacts' must be an array of strings")
    parameters = args.get("parameters") or {}
    if not isinstance(parameters, dict):
        raise ToolError("'parameters' must be an object")

    lines = ["# Research brief", "", "## Question", "", question.strip(), ""]
    lines += ["## Object and goal", ""]
    lines.append("- Object / primitive: %s" % (primitive if isinstance(primitive, str) and primitive.strip() else "(to be specified: exact primitive, round count, parameter sizes, key schedule, randomness model)"))
    lines.append("- Goal type: %s" % goal_text)
    if parameters:
        lines.append("- Parameters: %s" % json.dumps(parameters, ensure_ascii=False, sort_keys=True))
    if artifacts:
        lines.append("- Provided artifacts: %s" % ", ".join(artifacts))
    lines += ["", "## Stated assumptions", ""]
    if assumptions:
        lines += ["- %s" % a.strip() for a in assumptions if a.strip()]
    else:
        lines.append("- (none stated yet: name the model explicitly, e.g. random permutation, ideal cipher, PRP/PRF advantage, hardness assumption, independence of round keys)")
    lines += [
        "",
        "## Step 1 — Formal setup (do this before any analysis)",
        "",
        "- Definitions and notation: state every symbol, the domain/codomain, and probability space.",
        "- Exact statement: write the claim as a definition, lemma, proposition, theorem, conjecture, or experiment.",
        "- Quantifiers and parameters: which quantities are fixed, which grow asymptotically, which are constants.",
        "- Success criterion: what would prove the claim, and what would refute it.",
        "",
        "## Step 2 — Proof or counterexample attempt",
        "",
        "1. Try a direct proof (algebraic identity, induction, counting, reduction).",
        "2. Stress-test boundary cases and the smallest nontrivial parameters; a single counterexample refutes a universal claim.",
        "3. Record every gap explicitly instead of hiding it; mark unproven steps as gaps.",
        "",
        "## Step 3 — Reduced-parameter experiments",
        "",
        "- Use the cryptomath tools (sbox_analysis, boolean_analysis, gf2_poly, modular_arithmetic, gf_linear_algebra, lattice_lll) on toy parameters first.",
        "- Report exact inputs, parameters, tool outputs, and code paths so results are reproducible.",
        "- State clearly what toy evidence does and does not imply at full scale.",
        "",
        "## Step 4 — Related results and sanity checks",
        "",
        "- Compare with known bounds and constructions for the same object class.",
        "- Check the claimed property is not vacuous (e.g. trivial parameters, empty key space, degenerate round function).",
        "",
        "## Deliverables",
        "",
        "- Formal definitions; claim with proof, disproof, or explicit list of proof gaps.",
        "- Reproducible experiment record (parameters, inputs, outputs, commands).",
        "- Threats to validity and open questions.",
        "",
        "## Evidence labels to use in the write-up",
        "",
        "- [PROVED] complete argument with all cases checked.",
        "- [LEAN-VERIFIED] Lean check exited 0 and `#print axioms` output is clean (no sorryAx, Lean.ofReduceBool, or unapproved axioms).",
        "- [COMPUTED] exact exhaustive or bounded computation with stated parameters.",
        "- [EVIDENCE] partial experiments or heuristic reasoning; does not prove the general claim.",
        "- [OPEN] conjecture or unresolved gap.",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# S-box analysis
# ---------------------------------------------------------------------------

def _anf_coefficients(truth: List[int], n: int) -> List[int]:
    coeffs = [int(bool(v)) for v in truth]
    size = 1 << n
    for i in range(n):
        bit = 1 << i
        for mask in range(size):
            if mask & bit:
                coeffs[mask] ^= coeffs[mask ^ bit]
    return coeffs


def _coordinate_degrees(sbox: List[int], n: int) -> List[int]:
    size = 1 << n
    out = []
    for j in range(n):
        truth = [(sbox[x] >> j) & 1 for x in range(size)]
        anf = _anf_coefficients(truth, n)
        deg = 0
        for mask, c in enumerate(anf):
            if c:
                deg = max(deg, _popcount(mask))
        out.append(deg)
    return out


def tool_sbox_analysis(args: Dict[str, Any]) -> str:
    raw = args.get("sbox")
    if not isinstance(raw, list) or not raw:
        raise ToolError("'sbox' must be a non-empty array of integers")
    values = [_as_int(v, "sbox entry") for v in raw]
    size = len(values)
    if size < 4 or size > 256 or (size & (size - 1)) != 0:
        raise ToolError("sbox length must be a power of two between 4 and 256 (n = 2..8 bits)")
    n = size.bit_length() - 1
    if any(v < 0 or v >= size for v in values):
        raise ToolError("every sbox entry must lie in [0, %d]" % (size - 1))
    label = str(args.get("name") or "%d-bit S-box" % n)
    include_tables = bool(args.get("include_tables", False))

    bijective = len(set(values)) == size
    fixed = [x for x in range(size) if values[x] == x]
    cycles: List[int] = []
    if bijective:
        seen = [False] * size
        for x in range(size):
            if seen[x]:
                continue
            cur = x
            length = 0
            while not seen[cur]:
                seen[cur] = True
                cur = values[cur]
                length += 1
            cycles.append(length)
        cycles.sort(reverse=True)

    # Difference distribution table.
    ddt = [[0] * size for _ in range(size)]
    for a in range(1, size):
        row = ddt[a]
        for x in range(size):
            row[values[x] ^ values[x ^ a]] += 1
    delta = max(max(row) for row in ddt[1:])
    delta_pairs: List[Tuple[int, int]] = []
    for a in range(1, size):
        for b in range(size):
            if ddt[a][b] == delta:
                delta_pairs.append((a, b))
        if len(delta_pairs) >= 24:
            break
    delta_pairs = delta_pairs[:24]

    # Linear approximation table via Walsh-Hadamard transform.
    lat = [[0] * size for _ in range(size)]
    for b in range(size):
        sign_vec = [1 if ((_popcount(b & values[x]) & 1) == 0) else -1 for x in range(size)]
        w = _fwht(sign_vec)
        for a in range(size):
            lat[a][b] = w[a]
    linearity = 0
    for a in range(1, size):
        for b in range(size):
            v = abs(lat[a][b])
            if v > linearity:
                linearity = v
    lat_pairs: List[Tuple[int, int]] = []
    for a in range(1, size):
        for b in range(size):
            if abs(lat[a][b]) == linearity:
                lat_pairs.append((a, b))
        if len(lat_pairs) >= 24:
            break
    lat_pairs = lat_pairs[:24]
    nonlinearity = (size - linearity) // 2
    degs = _coordinate_degrees(values, n)
    inv_degs: Optional[List[int]] = None
    if bijective:
        inv = [0] * size
        for x, y in enumerate(values):
            inv[y] = x
        inv_degs = _coordinate_degrees(inv, n)

    lines = ["# S-box analysis — %s" % label, ""]
    lines.append("- width: n = %d bits; domain size: N = %d" % (n, size))
    lines.append("- bijective: %s" % ("yes" if bijective else "no"))
    if bijective:
        shown = ", ".join(str(c) for c in cycles[:16])
        more = "" if len(cycles) <= 16 else ", ... (%d cycles total)" % len(cycles)
        lines.append("- cycle lengths: %s%s" % (shown, more))
        lines.append("- fixed points: %d%s" % (len(fixed), (" (" + ", ".join(hex(v) for v in fixed[:16]) + ")") if fixed else ""))
    else:
        lines.append("- distinct outputs: %d of %d" % (len(set(values)), size))
    lines += [
        "",
        "## Metrics",
        "",
        "- differential uniformity δ = %d  (max over a≠0, b of DDT[a][b])" % delta,
        "  - maximizers (a,b), hex, first %d: %s" % (len(delta_pairs), ", ".join("(%x,%x)" % p for p in delta_pairs) or "none"),
        "- linearity = %d  (max over a≠0, b of |LAT[a][b]|); correlation = %d/%d = %.6g" % (linearity, linearity, size, linearity / float(size)),
        "  - maximizers (a,b), hex, first %d: %s" % (len(lat_pairs), ", ".join("(%x,%x)" % p for p in lat_pairs) or "none"),
        "- nonlinearity = %d" % nonlinearity,
        "- algebraic degree (coordinate functions) = %d; per coordinate: %s" % (max(degs), degs),
    ]
    if inv_degs is not None:
        lines.append("- algebraic degree of the inverse = %d; per coordinate: %s" % (max(inv_degs), inv_degs))
    lines += [
        "",
        "## Definitions used",
        "",
        "- DDT[a][b] = #{x : S(x) xor S(x xor a) = b}.",
        "- LAT[a][b] = sum_x (-1)^( <a,x> xor <b,S(x)> ), where <u,v> is the bit dot product.",
        "- nonlinearity = (N - linearity)/2.",
        "- algebraic degree: degree of the algebraic normal form (ANF) of each output coordinate.",
        "",
        "Note: these are exact metrics of the given lookup table only. They do not by themselves",
        "establish security of a cipher that uses this S-box; round structure, key schedule, and",
        "trail clustering still need separate analysis.",
    ]
    if include_tables:
        lines += ["", "## DDT (hex; rows a=0..N-1, columns b=0..N-1)", ""]
        for a in range(size):
            lines.append("%2x: %s" % (a, " ".join("%x" % v for v in ddt[a])))
        lines += ["", "## LAT (hex; rows a=0..N-1, columns b=0..N-1)", ""]
        for a in range(size):
            lines.append("%2x: %s" % (a, " ".join("%x" % v for v in lat[a])))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Boolean function analysis
# ---------------------------------------------------------------------------

def tool_boolean_analysis(args: Dict[str, Any]) -> str:
    tt = args.get("truth_table")
    if not isinstance(tt, list) or not tt:
        raise ToolError("'truth_table' must be a non-empty array of 0/1 integers")
    if len(tt) < 2 or len(tt) > (1 << MAX_BOOLEAN_N) or (len(tt) & (len(tt) - 1)) != 0:
        raise ToolError("truth_table length must be a power of two between 2 and 256 (n = 1..8)")
    f = []
    for i, v in enumerate(tt):
        if not _is_int(v) or v not in (0, 1):
            raise ToolError("truth_table[%d] must be 0 or 1" % i)
        f.append(int(v))
    size = len(f)
    n = size.bit_length() - 1
    names = args.get("variables")
    if names is None:
        names = ["x%d" % i for i in range(n)]
    elif not isinstance(names, list) or len(names) != n or not all(isinstance(s, str) and s for s in names):
        raise ToolError("'variables' must be an array of n variable names")
    include_spectrum = bool(args.get("include_spectrum", False))

    weight = sum(f)
    anf = _anf_coefficients(f, n)
    degree = 0
    terms = []
    for mask, c in enumerate(anf):
        if not c:
            continue
        degree = max(degree, _popcount(mask))
        if mask == 0:
            terms.append("1")
        else:
            factors = [names[i] for i in range(n) if mask & (1 << i)]
            terms.append("*".join(factors))
    anf_text = " + ".join(terms) if terms else "0"
    if len(anf_text) > 2000:
        anf_text = anf_text[:2000] + " ... (truncated)"

    sign_vec = [1 - 2 * v for v in f]
    w = _fwht(sign_vec)
    max_abs = max(abs(v) for v in w)
    nonlinearity = (size - max_abs) // 2
    balanced = (weight * 2 == size)
    nonzero_w = [a for a in range(1, size) if w[a] != 0]
    if nonzero_w:
        ci = min(_popcount(a) for a in nonzero_w) - 1
    else:
        ci = n
    bent = (n % 2 == 0) and all(abs(v) == (1 << (n // 2)) for v in w)
    max_at = [a for a in range(size) if abs(w[a]) == max_abs]

    lines = ["# Boolean function analysis", ""]
    lines.append("- number of variables: n = %d; truth table size: %d" % (n, size))
    lines.append("- variable order: %s (bit j of index i is the value of the j-th variable)" % ", ".join(names))
    lines.append("- weight (number of ones): %d; balanced: %s" % (weight, "yes" if balanced else "no"))
    lines.append("- ANF: %s" % anf_text)
    lines.append("- algebraic degree: %d" % degree)
    lines.append("- Walsh max |W| = %d; nonlinearity = %d" % (max_abs, nonlinearity))
    lines.append("- max |W| attained at masks: %s" % ", ".join("0x%x" % a for a in max_at))
    lines.append("- correlation immunity order: %d%s" % (ci, "" if balanced else " (not balanced, so not resilient)"))
    if balanced:
        lines.append("- resiliency order: %d" % ci)
    lines.append("- bent: %s" % ("yes" if bent else "no"))
    lines += [
        "",
        "## Definitions used",
        "",
        "- W[a] = sum_x (-1)^(f(x) xor <a,x>); nonlinearity = (2^n - max_a |W[a]|)/2.",
        "- correlation immunity order m: W[a] = 0 for every a with 1 <= wt(a) <= m; resilient = balanced + correlation immune.",
        "- bent: n even and |W[a]| = 2^(n/2) for every a.",
    ]
    if include_spectrum:
        lines += ["", "## Walsh spectrum W[a] for a = 0..2^n-1", ""]
        lines.append(" ".join(str(v) for v in w))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# GF(2)[x] polynomial arithmetic
# ---------------------------------------------------------------------------

def _poly_to_bits(value: Any, name: str) -> int:
    if isinstance(value, list):
        if not value or len(value) > MAX_GF2_BITS:
            raise ToolError("%s coefficient array must have 1..%d entries" % (name, MAX_GF2_BITS))
        p = 0
        for i, c in enumerate(value):
            if not _is_int(c) or c not in (0, 1):
                raise ToolError("%s[%d] must be 0 or 1" % (name, i))
            if c:
                p |= (1 << i)
        return p
    if isinstance(value, int) and not isinstance(value, bool):
        if value < 0:
            raise ToolError("%s must be non-negative" % name)
        if value.bit_length() > MAX_GF2_BITS:
            raise ToolError("%s exceeds %d bits" % (name, MAX_GF2_BITS))
        return value
    if isinstance(value, str):
        s = value.strip().replace(" ", "").replace("**", "^")
        if s == "":
            raise ToolError("%s must not be empty" % name)
        if s == "0":
            return 0
        p = 0
        for term in s.split("+"):
            if term == "":
                raise ToolError("invalid polynomial term in %s" % name)
            if "^" in term:
                pieces = term.split("^")
                if len(pieces) != 2 or pieces[0] not in ("x", "X") or not pieces[1].isdigit():
                    raise ToolError("invalid term '%s' in %s (expected x^k)" % (term, name))
                exp = int(pieces[1])
            elif term in ("x", "X"):
                exp = 1
            elif term == "1":
                exp = 0
            else:
                raise ToolError("invalid term '%s' in %s (use terms like x^3, x, 1)" % (term, name))
            if exp >= MAX_GF2_BITS:
                raise ToolError("exponent too large in %s (max %d)" % (name, MAX_GF2_BITS - 1))
            p ^= (1 << exp)
        return p
    raise ToolError("%s must be a polynomial string, a coefficient array (low to high), or an integer bitmask" % name)


def _bits_to_poly(p: int) -> str:
    if p == 0:
        return "0"
    terms = []
    for e in range(p.bit_length() - 1, -1, -1):
        if (p >> e) & 1:
            if e == 0:
                terms.append("1")
            elif e == 1:
                terms.append("x")
            else:
                terms.append("x^%d" % e)
    return " + ".join(terms)


def _poly_desc(p: int) -> str:
    deg = p.bit_length() - 1
    deg_text = "zero polynomial" if p == 0 else "degree %d" % deg
    return "%s   [bitmask 0x%x, %s]" % (_bits_to_poly(p), p, deg_text)


def _clmul(a: int, b: int) -> int:
    res = 0
    while b:
        if b & 1:
            res ^= a
        a <<= 1
        b >>= 1
    return res


def _gf2_divmod(a: int, b: int) -> Tuple[int, int]:
    if b == 0:
        raise ToolError("polynomial division by zero")
    q = 0
    r = a
    db = b.bit_length() - 1
    while r and (r.bit_length() - 1) >= db:
        shift = (r.bit_length() - 1) - db
        q ^= (1 << shift)
        r ^= (b << shift)
    return q, r


def _gf2_gcd(a: int, b: int) -> int:
    while b:
        _, r = _gf2_divmod(a, b)
        a, b = b, r
    return a


def _gf2_egcd(a: int, b: int) -> Tuple[int, int, int]:
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r:
        q, rem = _gf2_divmod(old_r, r)
        old_r, r = r, rem
        old_s, s = s, old_s ^ _clmul(q, s)
        old_t, t = t, old_t ^ _clmul(q, t)
    return old_r, old_s, old_t


def _gf2_powmod(a: int, e: int, m: int) -> int:
    if m == 0:
        raise ToolError("modulus must be non-zero")
    if m == 1:
        return 0
    _, a = _gf2_divmod(a, m)
    result = 1
    while e:
        if e & 1:
            _, result = _gf2_divmod(_clmul(result, a), m)
        e >>= 1
        if e:
            _, a = _gf2_divmod(_clmul(a, a), m)
    return result


def tool_gf2_poly(args: Dict[str, Any]) -> str:
    op = args.get("operation")
    if not isinstance(op, str):
        raise ToolError("'operation' must be a string")
    op = op.lower()
    ops = ("add", "mul", "divmod", "mod", "gcd", "egcd", "powmod", "mulmod", "inv")
    if op not in ops:
        raise ToolError("'operation' must be one of: %s" % ", ".join(ops))
    if "a" not in args:
        raise ToolError("'a' is required")
    a = _poly_to_bits(args.get("a"), "a")
    b = _poly_to_bits(args.get("b"), "b") if "b" in args and args.get("b") is not None else None
    mod = _poly_to_bits(args.get("modulus"), "modulus") if "modulus" in args and args.get("modulus") is not None else None
    header = "# GF(2)[x] arithmetic — %s" % op
    lines = [header, "", "a = %s" % _poly_desc(a)]
    if b is not None:
        lines.append("b = %s" % _poly_desc(b))
    if mod is not None:
        lines.append("modulus m = %s" % _poly_desc(mod))
    lines.append("")
    if op == "add":
        if b is None:
            raise ToolError("'b' is required for add")
        res = a ^ b
        lines.append("a + b = %s" % _poly_desc(res))
    elif op == "mul":
        if b is None:
            raise ToolError("'b' is required for mul")
        res = _clmul(a, b)
        if res.bit_length() > MAX_GF2_BITS * 2:
            raise ToolError("product too large")
        lines.append("a * b = %s" % _poly_desc(res))
    elif op == "divmod":
        if b is None:
            raise ToolError("'b' is required for divmod")
        q, r = _gf2_divmod(a, b)
        lines.append("quotient  = %s" % _poly_desc(q))
        lines.append("remainder = %s" % _poly_desc(r))
    elif op == "mod":
        if mod is None:
            raise ToolError("'modulus' is required for mod")
        _, r = _gf2_divmod(a, mod)
        lines.append("a mod m = %s" % _poly_desc(r))
    elif op == "gcd":
        if b is None:
            raise ToolError("'b' is required for gcd")
        g = _gf2_gcd(a, b)
        lines.append("gcd(a, b) = %s" % _poly_desc(g))
        lines.append("monic: %s" % ("yes" if (g == 0 or (g & 1)) else "no"))
    elif op == "egcd":
        if b is None:
            raise ToolError("'b' is required for egcd")
        g, s, t = _gf2_egcd(a, b)
        lines.append("g = gcd(a, b) = %s" % _poly_desc(g))
        lines.append("s = %s" % _poly_desc(s))
        lines.append("t = %s" % _poly_desc(t))
        lines.append("check s*a + t*b = g: %s" % ("yes" if (_clmul(s, a) ^ _clmul(t, b)) == g else "no"))
    elif op == "powmod":
        if "exponent" not in args:
            raise ToolError("'exponent' is required for powmod")
        exp = _as_int(args.get("exponent"), "exponent")
        if exp < 0:
            raise ToolError("'exponent' must be non-negative")
        if mod is None:
            raise ToolError("'modulus' is required for powmod")
        res = _gf2_powmod(a, exp, mod)
        lines.append("a^e mod m = %s" % _poly_desc(res))
    elif op == "mulmod":
        if b is None or mod is None:
            raise ToolError("'b' and 'modulus' are required for mulmod")
        _, res = _gf2_divmod(_clmul(a, b), mod)
        lines.append("a * b mod m = %s" % _poly_desc(res))
    elif op == "inv":
        if mod is None:
            raise ToolError("'modulus' is required for inv")
        g, s, _ = _gf2_egcd(a, mod)
        if g != 1:
            lines.append("not invertible: gcd(a, m) = %s" % _poly_desc(g))
        else:
            _, s = _gf2_divmod(s, mod)
            lines.append("a^(-1) mod m = %s" % _poly_desc(s))
            lines.append("check a * inv mod m = %s" % _poly_desc(_gf2_divmod(_clmul(a, s), mod)[1]))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Modular arithmetic / elementary number theory
# ---------------------------------------------------------------------------

MR_BASES_64 = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)


def _is_probable_prime(n: int) -> bool:
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in MR_BASES_64:
        if a % n == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _factorize(n: int) -> Dict[int, int]:
    if n < 1:
        raise ToolError("factorization requires a positive integer")
    if n > MAX_FACTOR_N:
        raise ToolError("factorization is limited to n <= %d" % MAX_FACTOR_N)
    fac: Dict[int, int] = {}
    d = 2
    while d * d <= n:
        while n % d == 0:
            fac[d] = fac.get(d, 0) + 1
            n //= d
        d = 3 if d == 2 else d + 2
    if n > 1:
        fac[n] = fac.get(n, 0) + 1
    return fac


def _phi(n: int) -> int:
    result = n
    for p in _factorize(n):
        result = result // p * (p - 1)
    return result


def _mult_order(a: int, m: int) -> int:
    if m < 2:
        raise ToolError("modulus must be >= 2")
    if math.gcd(a, m) != 1:
        raise ToolError("a must be coprime to the modulus")
    order = _phi(m)
    for p in _factorize(order):
        while order % p == 0 and pow(a, order // p, m) == 1:
            order //= p
    return order


def _jacobi_symbol(a: int, n: int) -> int:
    if n <= 0 or n % 2 == 0:
        raise ToolError("Jacobi symbol requires an odd positive modulus")
    a %= n
    result = 1
    while a != 0:
        while a % 2 == 0:
            a //= 2
            if n % 8 in (3, 5):
                result = -result
        a, n = n, a
        if a % 4 == 3 and n % 4 == 3:
            result = -result
        a %= n
    return result if n == 1 else 0


def _bsgs(g: int, h: int, p: int, bound: int) -> Optional[int]:
    if p < 3 or not _is_probable_prime(p):
        raise ToolError("discrete_log is limited to a prime modulus p >= 3")
    g %= p
    h %= p
    if g == 0:
        raise ToolError("generator must be non-zero mod p")
    if bound < 1:
        raise ToolError("bound must be positive")
    m = math.isqrt(bound) + 1
    if m > MAX_BSGS_STEPS:
        raise ToolError("bound too large: ceil(sqrt(bound)) must be <= %d" % MAX_BSGS_STEPS)
    table: Dict[int, int] = {}
    e = 1
    for j in range(m):
        if e not in table:
            table[e] = j
        e = (e * g) % p
    factor = pow(pow(g, m, p), -1, p)
    gamma = h
    for i in range(m + 1):
        if gamma in table:
            x = i * m + table[gamma]
            if x < bound and pow(g, x, p) == h:
                return x
        gamma = (gamma * factor) % p
    return None


def _fmt_factorization(fac: Dict[int, int]) -> str:
    if not fac:
        return "1"
    return " * ".join(("%d^%d" % (p, e)) if e > 1 else str(p) for p, e in sorted(fac.items()))


def tool_modular_arithmetic(args: Dict[str, Any]) -> str:
    op = args.get("operation")
    if not isinstance(op, str):
        raise ToolError("'operation' must be a string")
    op = op.lower()
    ops = ("powmod", "gcd", "egcd", "invmod", "crt", "is_prime", "factor",
           "order", "legendre", "jacobi", "discrete_log")
    if op not in ops:
        raise ToolError("'operation' must be one of: %s" % ", ".join(ops))

    def need(key: str) -> int:
        if key not in args or args.get(key) is None:
            raise ToolError("'%s' is required for %s" % (key, op))
        return _as_int(args.get(key), key)

    lines = ["# Modular arithmetic — %s" % op, ""]
    if op == "powmod":
        a, e, m = need("a"), need("exponent"), need("modulus")
        if e < 0 or m <= 0:
            raise ToolError("require exponent >= 0 and modulus > 0")
        lines.append("a = %d, exponent = %d, modulus = %d" % (a, e, m))
        lines.append("a^e mod m = %d" % pow(a, e, m))
    elif op in ("gcd", "egcd"):
        a, b = need("a"), need("b")
        if a < 0 or b < 0:
            raise ToolError("gcd inputs must be non-negative")
        lines.append("a = %d, b = %d" % (a, b))
        if op == "gcd":
            lines.append("gcd(a, b) = %d" % math.gcd(a, b))
        else:
            old_r, r = a, b
            old_s, s = 1, 0
            old_t, t = 0, 1
            while r:
                q = old_r // r
                old_r, r = r, old_r - q * r
                old_s, s = s, old_s - q * s
                old_t, t = t, old_t - q * t
            lines.append("g = gcd(a, b) = %d" % old_r)
            lines.append("s = %d, t = %d   (s*a + t*b = g)" % (old_s, old_t))
            lines.append("check: %d" % (old_s * a + old_t * b))
    elif op == "invmod":
        a, m = need("a"), need("modulus")
        if m < 2:
            raise ToolError("modulus must be >= 2")
        g = math.gcd(a, m)
        lines.append("a = %d, modulus = %d" % (a, m))
        if g != 1:
            lines.append("not invertible: gcd(a, modulus) = %d" % g)
        else:
            inv = pow(a, -1, m)
            lines.append("a^(-1) mod m = %d" % inv)
            lines.append("check a * inv mod m = %d" % ((a * inv) % m))
    elif op == "crt":
        residues = _as_int_list(args.get("residues"), "residues")
        moduli = _as_int_list(args.get("moduli"), "moduli")
        if len(residues) != len(moduli):
            raise ToolError("residues and moduli must have the same length")
        if any(m < 2 for m in moduli):
            raise ToolError("every modulus must be >= 2")
        x = 0
        M = 1
        for r, m in zip(residues, moduli):
            g = math.gcd(M, m)
            if (r - x) % g != 0:
                lines.append("no solution: incompatible residues for moduli (including %d and %d)" % (M, m))
                return "\n".join(lines)
            m2 = m // g
            t = (((r - x) // g) * pow(M // g, -1, m2)) % m2 if m2 > 1 else 0
            x = x + M * t
            M = (M // g) * m
            x %= M
        lines.append("residues = %s" % residues)
        lines.append("moduli = %s" % moduli)
        lines.append("solution: x = %d (mod %d)" % (x, M))
    elif op == "is_prime":
        n = need("a") if "a" in args else need("n")
        lines.append("n = %d" % n)
        if n.bit_length() > 64:
            lines.append("n is too large for the deterministic Miller-Rabin range (n < 2^64)")
        else:
            lines.append("probable prime (deterministic Miller-Rabin for n < 2^64): %s" % ("yes" if _is_probable_prime(n) else "no"))
    elif op == "factor":
        n = need("a") if "a" in args else need("n")
        if n > MAX_FACTOR_N:
            raise ToolError("factorization is limited to n <= %d" % MAX_FACTOR_N)
        fac = _factorize(n)
        lines.append("n = %d" % n)
        lines.append("factorization: %s" % _fmt_factorization(fac))
        lines.append("number of divisors: %d" % (math.prod(e + 1 for e in fac.values()) if fac else 1))
    elif op == "order":
        a, m = need("a"), need("modulus")
        lines.append("a = %d, modulus = %d" % (a, m))
        if m < 2:
            raise ToolError("modulus must be >= 2")
        if math.gcd(a, m) != 1:
            lines.append("no multiplicative order: gcd(a, modulus) != 1")
        else:
            lines.append("multiplicative order of a mod m = %d" % _mult_order(a, m))
    elif op in ("legendre", "jacobi"):
        a, m = need("a"), need("modulus")
        if op == "legendre":
            if m < 3 or m % 2 == 0 or not _is_probable_prime(m):
                raise ToolError("Legendre symbol requires an odd prime modulus")
            lines.append("Legendre symbol (a / p) = %d" % _jacobi_symbol(a, m))
        else:
            lines.append("Jacobi symbol (a / n) = %d" % _jacobi_symbol(a, m))
    elif op == "discrete_log":
        g, h, p = need("a"), need("b"), need("modulus")
        if "bound" in args and args.get("bound") is not None:
            bound = _as_int(args.get("bound"), "bound")
        else:
            bound = p - 1
        lines.append("g = %d, h = %d, prime modulus p = %d, search bound = %d" % (g, h, p, bound))
        x = _bsgs(g, h, p, bound)
        if x is None:
            lines.append("no solution with 0 <= x < bound found (baby-step giant-step)")
        else:
            lines.append("discrete log: x = %d satisfies g^x = %d mod %d" % (x, pow(g, x, p), p))
            lines.append("check: pow(g, x, p) = %d, h = %d" % (pow(g, x, p), h % p))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Linear algebra over F_p
# ---------------------------------------------------------------------------

def _rref_mod(matrix: List[List[int]], p: int, ncols: Optional[int] = None) -> Tuple[List[List[int]], List[int]]:
    A = [[v % p for v in row] for row in matrix]
    m = len(A)
    n = len(A[0]) if m else 0
    limit = n if ncols is None else ncols
    pivots: List[int] = []
    r = 0
    for c in range(limit):
        if r >= m:
            break
        pivot = None
        for i in range(r, m):
            if A[i][c] % p:
                pivot = i
                break
        if pivot is None:
            continue
        A[r], A[pivot] = A[pivot], A[r]
        inv = pow(A[r][c], -1, p)
        A[r] = [(v * inv) % p for v in A[r]]
        for i in range(m):
            if i != r and A[i][c] % p:
                factor = A[i][c]
                A[i] = [(A[i][j] - factor * A[r][j]) % p for j in range(n)]
        pivots.append(c)
        r += 1
    return A, pivots


def _nullspace_mod(A: List[List[int]], p: int) -> List[List[int]]:
    R, pivots = _rref_mod(A, p)
    n = len(A[0])
    free = [c for c in range(n) if c not in pivots]
    basis = []
    for fcol in free:
        vec = [0] * n
        vec[fcol] = 1
        for i, pc in enumerate(pivots):
            vec[pc] = (-R[i][fcol]) % p
        basis.append(vec)
    return basis


def _det_mod(A: List[List[int]], p: int) -> int:
    n = len(A)
    M = [[v % p for v in row] for row in A]
    det = 1
    for c in range(n):
        pivot = None
        for i in range(c, n):
            if M[i][c]:
                pivot = i
                break
        if pivot is None:
            return 0
        if pivot != c:
            M[c], M[pivot] = M[pivot], M[c]
            det = (-det) % p
        pv = M[c][c]
        det = (det * pv) % p
        inv = pow(pv, -1, p)
        for i in range(c + 1, n):
            if M[i][c]:
                factor = (M[i][c] * inv) % p
                M[i] = [(M[i][j] - factor * M[c][j]) % p for j in range(n)]
    return det % p


def tool_gf_linear_algebra(args: Dict[str, Any]) -> str:
    op = args.get("operation")
    if not isinstance(op, str):
        raise ToolError("'operation' must be a string")
    op = op.lower()
    ops = ("rref", "rank", "det", "inverse", "kernel", "solve")
    if op not in ops:
        raise ToolError("'operation' must be one of: %s" % ", ".join(ops))
    raw = args.get("matrix")
    if not isinstance(raw, list) or not raw:
        raise ToolError("'matrix' must be a non-empty array of rows")
    if len(raw) > MAX_MATRIX_DIM:
        raise ToolError("matrix has too many rows (max %d)" % MAX_MATRIX_DIM)
    matrix: List[List[int]] = []
    width = None
    for i, row in enumerate(raw):
        if not isinstance(row, list) or not row:
            raise ToolError("matrix row %d must be a non-empty array" % i)
        if len(row) > MAX_MATRIX_DIM:
            raise ToolError("matrix has too many columns (max %d)" % MAX_MATRIX_DIM)
        if width is None:
            width = len(row)
        elif len(row) != width:
            raise ToolError("all matrix rows must have the same length")
        matrix.append([_as_int(v, "matrix[%d]" % i) for v in row])
    p = _as_int(args.get("modulus", 2), "modulus")
    if p < 2 or p.bit_length() > 64 or not _is_probable_prime(p):
        raise ToolError("'modulus' must be a prime number with at most 64 bits (default 2)")
    m = len(matrix)
    n = width if width is not None else 0
    lines = ["# Linear algebra over F_%d — %s" % (p, op), "", "matrix %dx%d:" % (m, n)]
    for row in matrix:
        lines.append("  [%s]" % ", ".join(str(v % p) for v in row))
    lines.append("")
    if op == "rref":
        R, pivots = _rref_mod(matrix, p)
        lines.append("RREF:")
        for row in R:
            lines.append("  [%s]" % ", ".join(str(v) for v in row))
        lines.append("rank = %d; pivot columns = %s" % (len(pivots), pivots))
    elif op == "rank":
        R, pivots = _rref_mod(matrix, p)
        lines.append("rank = %d; pivot columns = %s" % (len(pivots), pivots))
    elif op == "det":
        if m != n:
            raise ToolError("determinant requires a square matrix")
        lines.append("det(A) mod %d = %d" % (p, _det_mod(matrix, p)))
    elif op == "inverse":
        if m != n:
            raise ToolError("inverse requires a square matrix")
        aug = [matrix[i][:] + [1 if i == j else 0 for j in range(n)] for i in range(n)]
        R, pivots = _rref_mod(aug, p, ncols=n)
        if len(pivots) != n:
            lines.append("not invertible: rank = %d < %d" % (len(pivots), n))
        else:
            inv = [row[n:] for row in R]
            lines.append("inverse:")
            for row in inv:
                lines.append("  [%s]" % ", ".join(str(v) for v in row))
            # Verify A * inv = I.
            ok = True
            for i in range(n):
                for j in range(n):
                    s = sum(matrix[i][k] * inv[k][j] for k in range(n)) % p
                    if s != (1 if i == j else 0):
                        ok = False
            lines.append("check A * inverse = I: %s" % ("yes" if ok else "NO"))
    elif op == "kernel":
        basis = _nullspace_mod(matrix, p)
        lines.append("nullspace dimension = %d" % len(basis))
        for b in basis:
            lines.append("  [%s]" % ", ".join(str(v) for v in b))
    elif op == "solve":
        rhs_raw = args.get("rhs")
        if not isinstance(rhs_raw, list) or len(rhs_raw) != m:
            raise ToolError("'rhs' must be an array with one entry per matrix row")
        rhs = [_as_int(v, "rhs[%d]" % i) % p for i, v in enumerate(rhs_raw)]
        aug = [matrix[i][:] + [rhs[i]] for i in range(m)]
        R, pivots = _rref_mod(aug, p, ncols=n)
        inconsistent = False
        for row in R:
            if all(v == 0 for v in row[:n]) and row[n] != 0:
                inconsistent = True
                break
        if inconsistent:
            lines.append("no solution: system is inconsistent")
        else:
            x0 = [0] * n
            for i, pc in enumerate(pivots):
                x0[pc] = R[i][n]
            basis = _nullspace_mod(matrix, p)
            lines.append("a particular solution: x = [%s]" % ", ".join(str(v) for v in x0))
            lines.append("nullspace dimension = %d" % len(basis))
            for b in basis:
                lines.append("  nullspace basis vector: [%s]" % ", ".join(str(v) for v in b))
            lines.append("general solution: x = x0 + span(nullspace)")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# LLL lattice basis reduction
# ---------------------------------------------------------------------------

def _gram_schmidt(B: List[List[int]]) -> Tuple[List[List[Fraction]], List[List[Fraction]], List[Fraction]]:
    m = len(B)
    n = len(B[0])
    bstar = [[Fraction(0)] * n for _ in range(m)]
    mu = [[Fraction(0)] * m for _ in range(m)]
    norm = [Fraction(0)] * m
    for i in range(m):
        v = [Fraction(x) for x in B[i]]
        for j in range(i):
            if norm[j] == 0:
                raise ToolError("basis rows are linearly dependent; LLL requires an independent basis")
            dot = sum(Fraction(B[i][k]) * bstar[j][k] for k in range(n))
            mu[i][j] = dot / norm[j]
            v = [v[k] - mu[i][j] * bstar[j][k] for k in range(n)]
        bstar[i] = v
        norm[i] = sum(x * x for x in v)
    return bstar, mu, norm


def tool_lattice_lll(args: Dict[str, Any]) -> str:
    raw = args.get("basis")
    if not isinstance(raw, list) or not raw:
        raise ToolError("'basis' must be a non-empty array of integer row vectors")
    if len(raw) > MAX_LLL_DIM:
        raise ToolError("LLL dimension is limited to %d rows" % MAX_LLL_DIM)
    B: List[List[int]] = []
    width = None
    for i, row in enumerate(raw):
        if not isinstance(row, list) or not row:
            raise ToolError("basis row %d must be a non-empty array" % i)
        if len(row) > MAX_LLL_DIM:
            raise ToolError("basis vectors have too many coordinates (max %d)" % MAX_LLL_DIM)
        if width is None:
            width = len(row)
        elif len(row) != width:
            raise ToolError("all basis rows must have the same length")
        vals = []
        for j, v in enumerate(row):
            iv = _as_int(v, "basis[%d][%d]" % (i, j))
            if iv.bit_length() > 64:
                raise ToolError("basis entries must have at most 64 bits")
            vals.append(iv)
        B.append(vals)
    m = len(B)
    n = width if width is not None else 0
    if m > n:
        raise ToolError("LLL requires number of rows <= number of coordinates")
    delta_raw = args.get("delta", 0.75)
    if isinstance(delta_raw, bool) or not isinstance(delta_raw, (int, float)):
        raise ToolError("'delta' must be a number in (1/4, 1]")
    delta = Fraction(str(delta_raw))
    if not (Fraction(1, 4) < delta <= 1):
        raise ToolError("'delta' must satisfy 1/4 < delta <= 1")

    original = [row[:] for row in B]
    k = 1
    steps = 0
    while k < m:
        _, mu, norm = _gram_schmidt(B)
        for j in range(k - 1, -1, -1):
            if abs(mu[k][j]) > Fraction(1, 2):
                q = math.floor(mu[k][j] + Fraction(1, 2))
                if q:
                    B[k] = [B[k][c] - q * B[j][c] for c in range(n)]
                    _, mu, norm = _gram_schmidt(B)
        if norm[k] >= (delta - mu[k][k - 1] ** 2) * norm[k - 1]:
            k += 1
        else:
            B[k], B[k - 1] = B[k - 1], B[k]
            k = max(k - 1, 1)
        steps += 1
        if steps > 500000:
            raise ToolError("LLL iteration limit exceeded; try a smaller basis")
    _, mu, norm = _gram_schmidt(B)
    lines = ["# LLL-reduced basis", ""]
    lines.append("- rows: %d, coordinates: %d, delta = %s, iterations = %d" % (m, n, str(delta), steps))
    lines.append("- input basis:")
    for row in original:
        lines.append("  [%s]" % ", ".join(str(v) for v in row))
    lines.append("- reduced basis (rows):")
    for row in B:
        lines.append("  [%s]" % ", ".join(str(v) for v in row))
    lines.append("- squared Gram-Schmidt norms (approximate): %s" % ", ".join("%.6g" % float(v) for v in norm))
    if m == n:
        def det_int(M: List[List[int]]) -> int:
            # Exact determinant via Fraction Gaussian elimination.
            A = [[Fraction(v) for v in row] for row in M]
            sign = 1
            det = Fraction(1)
            for c in range(len(A)):
                piv = None
                for i in range(c, len(A)):
                    if A[i][c] != 0:
                        piv = i
                        break
                if piv is None:
                    return 0
                if piv != c:
                    A[c], A[piv] = A[piv], A[c]
                    sign = -sign
                det *= A[c][c]
                inv = Fraction(1) / A[c][c]
                for i in range(c + 1, len(A)):
                    if A[i][c] != 0:
                        factor = A[i][c] * inv
                        A[i] = [A[i][j] - factor * A[c][j] for j in range(len(A))]
            return sign * int(det)
        lines.append("- |det(input)| = %d; |det(reduced)| = %d" % (abs(det_int(original)), abs(det_int(B))))
    lines += [
        "",
        "Note: the reduced basis spans the same lattice as the input. LLL returns a short,",
        "nearly orthogonal basis; it does not solve SVP/CVP in general.",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Pure-math decomposition
# ---------------------------------------------------------------------------

def tool_decompose_problem(args: Dict[str, Any]) -> str:
    try:
        return decompose_data.build_decomposition(args)
    except ValueError as exc:
        raise ToolError(str(exc))


def tool_formalize_request(args: Dict[str, Any]) -> str:
    try:
        return formalize_data.build_request_card(args)
    except ValueError as exc:
        raise ToolError(str(exc))


def tool_lean_audit(args: Dict[str, Any]) -> str:
    try:
        return lean_data.build_lean_audit(args)
    except ValueError as exc:
        raise ToolError(str(exc))


def tool_lean_check(args: Dict[str, Any]) -> str:
    try:
        return lean_data.build_lean_check(args)
    except ValueError as exc:
        raise ToolError(str(exc))


# ---------------------------------------------------------------------------
# SAT solver (DPLL with unit propagation, bitset-based, exact up to a node limit)
# ---------------------------------------------------------------------------

def tool_sat_solve(args: Dict[str, Any]) -> str:
    raw = args.get("clauses")
    if not isinstance(raw, list):
        raise ToolError("'clauses' must be an array of clauses; each clause is an array of non-zero integers (DIMACS literal convention)")
    if len(raw) > 4096:
        raise ToolError("too many clauses (max 4096)")
    n = args.get("num_variables")
    if n is None:
        max_lit = 0
        for cl in raw:
            if isinstance(cl, list):
                for lit in cl:
                    if _is_int(lit):
                        max_lit = max(max_lit, abs(lit))
        n = max(1, max_lit)  # an empty clause is UNSAT even when no variables appear
    n = _as_int(n, "num_variables")
    if n < 1 or n > 64:
        raise ToolError("num_variables must be between 1 and 64")
    clauses: List[Tuple[int, int]] = []
    empty_clause = False
    for ci, cl in enumerate(raw):
        if not isinstance(cl, list):
            raise ToolError("clauses[%d] must be an array of literals" % ci)
        if not cl:
            empty_clause = True
            continue
        pos = 0
        neg = 0
        for lit in cl:
            lit = _as_int(lit, "clauses[%d] literal" % ci)
            if lit == 0 or abs(lit) > n:
                raise ToolError("clauses[%d] contains literal %d outside [-%d, -1] U [1, %d]" % (ci, lit, n, n))
            if lit > 0:
                pos |= 1 << (lit - 1)
            else:
                neg |= 1 << (-lit - 1)
        clauses.append((pos, neg))
    max_nodes = _as_int(args.get("max_nodes", 200000), "max_nodes")
    if max_nodes < 1 or max_nodes > 2000000:
        raise ToolError("max_nodes must be between 1 and 2000000")
    header = "# SAT solver (DPLL with unit propagation)\n\n- variables: %d; clauses given: %d" % (n, len(raw))
    if empty_clause:
        return header + "\n- result: UNSATISFIABLE (an empty clause is present)"
    all_mask = (1 << n) - 1
    stats = {"nodes": 0, "decisions": 0, "propagations": 0}
    aborted = [False]

    def propagate(tmask: int, fmask: int) -> Optional[Tuple[int, int]]:
        while True:
            changed = False
            for pos, neg in clauses:
                if (pos & tmask) or (neg & fmask):
                    continue
                un = (pos | neg) & ~(tmask | fmask)
                if un == 0:
                    return None
                if (un & (un - 1)) == 0:
                    if pos & un:
                        tmask |= un
                    else:
                        fmask |= un
                    stats["propagations"] += 1
                    changed = True
                    break
            if not changed:
                return tmask, fmask

    def solve(tmask: int, fmask: int) -> Optional[Tuple[int, int]]:
        if aborted[0]:
            return None
        stats["nodes"] += 1
        if stats["nodes"] > max_nodes:
            aborted[0] = True
            return None
        prop = propagate(tmask, fmask)
        if prop is None:
            return None
        tmask, fmask = prop
        assigned = tmask | fmask
        if assigned == all_mask:
            return tmask, fmask
        # Fail-first: branch on a variable from a shortest still-unsatisfied clause.
        best = 0
        best_w = None
        for pos, neg in clauses:
            if (pos & tmask) or (neg & fmask):
                continue
            un = (pos | neg) & ~assigned
            if not un:
                return None
            w = _popcount(un)
            if best_w is None or w < best_w:
                best_w = w
                best = un
                if w == 1:
                    break
        if best == 0:
            best = all_mask & ~assigned
        bit = best & -best
        stats["decisions"] += 1
        result = solve(tmask | bit, fmask)
        if aborted[0]:
            return None
        if result is not None:
            return result
        return solve(tmask, fmask | bit)

    model = solve(0, 0)
    if aborted[0]:
        raise ToolError("SAT search exceeded max_nodes=%d before deciding the instance; result unknown. Use a smaller instance or raise max_nodes." % max_nodes)
    lines = [header]
    if model is None:
        lines.append("- result: UNSATISFIABLE")
        lines.append("- the complete search tree was exhausted within the node limit (no satisfying assignment exists)")
    else:
        tmask, fmask = model
        true_vars = [v for v in range(1, n + 1) if tmask & (1 << (v - 1))]
        false_vars = [v for v in range(1, n + 1) if fmask & (1 << (v - 1))]
        lines.append("- result: SATISFIABLE")
        lines.append("- assignment: true = {%s}; false = {%s}" % (", ".join("x%d" % v for v in true_vars), ", ".join("x%d" % v for v in false_vars)))
        ok = True
        for pos, neg in clauses:
            if not ((pos & tmask) or (neg & fmask)):
                ok = False
                break
        lines.append("- verification against all clauses: %s" % ("passed" if ok else "FAILED"))
    lines.append("- search statistics: nodes=%d, decisions=%d, unit propagations=%d" % (stats["nodes"], stats["decisions"], stats["propagations"]))
    lines += [
        "",
        "Literal convention: +v means x_v is true, -v means x_v is false (DIMACS). SAT comes with a model; UNSAT means the whole search tree was exhausted within the node limit.",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Boolean polynomial systems (ANF over GF(2)), exact counting for n <= 16
# ---------------------------------------------------------------------------

_VAR_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _parse_anf_monomials(text: str, eq_index: int, var_index: Dict[str, int]) -> set:
    if not isinstance(text, str) or not text.strip():
        raise ToolError("equation %d must be a non-empty string" % eq_index)
    if len(text) > 2000:
        raise ToolError("equation %d is too long (max 2000 characters)" % eq_index)
    s = text.replace(" ", "").replace("**", "^").replace("^", "+").replace("\u2295", "+")
    monomials = set()
    for term in s.split("+"):
        if term == "":
            raise ToolError("equation %d has an empty term" % eq_index)
        if term == "0":
            continue
        if term == "1":
            mono: frozenset = frozenset()
        else:
            idxs = []
            for fac in term.split("*"):
                if fac not in var_index:
                    raise ToolError("equation %d uses unknown token '%s' (declared variables: %s)" % (eq_index, fac, ", ".join(var_index.keys())))
                idxs.append(var_index[fac])
            mono = frozenset(idxs)  # x*x = x (Boolean ring idempotence)
        if mono in monomials:
            monomials.remove(mono)
        else:
            monomials.add(mono)
    return monomials


def _monomial_text(mono: frozenset, variables: List[str]) -> str:
    if not mono:
        return "1"
    return "*".join(variables[i] for i in sorted(mono))


def tool_boolean_poly_solve(args: Dict[str, Any]) -> str:
    equations = args.get("equations")
    if not isinstance(equations, list) or not equations:
        raise ToolError("'equations' must be a non-empty array of ANF strings, e.g. ['x0*x1 + x2', 'x0 + 1']")
    if len(equations) > 64:
        raise ToolError("too many equations (max 64)")
    if not all(isinstance(e, str) for e in equations):
        raise ToolError("every equation must be a string")
    variables = args.get("variables")
    if variables is None:
        inferred: List[str] = []
        for eq in equations:
            for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", eq):
                if tok not in inferred:
                    inferred.append(tok)
        variables = inferred  # may stay empty for constant-only equations
    if not isinstance(variables, list) or not all(isinstance(v, str) and v for v in variables):
        raise ToolError("'variables' must be an array of variable names")
    if any(not _VAR_NAME_RE.match(v) for v in variables):
        raise ToolError("variable names must match [A-Za-z_][A-Za-z0-9_]*")
    if len(set(variables)) != len(variables):
        raise ToolError("variable names must be unique")
    if len(variables) > 16:
        raise ToolError("at most 16 variables are supported for exhaustive solution counting")
    n = len(variables)
    var_index = {name: i for i, name in enumerate(variables)}
    eq_monos = [_parse_anf_monomials(eq, i, var_index) for i, eq in enumerate(equations)]
    all_monos: List[frozenset] = []
    mono_index: Dict[frozenset, int] = {}
    for ms in eq_monos:
        for mono in ms:
            if mono not in mono_index:
                mono_index[mono] = len(all_monos)
                all_monos.append(mono)
    rows: List[int] = []
    for ms in eq_monos:
        row = 0
        for mono in ms:
            row |= 1 << mono_index[mono]
        rows.append(row)
    const_bit = (1 << mono_index[frozenset()]) if frozenset() in mono_index else 0
    basis: Dict[int, int] = {}
    independent: List[int] = []
    for row in rows:
        x = row
        while x:
            pb = x & -x
            if pb in basis:
                x ^= basis[pb]
            else:
                basis[pb] = x
                independent.append(x)
                break
    inconsistent = any(x == const_bit for x in independent) if const_bit else False

    mono_masks: List[int] = []
    for mono in all_monos:
        m = 0
        for vi in mono:
            m |= 1 << vi
        mono_masks.append(m)
    term_lists: List[List[int]] = []
    for row in independent:
        terms = [j for j in range(len(all_monos)) if (row >> j) & 1]
        term_lists.append(terms)
    max_solutions = _as_int(args.get("max_solutions", 8), "max_solutions")
    if max_solutions < 1 or max_solutions > 256:
        raise ToolError("max_solutions must be between 1 and 256")
    solution_count = 0
    solutions: List[int] = []
    if not inconsistent:
        for assign in range(1 << n):
            ok = True
            for terms in term_lists:
                acc = 0
                for j in terms:
                    if (assign & mono_masks[j]) == mono_masks[j]:
                        acc ^= 1
                if acc:
                    ok = False
                    break
            if ok:
                solution_count += 1
                if len(solutions) < max_solutions:
                    solutions.append(assign)

    lines = ["# Boolean polynomial system over GF(2) (ANF)", ""]
    lines.append("- variables (n = %d): %s" % (n, ", ".join(variables) if variables else "(none)"))
    lines.append("- input equations: %d; independent equations after GF(2) row reduction: %d" % (len(equations), len(independent)))
    lines.append("- reduced system (each line is an equation 'expression = 0'):")
    for row in independent:
        terms = [_monomial_text(all_monos[j], variables) for j in range(len(all_monos)) if (row >> j) & 1]
        lines.append("    " + " + ".join(terms) + " = 0")
    if inconsistent:
        lines.append("- reduction derived the equation 1 = 0")
    lines.append("- solution count over {0,1}^%d: %d (%s)" % (n, solution_count, "0 -> UNSATISFIABLE" if solution_count == 0 else "SATISFIABLE"))
    if solutions:
        lines.append("- first %d solution(s), as sets of true variables:" % len(solutions))
        for assign in solutions:
            true_vars = [variables[i] for i in range(n) if assign & (1 << i)]
            lines.append("    {%s}" % ", ".join(true_vars))
    lines += [
        "",
        "Conventions: '*' is AND, '+' is XOR (also accepted: '^'), '1' is the constant one; x*x = x. Equations are read as expression = 0.",
        "The count is exact and exhaustive over all 2^n assignments (n <= 16).",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# about
# ---------------------------------------------------------------------------

def tool_about(args: Dict[str, Any]) -> str:
    return "\n".join([
        "# CryptoMath — local cryptography mathematics toolkit",
        "",
        "Tools (dependency-free Python). Math tools are local and deterministic; the Lean tools run locally and depend on your installed Lean/Lake toolchain:",
        "- research_brief: structure a cryptography question into a formal research plan.",
        "- formalize_request: turn a natural-language request into a Research Request Card (restatement, object/context, missing information, operational-signal check, 3 faithful math reformulations, optional pure-math handoff prompt; withholds the handoff when operational signals are detected).",
        "- decompose_problem: split a question into 2-8 self-contained pure-math subproblems selected from area templates (symmetric, algebra, hash/MAC, public-key/lattice, protocol, side-channel, general), with a lifting plan and optional handoff prompts carrying a Scope header.",
        "- sat_solve: exact DPLL SAT solver for CNF with unit propagation (<= 64 variables, <= 4096 clauses, explicit node limit).",
        "- boolean_poly_solve: exact solution counting for Boolean polynomial systems in ANF over GF(2) (<= 16 variables), with linear row reduction of equations.",
        "- sbox_analysis: bijectivity, cycle structure, DDT, LAT, differential uniformity, linearity, nonlinearity, algebraic degree (n <= 8 bits).",
        "- boolean_analysis: ANF, algebraic degree, Walsh spectrum, nonlinearity, correlation immunity, resiliency, bent (n <= 8).",
        "- gf2_poly: add/mul/divmod/mod/gcd/egcd/powmod/mulmod/inv in GF(2)[x].",
        "- modular_arithmetic: powmod, gcd, egcd, invmod, CRT, primality, factorization (n <= 10^12), order, Legendre/Jacobi, bounded discrete log.",
        "- gf_linear_algebra: RREF, rank, determinant, inverse, kernel, solve over F_p (p prime, default 2).",
        "- lattice_lll: exact-arithmetic LLL on small integer bases (<= 16 dimensions, 64-bit entries).",
        "- lean_audit: static Lean 4 source audit (no toolchain needed): sorry/admit gaps, axiom/constant/unsafe/native_decide/#eval/run_cmd tokens, declaration counts, #print axioms targets, block-comment balance; not a proof checker.",
        "- lean_check: run a real Lean 4 / Lake check with a local toolchain if available (modes lean, lake-env-lean, lake-build; 5-120 s timeout; never installs Lean; runs only trusted files because Lean elaboration can execute code).",
        "",
        "Limits are deliberately small so that calls are fast and reproducible. Math tools use no network access. lean_audit reads only the .lean file or inline source you pass. lean_check runs your local lean/lake, which may read project files, toolchain and dependencies and (for lake build) write build artifacts; the server writes nothing itself and never installs Lean/Lake.",
    ])


# ---------------------------------------------------------------------------
# Tool registry
# ---------------------------------------------------------------------------

def _schema(properties: Dict[str, Any], required: Optional[List[str]] = None,
            one_of: Optional[List[Dict[str, Any]]] = None,
            all_of: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    schema: Dict[str, Any] = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    if one_of:
        schema["oneOf"] = one_of
    if all_of:
        schema["allOf"] = all_of
    return schema


POLY_INPUT = {
    "description": "Polynomial in GF(2)[x]: string like 'x^3 + x + 1', coefficient array low-to-high like [1,1,0,1], or integer bitmask.",
    "oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "integer", "enum": [0, 1]}}, {"type": "integer", "minimum": 0}],
}

TOOL_SPECS = [
    {
        "name": "research_brief",
        "description": "Turn a loose cryptography research question into a structured formal-research brief: question restatement, object and assumptions, claim type, proof/counterexample plan, reduced-parameter experiment plan, deliverables, and evidence labels. Use at the start of a theory task or when the claim is still vague.",
        "inputSchema": _schema({
            "question": {"type": "string", "description": "The research question or request."},
            "goal": {"type": "string", "enum": ["formalize", "prove", "disprove", "experiment", "explore", "survey"]},
            "primitive": {"type": "string", "description": "Exact primitive/construction under study (e.g. a 4-round SPN over F_2^32 with the stated S-box)."},
            "assumptions": {"type": "array", "items": {"type": "string"}, "description": "Model assumptions, e.g. independent round keys, random permutation, PRP advantage."},
            "parameters": {"type": "object", "description": "Named parameter values (block size, field, rounds, dimensions)."},
            "artifacts": {"type": "array", "items": {"type": "string"}, "description": "Paths or names of specifications/data provided in the workspace."},
        }, ["question"]),
    },
    {
        "name": "sbox_analysis",
        "description": "Exact analysis of a small S-box (permutation or function on 2..8 bits) from its lookup table: bijectivity, fixed points, cycle structure, DDT, differential uniformity, LAT, linearity, nonlinearity, and algebraic degree of coordinates (and of the inverse when bijective). Use for S-box design, differential/linear cryptanalysis, and toy-model experiments.",
        "inputSchema": _schema({
            "sbox": {"type": "array", "items": {"type": "integer"}, "description": "Lookup table S[0..N-1] of integers in [0,N-1], N = 2^n with 2 <= n <= 8."},
            "name": {"type": "string", "description": "Optional label."},
            "include_tables": {"type": "boolean", "description": "If true, include the full DDT and LAT tables (hex).", "default": False},
        }, ["sbox"]),
    },
    {
        "name": "boolean_analysis",
        "description": "Exact analysis of a Boolean function on 1..8 variables from its truth table: weight, balance, algebraic normal form, algebraic degree, Walsh spectrum, nonlinearity, correlation immunity order, resiliency, bentness. Use for S-box component analysis, filter functions, and provable Boolean-function properties.",
        "inputSchema": _schema({
            "truth_table": {"type": "array", "items": {"type": "integer", "enum": [0, 1]}, "description": "Truth table of length 2^n (2..256), entry i = f(bits of i), bit j of i is variable x_j."},
            "variables": {"type": "array", "items": {"type": "string"}, "description": "Optional variable names x0..x(n-1)."},
            "include_spectrum": {"type": "boolean", "description": "If true, include the full Walsh spectrum W[a].", "default": False},
        }, ["truth_table"]),
    },
    {
        "name": "gf2_poly",
        "description": "Arithmetic in GF(2)[x]: add, mul, divmod, mod, gcd, egcd, powmod, mulmod, inv. Use for AES-field / GF(2^m) arithmetic, LFSR characteristic polynomials, gcd/inverse computations, and polynomial identities.",
        "inputSchema": _schema({
            "operation": {"type": "string", "enum": ["add", "mul", "divmod", "mod", "gcd", "egcd", "powmod", "mulmod", "inv"]},
            "a": POLY_INPUT,
            "b": POLY_INPUT,
            "modulus": POLY_INPUT,
            "exponent": {"type": "integer", "minimum": 0, "description": "Non-negative exponent for powmod."},
        }, ["operation", "a"]),
    },
    {
        "name": "modular_arithmetic",
        "description": "Elementary number theory for toy-scale cryptography: powmod, gcd, egcd, invmod, CRT (including non-coprime moduli), primality test, factorization up to 10^12, multiplicative order, Legendre/Jacobi symbols, and bounded baby-step giant-step discrete log. Use for worked examples, sanity checks, and small-parameter experiments.",
        "inputSchema": _schema({
            "operation": {"type": "string", "enum": ["powmod", "gcd", "egcd", "invmod", "crt", "is_prime", "factor", "order", "legendre", "jacobi", "discrete_log"]},
            "a": {"type": "integer", "description": "First operand / base / generator / integer to factor or test."},
            "b": {"type": "integer", "description": "Second operand / target h for discrete_log."},
            "modulus": {"type": "integer", "description": "Modulus (must be positive; prime for discrete_log/legendre)."},
            "exponent": {"type": "integer", "minimum": 0},
            "residues": {"type": "array", "items": {"type": "integer"}},
            "moduli": {"type": "array", "items": {"type": "integer"}},
            "bound": {"type": "integer", "minimum": 1, "description": "Exclusive search bound for discrete_log (default p-1; ceil(sqrt(bound)) <= 300000)."},
        }, ["operation"]),
    },
    {
        "name": "gf_linear_algebra",
        "description": "Exact linear algebra over the prime field F_p: RREF, rank, determinant, inverse, nullspace, and linear-system solving (particular solution + nullspace). Default modulus is 2. Use for linear layers, trail-propagation matrices, linear approximations, and algebraic sanity checks.",
        "inputSchema": _schema({
            "operation": {"type": "string", "enum": ["rref", "rank", "det", "inverse", "kernel", "solve"]},
            "matrix": {"type": "array", "items": {"type": "array", "items": {"type": "integer"}}, "description": "Matrix rows; entries are reduced modulo p."},
            "modulus": {"type": "integer", "description": "Prime modulus (default 2).", "default": 2},
            "rhs": {"type": "array", "items": {"type": "integer"}, "description": "Right-hand side for operation 'solve'."},
        }, ["operation", "matrix"]),
    },
    {
        "name": "lattice_lll",
        "description": "LLL-reduce a small integer lattice basis using exact-rational Gram-Schmidt and the Lovasz condition (default delta=0.75). Use for lattice-based cryptography theory, toy lattice experiments, and exploring short vectors. Dimension limited to 16 rows, 64-bit entries; output is a reduced basis of the same lattice.",
        "inputSchema": _schema({
            "basis": {"type": "array", "items": {"type": "array", "items": {"type": "integer"}}, "description": "Basis rows (m rows, n coordinates, m <= n) of integers."},
            "delta": {"type": "number", "description": "LLL parameter in (0.25, 1]; default 0.75.", "default": 0.75},
        }, ["basis"]),
    },
    {
        "name": "formalize_request",
        "description": "Turn a natural-language cryptography/math request into a Research Request Card: restatement (area + inferred goal), object and user-provided context, possible missing information, a keyword-level operational-signal check, and 3 faithful mathematical reformulations. If operational/real-target wording is detected, it flags the wording, gives no operational steps, and withholds the handoff prompt. It never advises hiding intent. When allowed, the handoff prompt is a self-contained pure-mathematics problem with a scope line.",
        "inputSchema": _schema({
            "request": {"type": "string", "maxLength": 6000, "description": "The user's natural-language request (max 6000 characters)."},
            "context": {"type": "string", "maxLength": 1000, "description": "Optional truthful research context (own design / public algorithm / toy model etc.; max 1000 characters)."},
            "area": {"type": "string", "enum": ["auto", "symmetric", "algebra", "hash_mac", "public_key", "protocol", "side_channel", "general"], "description": "Template area; 'auto' detects it from keywords."},
            "goal": {"type": "string", "enum": ["auto", "formalize", "prove", "disprove", "compute", "construct", "bound", "explore"], "description": "Requested output type; 'auto' infers it from the request (experiment wording maps to explore)."},
            "handoff": {"type": "boolean", "default": True, "description": "If true and no operational signals are detected, append a self-contained pure-math handoff prompt."},
        }, ["request"]),
    },
    {
        "name": "decompose_problem",
        "description": "Split a cryptography research question into 2-8 self-contained pure-mathematics subproblems chosen from area templates (symmetric, algebra, hash/MAC, public-key/lattice, protocol, side-channel, general). Each subproblem has a precise statement, assumptions, method, acceptance criteria and suggested cryptomath tools; the output also includes a lifting plan back to the original question and optional self-contained handoff prompts for another mathematical solver. Every handoff card carries a Scope header; pass `scope` to add your research boundary verbatim. Use when a question is stuck, broad, or needs to be recast as precise math.",
        "inputSchema": _schema({
            "question": {"type": "string", "description": "The research question or stuck subproblem (max 6000 characters)."},
            "area": {"type": "string", "enum": ["auto", "symmetric", "algebra", "hash_mac", "public_key", "protocol", "side_channel", "general"], "description": "Template area; 'auto' detects it from keywords."},
            "goal": {"type": "string", "enum": ["formalize", "prove", "disprove", "compute", "construct", "bound", "explore"], "description": "What kind of mathematical output is requested (default explore)."},
            "primitive": {"type": "string", "description": "Optional object under study (exact primitive/construction), copied into the handoff cards."},
            "parameters": {"type": "object", "description": "Named parameter values, copied into the handoff cards."},
            "max_subproblems": {"type": "integer", "minimum": 2, "maximum": 8, "default": 5},
            "handoff": {"type": "boolean", "default": True, "description": "If true, append self-contained pure-math handoff prompts."},
            "scope": {"type": "string", "maxLength": 500, "description": "Optional single-line scope/boundary statement (e.g. own toy construction, pure math only; no newlines or triple backticks). Copied verbatim into the header and every handoff card. Default: pure-mathematics / theoretical analysis only."},
        }, ["question"]),
    },
    {
        "name": "sat_solve",
        "description": "Solve a CNF SAT instance exactly with DPLL + unit propagation (deterministic). Literals use DIMACS integers (+v true, -v false). Returns SAT with a verified model, UNSAT after exhausting the search tree, or an explicit 'unknown' error if the node limit is exceeded. Limits: 64 variables, 4096 clauses, default 200000 nodes.",
        "inputSchema": _schema({
            "num_variables": {"type": "integer", "minimum": 1, "maximum": 64, "description": "Number of variables (inferred from the largest literal if omitted)."},
            "clauses": {"type": "array", "items": {"type": "array", "items": {"type": "integer"}}, "description": "CNF clauses as arrays of signed variable indices, e.g. [[1, -2], [2, 3]]."},
            "max_nodes": {"type": "integer", "minimum": 1, "maximum": 2000000, "default": 200000},
        }, ["clauses"]),
    },
    {
        "name": "boolean_poly_solve",
        "description": "Solve a system of Boolean polynomial equations in algebraic normal form (ANF) over GF(2), exactly. Each equation is a string like 'x0*x1 + x2 + 1' read as expression = 0 ('+' is XOR, '*' is AND, x*x = x). The system is row-reduced GF(2)-linearly in the monomials; all solutions over {0,1}^n are then counted exhaustively (n <= 16) and the first solutions are returned. Reports UNSAT if reduction derives 1 = 0.",
        "inputSchema": _schema({
            "equations": {"type": "array", "items": {"type": "string"}, "description": "ANF equations, each read as expression = 0, e.g. ['x0*x1 + x2', 'x0 + x2 + 1']."},
            "variables": {"type": "array", "items": {"type": "string"}, "description": "Optional ordered variable names; inferred from the equations if omitted."},
            "max_solutions": {"type": "integer", "minimum": 1, "maximum": 256, "default": 8},
        }, ["equations"]),
    },
    {
        "name": "lean_audit",
        "description": "Static audit of Lean 4 source (no Lean toolchain needed): flags sorry/admit proof gaps and axiom/constant/unsafe/native_decide/#eval/run_cmd tokens, counts declarations, lists #print axioms targets, and checks block-comment balance. Regex/line based, so it may match words inside comments or strings; it is NOT a proof checker. Use it before/after lean_check and include #print axioms <theorem> in the file.",
        "inputSchema": _schema({
            "file": {"type": "string", "description": "Path to a .lean file (provide exactly one of file or source; file <= 1,000,000 bytes)."},
            "source": {"type": "string", "maxLength": 200000, "description": "Inline Lean 4 source (provide exactly one of file or source; <= 200,000 chars)."},
        }, one_of=[{"required": ["file"]}, {"required": ["source"]}]),
    },
    {
        "name": "lean_check",
        "description": "Run a real Lean 4 / Lake check when a local toolchain is available. Modes: lean (lean <file>), lake-env-lean (lake env lean <file> in project_root), lake-build (lake build in project_root). Discovers lean/lake from explicit args, CRYPTOMATH_LEAN_BIN/LEAN_BIN/CRYPTOMATH_LAKE_BIN/LAKE_BIN, PATH, ~/.elan/bin; never installs Lean/Mathlib; timeout 5-120 s (process tree is killed on timeout); output capped at 20,000 chars; no shell is used (Windows .cmd/.bat wrappers are rejected — point to the real lean.exe/lake.exe; a .py file passed as lean_bin/lake_bin is run with the current Python interpreter for tests/local wrappers). Lean elaboration can execute code (#eval, custom elaborators, run_cmd): run only trusted files. Exit code 0 alone does not rule out sorry or extra axioms: also run lean_audit and inspect #print axioms output.",
        "inputSchema": _schema({
            "file": {"type": "string", "description": "Path to the .lean file to check."},
            "mode": {"type": "string", "enum": ["lean", "lake-env-lean", "lake-build"], "default": "lean", "description": "lean: standalone file; lake-env-lean: single file in the Lake project environment; lake-build: build the whole Lake project."},
            "project_root": {"type": "string", "description": "Lake project root (directory containing lakefile.lean or lakefile.toml); required for lake-env-lean and lake-build."},
            "lean_bin": {"type": "string", "maxLength": 500, "description": "Optional path/command for the lean executable (real .exe or a .py wrapper; .cmd/.bat are rejected; default: CRYPTOMATH_LEAN_BIN, LEAN_BIN, PATH, ~/.elan/bin)."},
            "lake_bin": {"type": "string", "maxLength": 500, "description": "Optional path/command for the lake executable (real .exe or a .py wrapper; .cmd/.bat are rejected; default: CRYPTOMATH_LAKE_BIN, LAKE_BIN, sibling of an explicit/env lean hint, PATH, ~/.elan/bin)."},
            "timeout_sec": {"type": "integer", "minimum": 5, "maximum": 120, "default": 30},
        }, ["file"], all_of=[{"if": {"properties": {"mode": {"enum": ["lake-env-lean", "lake-build"]}}, "required": ["mode"]}, "then": {"required": ["project_root"]}}]),
    },
    {
        "name": "about",
        "description": "List the CryptoMath tools, their mathematical scope, and parameter limits.",
        "inputSchema": _schema({}),
    },
]

_READ_ONLY_TOOL_NAMES = {
    "research_brief", "formalize_request", "decompose_problem", "sat_solve",
    "boolean_poly_solve", "sbox_analysis", "boolean_analysis", "gf2_poly",
    "modular_arithmetic", "gf_linear_algebra", "lattice_lll", "lean_audit", "about",
}
for _tool_spec in TOOL_SPECS:
    _tool_spec["annotations"] = {
        "readOnlyHint": _tool_spec["name"] in _READ_ONLY_TOOL_NAMES,
        "destructiveHint": False,
        "openWorldHint": False,
    }

TOOLS = {
    "research_brief": tool_research_brief,
    "formalize_request": tool_formalize_request,
    "decompose_problem": tool_decompose_problem,
    "sat_solve": tool_sat_solve,
    "boolean_poly_solve": tool_boolean_poly_solve,
    "sbox_analysis": tool_sbox_analysis,
    "boolean_analysis": tool_boolean_analysis,
    "gf2_poly": tool_gf2_poly,
    "modular_arithmetic": tool_modular_arithmetic,
    "gf_linear_algebra": tool_gf_linear_algebra,
    "lattice_lll": tool_lattice_lll,
    "lean_audit": tool_lean_audit,
    "lean_check": tool_lean_check,
    "about": tool_about,
}


# ---------------------------------------------------------------------------
# MCP stdio transport
# ---------------------------------------------------------------------------

def _send(message: Dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _text_result(text: str, is_error: bool = False) -> Dict[str, Any]:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def handle_message(message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    method = message.get("method")
    mid = message.get("id")
    params = message.get("params") or {}
    if method == "initialize":
        proto = params.get("protocolVersion") or PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0",
            "id": mid,
            "result": {
                "protocolVersion": proto,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": "Local exact mathematics toolkit for cryptography research. Prefer toy-scale exact computations, state parameters, and separate proofs from empirical evidence.",
            },
        }
    if method == "notifications/initialized" or method == "notifications/cancelled":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOL_SPECS}}
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if name not in TOOLS:
            return {"jsonrpc": "2.0", "id": mid, "result": _text_result("Unknown tool: %s" % name, True)}
        if not isinstance(arguments, dict):
            return {"jsonrpc": "2.0", "id": mid, "result": _text_result("Tool arguments must be an object", True)}
        try:
            text = TOOLS[name](arguments)
            return {"jsonrpc": "2.0", "id": mid, "result": _text_result(text)}
        except ToolError as exc:
            return {"jsonrpc": "2.0", "id": mid, "result": _text_result("Error: %s" % exc, True)}
        except Exception as exc:  # defensive: never crash the server on a bad call
            return {"jsonrpc": "2.0", "id": mid, "result": _text_result("Internal error (%s): %s" % (type(exc).__name__, exc), True)}
    if mid is None:
        return None
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "Method not found: %s" % method}}


def main() -> None:
    # MCP stdio messages are UTF-8 JSON regardless of the Windows locale code page.
    try:
        sys.stdin.reconfigure(encoding="utf-8")
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except Exception:
            _send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            continue
        if not isinstance(message, dict):
            _send({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}})
            continue
        try:
            response = handle_message(message)
        except Exception as exc:
            if message.get("id") is not None:
                _send({"jsonrpc": "2.0", "id": message.get("id"), "error": {"code": -32603, "message": "Internal error: %s" % exc}})
            continue
        if response is not None:
            _send(response)


if __name__ == "__main__":
    main()
