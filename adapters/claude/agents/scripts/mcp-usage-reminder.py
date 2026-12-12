#!/usr/bin/env python3
"""SessionStart hook that re-injects the MCP/tools reminder.

Python is the sole runtime owner. The reminder deliberately names no specific
server; the agent discovers connected tools at runtime. The payload comes from
``mcp_continuity_policy.SESSION_START_CONTEXT`` and is emitted through
``hook_common.emit_session_start_context`` with the host's structured
``hookSpecificOutput`` shape.

The hook has no stdin dependency. It emits the same unconditional context for
startup, resume, clear, and compaction, including dispatched subagents. Errors
remain fail-open and the process exits 0.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def main() -> int:
    try:
        from hook_common import emit_session_start_context
        from mcp_continuity_policy import SESSION_START_CONTEXT
    except Exception:
        return 0
    try:
        emit_session_start_context(SESSION_START_CONTEXT)
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    status = main()
    # The support module is already loaded if the advisory was available.
    # Its CLI flush helper is optional for compatibility with older copies.
    finish = getattr(sys.modules.get("hook_common"), "finish_advisory_cli_stdout", None)
    if finish is not None:
        finish(sys.stdout)
    sys.exit(status)
