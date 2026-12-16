"""WS3's G3 checks (T-03, T-04, T-08). The code lives in src/mcp-server/checks/ws3_acceptance.py, inside the MCP server
image, so job-ws3-checks can run it in the lab; this wrapper keeps the laptop usage the same:

  MCP_URL=... PLANNER_KEY=... ENGINEER_KEY=... EVENT_SOURCE=... python scripts/ws3-acceptance.py <drill-id> [checks]
"""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parents[1] / "src" / "mcp-server" / "checks" / "ws3_acceptance.py"),
               run_name="__main__")
