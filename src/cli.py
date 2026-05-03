#!/usr/bin/env python3
"""
Hermes Agent CLI wrapper for WSL workflow.
Provides convenient shell commands for daily use.
"""

import os
import sys
import subprocess
from pathlib import Path


def check_environment():
    """Verify WSL environment and dependencies."""
    checks = {
        "python_version": sys.version.split()[0],
        "wsl": os.uname().sysname == "Linux",
    }
    
    # Check key packages
    for pkg in ["hermes_agent", "yaml", "requests"]:
        try:
            __import__(pkg.replace("-", "_"))
            checks[pkg] = True
        except ImportError:
            checks[pkg] = False
    
    return checks


def run_workflow(task: str, provider: str = "auto", diagnose: bool = False):
    """Run the multi-model workflow."""
    cmd = [sys.executable, "src/workflow.py", "--task", task]
    if provider != "auto":
        cmd.extend(["--provider", provider])
    if diagnose:
        cmd.append("--diagnose-network")
    
    return subprocess.run(cmd, cwd=Path(__file__).parent.parent)


if __name__ == "__main__":
    import json
    print(json.dumps(check_environment(), indent=2, ensure_ascii=False))
