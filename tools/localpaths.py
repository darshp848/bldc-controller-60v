"""Where the local tools live. Each path comes from an environment variable; the defaults follow the per-user
Windows installs (%LOCALAPPDATA%) and the home directory, so no user name is written into the repository.

  KICAD_DIR          KiCad 10 install (default %LOCALAPPDATA%/Programs/KiCad/10.0)
  VIBE_PCB_SCRIPTS   the vibe-pcb skill's scripts (default ~/.claude/skills/vibe-pcb/scripts)
"""
import os

LOCAL = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
KICAD_DIR = os.environ.get("KICAD_DIR") or os.path.join(LOCAL, "Programs", "KiCad", "10.0")
KICAD_FOOTPRINTS = os.path.join(KICAD_DIR, "share", "kicad", "footprints") + os.sep
KICAD_SYMBOLS = os.path.join(KICAD_DIR, "share", "kicad", "symbols") + os.sep
VIBE_PCB_SCRIPTS = (os.environ.get("VIBE_PCB_SCRIPTS")
                    or os.path.join(os.path.expanduser("~"), ".claude", "skills", "vibe-pcb", "scripts"))
