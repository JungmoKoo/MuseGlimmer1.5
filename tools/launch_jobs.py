#!/usr/bin/env python3
"""Write the two launchd jobs of `muse autostart on`: gpu-limit.plist (root, at boot) and server.plist (user, at login).

Usage: python3 tools/launch_jobs.py OUT_DIR MUSE_COMMAND LOG_FILE GPU_LIMIT_MB
"""
import os
import plistlib
import sys

out, muse, log, limit = sys.argv[1:]
# root runs only this fixed line, never a file that the user account could change
raise_limit = (f"for i in 1 2 3 4 5 6 7 8 9 10; do /usr/sbin/sysctl iogpu.wired_limit_mb={int(limit)} && exit 0; "
               "sleep 3; done; exit 1")
env = {"PATH": "/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "en_US.UTF-8"}
env.update({k: v for k, v in os.environ.items() if k in ("MUSE_PORT", "MUSE_MODELS", "MUSE_IDLE", "MUSE_LONG")})
JOBS = {
    "gpu-limit.plist": {"Label": "local.muse.gpu-limit", "ProgramArguments": ["/bin/sh", "-c", raise_limit],
                        "RunAtLoad": True},
    # `muse start` leaves the server running and exits, so launchd must not end what it left behind
    "server.plist": {"Label": "local.muse.server", "ProgramArguments": [muse, "start"], "RunAtLoad": True,
                     "AbandonProcessGroup": True, "ProcessType": "Interactive", "EnvironmentVariables": env,
                     "StandardOutPath": log, "StandardErrorPath": log},
}
for name, job in JOBS.items():
    with open(os.path.join(out, name), "wb") as f:
        plistlib.dump(job, f)
