#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CryptoMath MCP server (stdio, dependency-free).

Exact, small-scale mathematical tools for cryptography research:
  research_brief, sbox_analysis, boolean_analysis, gf2_poly,
  modular_arithmetic, gf_linear_algebra, lattice_lll, about.

All computation is local and deterministic. Parameter limits are explicit
so that every tool call stays cheap and reproducible.
"""
from __future__ import annotations

import json
import math
import sys
from fractions import Fraction
from typing import Any, Dict, List, Optional, Tuple

SERVER_NAME = "cryptomath"
SERVER_VERSION = "1.0.0"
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
# about
# ---------------------------------------------------------------------------

def tool_about(args: Dict[str, Any]) -> str:
    return "\n".join([
        "# CryptoMath — local cryptography mathematics toolkit",
        "",
        "Tools (all local, deterministic, dependency-free Python):",
        "- research_brief: structure a cryptography question into a formal research plan.",
        "- sbox_analysis: bijectivity, cycle structure, DDT, LAT, differential uniformity, linearity, nonlinearity, algebraic degree (n <= 8 bits).",
        "- boolean_analysis: ANF, algebraic degree, Walsh spectrum, nonlinearity, correlation immunity, resiliency, bent (n <= 8).",
        "- gf2_poly: add/mul/divmod/mod/gcd/egcd/powmod/mulmod/inv in GF(2)[x].",
        "- modular_arithmetic: powmod, gcd, egcd, invmod, CRT, primality, factorization (n <= 10^12), order, Legendre/Jacobi, bounded discrete log.",
        "- gf_linear_algebra: RREF, rank, determinant, inverse, kernel, solve over F_p (p prime, default 2).",
        "- lattice_lll: exact-arithmetic LLL on small integer bases (<= 16 dimensions, 64-bit entries).",
        "",
        "Limits are deliberately small so that calls are fast and reproducible. No network access;",
        "no files are read or written by the server.",
    ])


# ---------------------------------------------------------------------------
# Tool registry
# ---------------------------------------------------------------------------

def _schema(properties: Dict[str, Any], required: Optional[List[str]] = None) -> Dict[str, Any]:
    schema: Dict[str, Any] = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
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
        "name": "about",
        "description": "List the CryptoMath tools, their mathematical scope, and parameter limits.",
        "inputSchema": _schema({}),
    },
]

TOOLS = {
    "research_brief": tool_research_brief,
    "sbox_analysis": tool_sbox_analysis,
    "boolean_analysis": tool_boolean_analysis,
    "gf2_poly": tool_gf2_poly,
    "modular_arithmetic": tool_modular_arithmetic,
    "gf_linear_algebra": tool_gf_linear_algebra,
    "lattice_lll": tool_lattice_lll,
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
