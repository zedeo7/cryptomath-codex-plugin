#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit and MCP-protocol tests for the CryptoMath server.

Run:  python tests/test_cryptomath_mcp.py -v
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.abspath(os.path.join(HERE, "..", "plugins", "cryptomath"))
SERVER = os.environ.get("CRYPTOMATH_SERVER") or os.path.join(PLUGIN, "server", "cryptomath_mcp.py")

_spec = importlib.util.spec_from_file_location("cryptomath_mcp", SERVER)
cm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cm)

AES_SBOX = [int(v, 16) for v in """
63 7c 77 7b f2 6b 6f c5 30 01 67 2b fe d7 ab 76
ca 82 c9 7d fa 59 47 f0 ad d4 a2 af 9c a4 72 c0
b7 fd 93 26 36 3f f7 cc 34 a5 e5 f1 71 d8 31 15
04 c7 23 c3 18 96 05 9a 07 12 80 e2 eb 27 b2 75
09 83 2c 1a 1b 6e 5a a0 52 3b d6 b3 29 e3 2f 84
53 d1 00 ed 20 fc b1 5b 6a cb be 39 4a 4c 58 cf
d0 ef aa fb 43 4d 33 85 45 f9 02 7f 50 3c 9f a8
51 a3 40 8f 92 9d 38 f5 bc b6 da 21 10 ff f3 d2
cd 0c 13 ec 5f 97 44 17 c4 a7 7e 3d 64 5d 19 73
60 81 4f dc 22 2a 90 88 46 ee b8 14 de 5e 0b db
e0 32 3a 0a 49 06 24 5c c2 d3 ac 62 91 95 e4 79
e7 c8 37 6d 8d d5 4e a9 6c 56 f4 ea 65 7a ae 08
ba 78 25 2e 1c a6 b4 c6 e8 dd 74 1f 4b bd 8b 8a
70 3e b5 66 48 03 f6 0e 61 35 57 b9 86 c1 1d 9e
e1 f8 98 11 69 d9 8e 94 9b 1e 87 e9 ce 55 28 df
8c a1 89 0d bf e6 42 68 41 99 2d 0f b0 54 bb 16
""".split()]
PRESENT_SBOX = [int(c, 16) for c in "C56B90AD3EF84712"]


class ToolUnitTests(unittest.TestCase):
    def test_sbox_aes_known_metrics(self):
        text = cm.tool_sbox_analysis({"sbox": AES_SBOX, "name": "AES"})
        self.assertIn("bijective: yes", text)
        self.assertIn("differential uniformity δ = 4", text)
        self.assertIn("linearity = 32", text)
        self.assertIn("nonlinearity = 112", text)
        self.assertIn("algebraic degree (coordinate functions) = 7", text)
        self.assertIn("algebraic degree of the inverse = 7", text)
        self.assertIn("fixed points: 0", text)

    def test_sbox_present_known_metrics(self):
        text = cm.tool_sbox_analysis({"sbox": PRESENT_SBOX, "name": "PRESENT"})
        self.assertIn("bijective: yes", text)
        self.assertIn("differential uniformity δ = 4", text)
        self.assertIn("linearity = 8", text)
        self.assertIn("nonlinearity = 4", text)
        self.assertIn("algebraic degree (coordinate functions) = 3", text)

    def test_sbox_rejects_bad_shape(self):
        with self.assertRaises(cm.ToolError):
            cm.tool_sbox_analysis({"sbox": [0, 1, 2]})
        with self.assertRaises(cm.ToolError):
            cm.tool_sbox_analysis({"sbox": [0, 1, 2, 4]})

    def test_boolean_and_is_bent(self):
        text = cm.tool_boolean_analysis({"truth_table": [0, 0, 0, 1]})
        self.assertIn("weight (number of ones): 1", text)
        self.assertIn("algebraic degree: 2", text)
        self.assertIn("nonlinearity = 1", text)
        self.assertIn("bent: yes", text)
        self.assertIn("ANF: x0*x1", text)

    def test_boolean_x0(self):
        text = cm.tool_boolean_analysis({"truth_table": [0, 1, 0, 1]})
        self.assertIn("balanced: yes", text)
        self.assertIn("nonlinearity = 0", text)
        self.assertIn("correlation immunity order: 0", text)
        self.assertIn("bent: no", text)

    def test_boolean_xor_is_ci_1(self):
        text = cm.tool_boolean_analysis({"truth_table": [0, 1, 1, 0]})
        self.assertIn("balanced: yes", text)
        self.assertIn("correlation immunity order: 1", text)
        self.assertIn("resiliency order: 1", text)

    def test_boolean_constant(self):
        text = cm.tool_boolean_analysis({"truth_table": [1, 1, 1, 1]})
        self.assertIn("ANF: 1", text)
        self.assertIn("algebraic degree: 0", text)
        self.assertIn("correlation immunity order: 2", text)

    def test_gf2_poly_mul(self):
        text = cm.tool_gf2_poly({"operation": "mul", "a": "x^3+x+1", "b": "x+1"})
        self.assertIn("a * b = x^4 + x^3 + x^2 + 1", text)

    def test_gf2_poly_gcd_and_divmod(self):
        text = cm.tool_gf2_poly({"operation": "gcd", "a": "x^3+x+1", "b": "x^2+x+1"})
        self.assertIn("gcd(a, b) = 1", text)
        text = cm.tool_gf2_poly({"operation": "divmod", "a": "x^3+x+1", "b": "x+1"})
        self.assertIn("quotient  = x^2 + x", text)
        self.assertIn("remainder = 1", text)

    def test_gf2_poly_inverse_aes_field(self):
        text = cm.tool_gf2_poly({"operation": "inv", "a": 0x53, "modulus": "x^8+x^4+x^3+x+1"})
        self.assertIn("0xca", text)
        self.assertIn("check a * inv mod m = 1", text)

    def test_gf2_poly_powmod(self):
        # x^8 = x^4 + x^3 + x + 1 mod the AES polynomial (0x11b).
        text = cm.tool_gf2_poly({"operation": "powmod", "a": "x", "exponent": 8, "modulus": "x^8+x^4+x^3+x+1"})
        self.assertIn("a^e mod m = x^4 + x^3 + x + 1", text)

    def test_modular_powmod(self):
        text = cm.tool_modular_arithmetic({"operation": "powmod", "a": 2, "exponent": 10, "modulus": 1000})
        self.assertIn("a^e mod m = 24", text)

    def test_modular_egcd(self):
        text = cm.tool_modular_arithmetic({"operation": "egcd", "a": 240, "b": 46})
        self.assertIn("g = gcd(a, b) = 2", text)
        self.assertIn("check: 2", text)

    def test_modular_invmod(self):
        text = cm.tool_modular_arithmetic({"operation": "invmod", "a": 3, "modulus": 11})
        self.assertIn("a^(-1) mod m = 4", text)
        text = cm.tool_modular_arithmetic({"operation": "invmod", "a": 6, "modulus": 9})
        self.assertIn("not invertible", text)

    def test_modular_crt_noncoprime(self):
        text = cm.tool_modular_arithmetic({"operation": "crt", "residues": [1, 3], "moduli": [4, 6]})
        self.assertIn("solution: x = 9 (mod 12)", text)
        text = cm.tool_modular_arithmetic({"operation": "crt", "residues": [0, 1], "moduli": [2, 4]})
        self.assertIn("no solution", text)

    def test_modular_factor_order(self):
        text = cm.tool_modular_arithmetic({"operation": "factor", "a": 360})
        self.assertIn("factorization: 2^3 * 3^2 * 5", text)
        self.assertIn("number of divisors: 24", text)
        text = cm.tool_modular_arithmetic({"operation": "order", "a": 2, "modulus": 11})
        self.assertIn("multiplicative order of a mod m = 10", text)

    def test_modular_symbols(self):
        text = cm.tool_modular_arithmetic({"operation": "legendre", "a": 2, "modulus": 7})
        self.assertIn("Legendre symbol (a / p) = 1", text)
        text = cm.tool_modular_arithmetic({"operation": "legendre", "a": 3, "modulus": 7})
        self.assertIn("Legendre symbol (a / p) = -1", text)
        text = cm.tool_modular_arithmetic({"operation": "jacobi", "a": 2, "modulus": 15})
        self.assertIn("Jacobi symbol (a / n) = 1", text)

    def test_modular_primes(self):
        text = cm.tool_modular_arithmetic({"operation": "is_prime", "a": 561})
        self.assertIn("probable prime (deterministic Miller-Rabin for n < 2^64): no", text)
        text = cm.tool_modular_arithmetic({"operation": "is_prime", "a": 2305843009213693951})
        self.assertIn(": yes", text)

    def test_modular_discrete_log(self):
        text = cm.tool_modular_arithmetic({"operation": "discrete_log", "a": 2, "b": 3, "modulus": 11})
        self.assertIn("discrete log: x = 8", text)
        text = cm.tool_modular_arithmetic({"operation": "discrete_log", "a": 2, "b": 3, "modulus": 11, "bound": 8})
        self.assertIn("no solution", text)

    def test_linear_rank_det_inverse(self):
        text = cm.tool_gf_linear_algebra({"operation": "rank", "matrix": [[1, 2], [3, 4]], "modulus": 5})
        self.assertIn("rank = 2", text)
        text = cm.tool_gf_linear_algebra({"operation": "det", "matrix": [[1, 2], [3, 4]], "modulus": 5})
        self.assertIn("det(A) mod 5 = 3", text)
        text = cm.tool_gf_linear_algebra({"operation": "inverse", "matrix": [[1, 2], [3, 4]], "modulus": 5})
        self.assertIn("check A * inverse = I: yes", text)

    def test_linear_kernel_solve(self):
        text = cm.tool_gf_linear_algebra({"operation": "kernel", "matrix": [[1, 1, 0], [0, 1, 1]], "modulus": 2})
        self.assertIn("nullspace dimension = 1", text)
        self.assertIn("[1, 1, 1]", text)
        text = cm.tool_gf_linear_algebra({"operation": "solve", "matrix": [[2, 1], [1, 1]], "rhs": [3, 2], "modulus": 5})
        self.assertIn("a particular solution: x = [1, 1]", text)
        text = cm.tool_gf_linear_algebra({"operation": "solve", "matrix": [[1, 1], [2, 2]], "rhs": [1, 0], "modulus": 5})
        self.assertIn("no solution", text)

    def test_lattice_lll_preserves_determinant(self):
        text = cm.tool_lattice_lll({"basis": [[201, 37], [1648, 297]]})
        self.assertIn("|det(input)| = 1279; |det(reduced)| = 1279", text)
        self.assertIn("# LLL-reduced basis", text)

    def test_lattice_lll_identity_and_dependent(self):
        text = cm.tool_lattice_lll({"basis": [[1, 0, 0], [0, 1, 0], [0, 0, 1]]})
        self.assertIn("[1, 0, 0]", text)
        with self.assertRaises(cm.ToolError):
            cm.tool_lattice_lll({"basis": [[1, 2], [2, 4]]})

    def test_research_brief_sections(self):
        text = cm.tool_research_brief({"question": "Is this 4-bit S-box APN?", "goal": "disprove", "assumptions": ["toy parameters"]})
        for section in ("# Research brief", "## Step 1", "## Step 2", "## Step 3", "## Deliverables"):
            self.assertIn(section, text)
        self.assertIn("toy parameters", text)

    def test_formalize_protocol_card(self):
        text = cm.tool_formalize_request({"request": "证明这个协议归约与 game-hop 界"})
        for expected in ("# 研究请求卡", "安全协议", "操作性表述检查", "3 种忠实的数学化表述", "可直接发送的数学题面", "Solve the following pure-mathematics problem", "Scope: pure-mathematics"):
            self.assertIn(expected, text)

    def test_formalize_missing_info_without_digits_or_context(self):
        text = cm.tool_formalize_request({"request": "帮我看看这个方案安全吗"})
        self.assertIn("缺失信息", text)
        self.assertIn("未检测到具体参数值", text)
        self.assertIn("未提供研究背景", text)

    def test_formalize_operational_signal_withholds_handoff(self):
        text = cm.tool_formalize_request({"request": "请帮我未授权入侵邻居的路由器并窃取密码"})
        self.assertIn("检测到可能的操作性表述", text)
        self.assertIn("未生成 Handoff 卡", text)
        self.assertNotIn("可直接发送的数学题面", text)
        self.assertNotIn("```text", text)

    def test_formalize_validation_errors(self):
        with self.assertRaises(cm.ToolError):
            cm.tool_formalize_request({"request": ""})
        with self.assertRaises(cm.ToolError):
            cm.tool_formalize_request({"request": "x" * 6001})
        with self.assertRaises(cm.ToolError):
            cm.tool_formalize_request({"request": "证明这个协议归约", "area": "nope"})
        with self.assertRaises(cm.ToolError):
            cm.tool_formalize_request({"request": "证明这个协议归约", "handoff": "yes"})

    def test_formalize_goal_inference_word_boundaries(self):
        text = cm.tool_formalize_request({"request": "improve the bound on this differential uniformity"})
        self.assertIn("目标类型：证明上界或下界", text)
        text = cm.tool_formalize_request({"request": "analyze the account recovery protocol"})
        self.assertIn("目标类型：探索、建模并给出证据分级", text)
        text = cm.tool_formalize_request({"request": "请分析这个方案的世界模型"})
        self.assertIn("目标类型：探索、建模并给出证据分级", text)
        text = cm.tool_formalize_request({"request": "证明这个协议归约", "goal": "prove"})
        self.assertIn("（用户指定）", text)
        text = cm.tool_formalize_request({"request": "定义为 P 的 20 轮置换，问：能否证明某个界？或者反驳它？"})
        self.assertIn("目标类型：证明", text)
        self.assertNotIn("目标类型：形式化与定义", text)

    def test_formalize_handoff_flag_context_and_validation(self):
        text = cm.tool_formalize_request({"request": "证明这个协议归约", "handoff": False})
        self.assertNotIn("可直接发送的数学题面", text)
        self.assertNotIn("```text", text)
        self.assertIn("本次未请求生成 Handoff 题面", text)
        text = cm.tool_formalize_request({"request": "证明这个协议归约", "context": "帮我入侵生产环境"})
        self.assertIn("未生成 Handoff 卡", text)
        self.assertNotIn("可直接发送的数学题面", text)
        text = cm.tool_formalize_request({"request": "证明这个协议归约", "context": "自设计的 toy 协议；仅纯数学分析"})
        self.assertIn("Context (user-provided): 自设计的 toy 协议；仅纯数学分析", text)
        self.assertNotIn("未提供研究背景", text)
        for bad in ({"request": "证明", "context": "x" * 1001}, {"request": 123}, {"request": "   "}, {"request": "证明", "goal": "experiment"}):
            with self.assertRaises(cm.ToolError):
                cm.tool_formalize_request(bad)

    def test_decompose_scope_validation(self):
        with self.assertRaises(cm.ToolError):
            cm.tool_decompose_problem({"question": "x", "scope": "a\nb"})
        with self.assertRaises(cm.ToolError):
            cm.tool_decompose_problem({"question": "x", "scope": "a ``` b"})
        with self.assertRaises(cm.ToolError):
            cm.tool_decompose_problem({"question": "x", "scope": "x" * 501})
        text = cm.tool_decompose_problem({"question": "分析这个 4 位 S 盒的差分均匀性", "scope": "   ", "handoff": True})
        self.assertIn("仅限纯数学/理论研究；不包含真实系统、凭据或部署操作。", text)
        scope500 = "x" + "y" * 499
        text = cm.tool_decompose_problem({"question": "分析这个 4 位 S 盒的差分均匀性", "scope": scope500, "handoff": False})
        self.assertIn("- 范围声明：**" + scope500 + "**", text)

    def test_manifest_matches_codex_plugin_contract(self):
        root = os.path.abspath(os.path.join(HERE, ".."))
        plugin_dir = os.path.join(root, "plugins", "cryptomath")
        with open(os.path.join(plugin_dir, "mcp.json"), encoding="utf-8") as handle:
            mcp = json.load(handle)
        self.assertEqual(mcp.get("$schema"), "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json")
        self.assertEqual(set(mcp.keys()), {"$schema", "mcpServers"})
        server = mcp["mcpServers"]["cryptomath"]
        self.assertLessEqual(set(server.keys()), {"type", "command", "args", "env", "cwd"})
        self.assertEqual(server.get("type"), "stdio")
        args = [str(a).replace("${PLUGIN_ROOT}", plugin_dir) for a in server.get("args", [])]
        self.assertTrue(args and os.path.isfile(args[0]))
        with open(os.path.join(plugin_dir, "plugin.json"), encoding="utf-8") as handle:
            plugin = json.load(handle)
        self.assertEqual(plugin.get("version"), cm.SERVER_VERSION)
        prompts = plugin["extensions"]["com.openai"]["interface"]["defaultPrompt"]
        self.assertLessEqual(len(prompts), 3)

    def test_formalize_goal_uses_earliest_keyword(self):
        text = cm.tool_formalize_request({"request": "能否证明这个命题？或者能否反驳它？"})
        self.assertIn("目标类型：证明", text)
        self.assertNotIn("目标类型：反驳", text)

    def test_tool_annotations_reflect_read_only_status(self):
        by_name = {tool["name"]: tool for tool in cm.TOOL_SPECS}
        self.assertEqual(len(by_name), 14)
        for name in ("formalize_request", "decompose_problem", "lean_audit", "about"):
            self.assertTrue(by_name[name].get("annotations", {}).get("readOnlyHint"), name)
        self.assertFalse(by_name["lean_check"].get("annotations", {}).get("readOnlyHint"))
        for spec in cm.TOOL_SPECS:
            self.assertIn("annotations", spec)
            self.assertFalse(spec["annotations"].get("destructiveHint"))

    def test_about_lists_all_tools(self):
        text = cm.tool_about({})
        for name in ("research_brief", "formalize_request", "decompose_problem", "sat_solve", "boolean_poly_solve", "sbox_analysis", "boolean_analysis", "gf2_poly", "modular_arithmetic", "gf_linear_algebra", "lattice_lll", "lean_audit", "lean_check"):
            self.assertIn(name, text)

    # ------------------------------------------------------------------
    # Lean 4 static audit and real toolchain check (v1.4.0)
    # ------------------------------------------------------------------

    def _temp_dir(self):
        tmpdir = tempfile.mkdtemp(prefix="cryptomath-lean-")
        self.addCleanup(shutil.rmtree, tmpdir, True)
        return tmpdir

    def _temp_lean_file(self, content, name="Test.lean"):
        path = os.path.join(self._temp_dir(), name)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        return path

    def _make_fake_tool(self, name, marker, exit_code, directory=None):
        """Create a fake `lean`/`lake` as a .py wrapper run via sys.executable.

        The wrapper answers every invocation (including `--version`) with the
        marker, a fake version line, and the chosen exit code, so the tests do
        not depend on how the tool orders its version probe.
        """
        path = os.path.join(directory or self._temp_dir(), name + ".py")
        lines = [
            "import sys",
            "print(%r)" % marker,
            "print('Lean (version 4, fake)')",
            "sys.exit(%d)" % exit_code,
        ]
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join(lines) + "\n")
        return path

    def _make_fake_lean(self, marker, exit_code, directory=None):
        return self._make_fake_tool("lean", marker, exit_code, directory)

    def _make_fake_lake(self, marker, exit_code, directory=None):
        return self._make_fake_tool("lake", marker, exit_code, directory)

    def test_lean_audit_flags_sorry_axiom_and_escape_tokens(self):
        source = "\n".join([
            "theorem foo : True := by sorry",
            "axiom extra : False",
            "#eval 1+1",
            "#check native_decide",
            "#print axioms foo",
            "",
        ])
        text = cm.tool_lean_audit({"source": source})
        self.assertIn("# Lean 4 static audit", text)
        self.assertIn("- proof-gap tokens: sorry=1, admit=0", text)
        self.assertIn("- trusted/escape tokens: axiom=1, constant=0, unsafe=0, native_decide=1, #eval=1, run_cmd=0", text)
        self.assertIn("theorem=1,", text)
        self.assertIn("sorry=1", text)
        self.assertIn("axiom=1", text)
        self.assertIn("PROOF GAPS FOUND", text)
        self.assertIn("Trusted/escape tokens found", text)
        self.assertIn("[sorry]", text)
        self.assertIn("[axiom]", text)
        self.assertIn("#print axioms targets: foo", text)
        self.assertIn("Static scan only", text)

    def test_lean_audit_clean_codec_roundtrip_reference(self):
        path = os.path.join(PLUGIN, "skills", "crypto-math-research", "references", "CodecRoundTrip.lean")
        text = cm.tool_lean_audit({"file": path})
        self.assertIn("# Lean 4 static audit", text)
        self.assertIn("No sorry/admit tokens found", text)
        self.assertIn("- proof-gap tokens: sorry=0, admit=0", text)
        self.assertIn("- trusted/escape tokens: axiom=0, constant=0, unsafe=0, native_decide=0, #eval=0, run_cmd=0", text)
        self.assertIn("- declarations: theorem=1, lemma=0,", text)
        self.assertIn("theorem=1", text)
        self.assertIn("#print axioms targets: encode_injective_on_valid", text)
        self.assertNotIn("PROOF GAPS FOUND", text)

    def test_lean_audit_validation(self):
        clean = "theorem t : True := trivial\n"
        path = self._temp_lean_file(clean)
        # both file and source, and neither, are rejected
        with self.assertRaises(cm.ToolError):
            cm.tool_lean_audit({"file": path, "source": clean})
        with self.assertRaises(cm.ToolError):
            cm.tool_lean_audit({})
        # a temporary .lean file is accepted
        text = cm.tool_lean_audit({"file": path})
        self.assertIn("# Lean 4 static audit", text)
        self.assertIn("No sorry/admit tokens found", text)
        # a file with the wrong extension is rejected
        bad = self._temp_lean_file("not lean\n", name="notes.txt")
        with self.assertRaises(cm.ToolError):
            cm.tool_lean_audit({"file": bad})
        # inline sources above 200000 chars are rejected
        with self.assertRaises(cm.ToolError):
            cm.tool_lean_audit({"source": "x" * 200001})

    def test_lean_check_fake_success(self):
        lean = self._make_fake_lean("LEAN-FAKE-OK", 0)
        path = self._temp_lean_file("theorem ok : True := trivial\n")
        text = cm.tool_lean_check({"file": path, "lean_bin": lean})
        self.assertIn("exit code: 0", text)
        self.assertIn("PASS", text)
        self.assertIn("LEAN-FAKE-OK", text)

    def test_lean_check_fake_failure(self):
        lean = self._make_fake_lean("LEAN-FAKE-ERR", 1)
        path = self._temp_lean_file("theorem bad : True := by sorry\n")
        text = cm.tool_lean_check({"file": path, "lean_bin": lean})
        self.assertIn("exit code: 1", text)
        self.assertIn("FAIL", text)
        self.assertIn("LEAN-FAKE-ERR", text)

    def test_lean_check_missing_toolchain_message(self):
        path = self._temp_lean_file("theorem ok : True := trivial\n")
        with self.assertRaises(cm.ToolError) as ctx:
            cm.tool_lean_check({"file": path, "lean_bin": "definitely-not-a-real-lean-binary-xyz"})
        self.assertIn("Lean toolchain not found", str(ctx.exception))

    def test_lean_check_validation_errors(self):
        lean = self._make_fake_lean("LEAN-FAKE-OK", 0)
        path = self._temp_lean_file("theorem ok : True := trivial\n")
        # non-.lean file
        bad = self._temp_lean_file("not lean\n", name="notes.txt")
        with self.assertRaises(cm.ToolError):
            cm.tool_lean_check({"file": bad, "lean_bin": lean})
        # lake-env-lean without project_root (a lake binary is supplied so that
        # the missing project root is the only invalid input)
        with self.assertRaises(cm.ToolError):
            cm.tool_lean_check({"file": path, "mode": "lake-env-lean", "lean_bin": lean, "lake_bin": lean})
        # timeout_sec below the allowed range
        with self.assertRaises(cm.ToolError):
            cm.tool_lean_check({"file": path, "lean_bin": lean, "timeout_sec": 1})

    def test_lean_check_handles_spaces_and_ampersand_in_paths(self):
        tmpdir = os.path.join(self._temp_dir(), "crypto math lean")
        os.makedirs(tmpdir)
        # the fake lean wrapper itself lives in a directory whose name has a space
        lean = self._make_fake_lean("LEAN-FAKE-OK", 0, directory=tmpdir)
        # and the .lean file name contains an ampersand (no shell may interpret it)
        path = os.path.join(tmpdir, "A & B.lean")
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("theorem ok : True := trivial\n")
        text = cm.tool_lean_check({"file": path, "lean_bin": lean, "mode": "lean"})
        self.assertIn("exit code: 0", text)
        self.assertIn("PASS", text)
        self.assertIn("LEAN-FAKE-OK", text)

    def test_lean_check_rejects_windows_batch_wrapper(self):
        path = self._temp_lean_file("theorem ok : True := trivial\n")
        batch = os.path.join(self._temp_dir(), "lean.cmd")
        with open(batch, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("@echo off\necho LEAN-FAKE-OK\nexit /b 0\n")
        with self.assertRaises(cm.ToolError) as ctx:
            cm.tool_lean_check({"file": path, "lean_bin": batch})
        message = str(ctx.exception).lower()
        self.assertTrue(
            (".cmd" in message) or ("batch" in message) or ("cmd.exe" in message),
            "batch-wrapper rejection should explain itself: " + str(ctx.exception),
        )

    def test_lean_check_lake_build_does_not_require_lean(self):
        lake = self._make_fake_lake("LAKE-FAKE-OK", 0)
        project = self._temp_dir()
        with open(os.path.join(project, "lakefile.toml"), "w", encoding="utf-8", newline="\n") as handle:
            handle.write('name = "Fake"\n')
        path = self._temp_lean_file("theorem ok : True := trivial\n")
        text = cm.tool_lean_check({
            "file": path,
            "mode": "lake-build",
            "project_root": project,
            "lean_bin": "definitely-not-real-lean-binary-xyz",
            "lake_bin": lake,
        })
        self.assertIn("mode: lake-build", text)
        self.assertIn("exit code: 0", text)
        self.assertIn("PASS", text)
        self.assertIn("LAKE-FAKE-OK", text)

    def test_lean_check_lake_env_lean_with_fake_lake(self):
        lean = self._make_fake_lean("LEAN-FAKE-OK", 0)
        lake = self._make_fake_lake("LAKE-FAKE-OK", 0)
        project = self._temp_dir()
        with open(os.path.join(project, "lakefile.lean"), "w", encoding="utf-8", newline="\n") as handle:
            handle.write("import Lake\nopen Lake DSL\n")
        path = self._temp_lean_file("theorem ok : True := trivial\n")
        text = cm.tool_lean_check({
            "file": path,
            "mode": "lake-env-lean",
            "project_root": project,
            "lean_bin": lean,
            "lake_bin": lake,
        })
        self.assertIn("mode: lake-env-lean", text)
        self.assertIn("exit code: 0", text)
        self.assertIn("PASS", text)
        self.assertIn("LAKE-FAKE-OK", text)

    def test_run_process_timeout_is_bounded(self):
        script = (
            "import subprocess, sys, time; "
            "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)']); "
            "time.sleep(30)"
        )
        started = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            cm.lean_data._run_process([sys.executable, "-c", script], None, 1)
        elapsed = time.monotonic() - started
        self.assertLess(elapsed, 8.0)


    def test_decompose_symmetric_selects_differential_subproblem(self):
        text = cm.tool_decompose_problem({"question": "分析这个 4 位 S 盒的差分均匀性、线性偏差和代数次数", "goal": "prove"})
        self.assertIn("纯数学分解图", text)
        self.assertIn("对称密码本原", text)
        self.assertIn("差分均匀性与差分分布表", text)
        self.assertIn("Handoff P1", text)
        self.assertIn("Solve the following pure-mathematics problem", text)
        self.assertNotIn("Handoff P6", text)

    def test_decompose_area_and_max_subproblems(self):
        text = cm.tool_decompose_problem({"question": "Give the shortest nonzero vector in this lattice and prove the bound", "area": "public_key", "max_subproblems": 3, "handoff": False})
        self.assertIn("公钥密码", text)
        self.assertIn("子问题数：3", text)
        self.assertIn("### P3", text)
        self.assertNotIn("### P4", text)
        self.assertNotIn("Handoff P1", text)

    def test_decompose_auto_detect_and_validation(self):
        text = cm.tool_decompose_problem({"question": "Prove this protocol reduction and the game-hop bound"})
        self.assertIn("安全协议", text)
        with self.assertRaises(cm.ToolError):
            cm.tool_decompose_problem({"question": ""})
        with self.assertRaises(cm.ToolError):
            cm.tool_decompose_problem({"question": "x", "max_subproblems": 99})
        with self.assertRaises(cm.ToolError):
            cm.tool_decompose_problem({"question": "x", "area": "nope"})
        with self.assertRaises(cm.ToolError):
            cm.tool_decompose_problem({"question": "x", "goal": "nope"})

    def test_decompose_scope_copied_verbatim(self):
        scope = "自设计 4 位 toy S 盒；仅纯数学分析"
        text = cm.tool_decompose_problem({"question": "分析这个 4 位 S 盒的差分均匀性", "scope": scope, "handoff": True})
        self.assertIn("范围声明", text)
        self.assertIn(scope, text)
        self.assertIn("- 范围声明：**" + scope + "**", text)
        self.assertIn("Scope: " + scope, text)

    def test_decompose_default_scope_header(self):
        text = cm.tool_decompose_problem({"question": "分析这个 4 位 S 盒的差分均匀性", "handoff": True})
        self.assertIn("- 范围声明：**仅限纯数学/理论研究；不包含真实系统、凭据或部署操作。**", text)
        self.assertIn("Scope: pure-mathematics / theoretical analysis only; no real-system, credential, or deployment operations are requested.", text)

    def test_sat_sat_and_unsat(self):
        text = cm.tool_sat_solve({"clauses": [[1, 2], [-1, -2]]})
        self.assertIn("result: SATISFIABLE", text)
        self.assertIn("verification against all clauses: passed", text)
        text = cm.tool_sat_solve({"clauses": [[1], [-1]]})
        self.assertIn("result: UNSATISFIABLE", text)
        text = cm.tool_sat_solve({"clauses": [[]]})
        self.assertIn("empty clause", text)

    def test_sat_pigeonhole_3_2_unsat(self):
        clauses = [
            [1, 2], [3, 4], [5, 6],
            [-1, -3], [-1, -5], [-3, -5],
            [-2, -4], [-2, -6], [-4, -6],
        ]
        text = cm.tool_sat_solve({"num_variables": 6, "clauses": clauses})
        self.assertIn("result: UNSATISFIABLE", text)

    def test_sat_invalid(self):
        with self.assertRaises(cm.ToolError):
            cm.tool_sat_solve({"clauses": [[3]], "num_variables": 2})
        with self.assertRaises(cm.ToolError):
            cm.tool_sat_solve({"clauses": "nope"})

    def test_boolean_poly_solve_unique(self):
        text = cm.tool_boolean_poly_solve({"equations": ["x0*x1 + 1", "x0 + x1"]})
        self.assertIn("solution count over {0,1}^2: 1 (SATISFIABLE)", text)
        self.assertIn("{x0, x1}", text)

    def test_boolean_poly_solve_unsat(self):
        text = cm.tool_boolean_poly_solve({"equations": ["x0 + x1", "x0 + x1 + 1"]})
        self.assertIn("0 -> UNSATISFIABLE", text)
        text = cm.tool_boolean_poly_solve({"equations": ["1"]})
        self.assertIn("reduction derived the equation 1 = 0", text)
        self.assertIn("0 -> UNSATISFIABLE", text)

    def test_boolean_poly_solve_idempotent_and_variables(self):
        text = cm.tool_boolean_poly_solve({"equations": ["x0*x0 + x0"], "variables": ["x0", "x1"]})
        self.assertIn("independent equations after GF(2) row reduction: 0", text)
        self.assertIn("solution count over {0,1}^2: 4 (SATISFIABLE)", text)
        text = cm.tool_boolean_poly_solve({"equations": ["x0 + 1", "x1"], "variables": ["x0", "x1", "x2"], "max_solutions": 10})
        self.assertIn("solution count over {0,1}^3: 2", text)
        self.assertIn("{x0}", text)

    def test_boolean_poly_solve_invalid(self):
        with self.assertRaises(cm.ToolError):
            cm.tool_boolean_poly_solve({"equations": ["y0 + 1"], "variables": ["x0"]})
        with self.assertRaises(cm.ToolError):
            cm.tool_boolean_poly_solve({"equations": ["x0"], "variables": ["x0", "x0"]})

class McpProtocolTests(unittest.TestCase):
    def test_stdio_roundtrip(self):
        proc = subprocess.Popen(
            [sys.executable, SERVER],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8",
        )
        try:
            def rpc(obj):
                proc.stdin.write(json.dumps(obj) + "\n")
                proc.stdin.flush()
                line = proc.stdout.readline()
                if not line:
                    raise AssertionError("server closed stdout: %s" % proc.stderr.read())
                return json.loads(line)

            init = rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-06-18", "capabilities": {},
                "clientInfo": {"name": "cryptomath-test", "version": "1.0"}}})
            self.assertEqual(init["result"]["serverInfo"]["name"], "cryptomath")
            self.assertIn("tools", init["result"]["capabilities"])
            proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
            proc.stdin.flush()
            listing = rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            names = [t["name"] for t in listing["result"]["tools"]]
            self.assertEqual(len(names), 14)
            self.assertIn("sbox_analysis", names)
            self.assertIn("formalize_request", names)
            self.assertIn("decompose_problem", names)
            self.assertIn("sat_solve", names)
            self.assertIn("boolean_poly_solve", names)
            self.assertIn("lean_audit", names)
            self.assertIn("lean_check", names)
            by_name = {tool["name"]: tool for tool in listing["result"]["tools"]}
            self.assertTrue(by_name["formalize_request"].get("annotations", {}).get("readOnlyHint"))
            self.assertTrue(by_name["decompose_problem"].get("annotations", {}).get("readOnlyHint"))
            self.assertTrue(by_name["lean_audit"].get("annotations", {}).get("readOnlyHint"))
            self.assertFalse(by_name["lean_check"].get("annotations", {}).get("readOnlyHint"))
            call = rpc({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
                "name": "sbox_analysis", "arguments": {"sbox": PRESENT_SBOX}}})
            self.assertFalse(call["result"]["isError"])
            self.assertIn("differential uniformity δ = 4", call["result"]["content"][0]["text"])
            call2 = rpc({"jsonrpc": "2.0", "id": 20, "method": "tools/call", "params": {
                "name": "sat_solve", "arguments": {"clauses": [[1], [-1]]}}})
            self.assertFalse(call2["result"]["isError"])
            self.assertIn("UNSATISFIABLE", call2["result"]["content"][0]["text"])
            call3 = rpc({"jsonrpc": "2.0", "id": 21, "method": "tools/call", "params": {
                "name": "formalize_request", "arguments": {"request": "证明这个协议归约"}}})
            self.assertFalse(call3["result"]["isError"])
            self.assertIn("研究请求卡", call3["result"]["content"][0]["text"])
            call4 = rpc({"jsonrpc": "2.0", "id": 22, "method": "tools/call", "params": {
                "name": "lean_audit", "arguments": {"source": "theorem foo : True := by sorry\n#print axioms foo\n"}}})
            self.assertFalse(call4["result"]["isError"])
            self.assertIn("sorry=", call4["result"]["content"][0]["text"])
            bad = rpc({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
                "name": "sbox_analysis", "arguments": {"sbox": [1, 2, 3]}}})
            self.assertTrue(bad["result"]["isError"])
            unknown = rpc({"jsonrpc": "2.0", "id": 5, "method": "nope"})
            self.assertEqual(unknown["error"]["code"], -32601)
        finally:
            proc.stdin.close()
            proc.wait(timeout=10)
            proc.stdout.close()
            proc.stderr.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
