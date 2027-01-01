# -*- coding: utf-8 -*-
"""Minimal stdin/stdout bridge from the DSH bundle to the CryptoMath tool registry. No third-party dependencies."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cryptomath_mcp as cm  # noqa: E402


def _write(payload):
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    try:
        sys.stdin.reconfigure(encoding="utf-8")
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except Exception as exc:
        _write({"ok": False, "text": "Invalid bridge request: %s" % exc})
        return
    tool = payload.get("tool") if isinstance(payload, dict) else None
    args = payload.get("args") if isinstance(payload, dict) else None
    if not isinstance(tool, str) or tool not in cm.TOOLS:
        _write({"ok": False, "text": "Unknown CryptoMath tool: %s" % (tool,)})
        return
    if args is None:
        args = {}
    if not isinstance(args, dict):
        _write({"ok": False, "text": "Tool arguments must be an object"})
        return
    response = cm.handle_message({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}})
    result = (response or {}).get("result") or {}
    content = result.get("content") or []
    text = "\n".join(block.get("text", "") for block in content if isinstance(block, dict) and block.get("type") == "text")
    _write({"ok": not bool(result.get("isError")), "text": text})


if __name__ == "__main__":
    main()
