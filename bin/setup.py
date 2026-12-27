#!/usr/bin/env python3
"""Install or update the skill into ~/workspace/skills (run from the clone)."""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mai import config  # noqa: E402

SOURCE = Path(__file__).resolve().parents[1]
ITEMS = ["SKILL.md", "README.md", "LICENSE", "config.example.json", ".env.example", "bin", "docs"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="~/workspace/skills/multi-ai-orchestrator")
    args = ap.parse_args()
    if sys.version_info < (3, 11):
        print("Python 3.11 ou plus récent est requis.")
        return 1
    target = Path(args.target).expanduser().resolve()
    if target != SOURCE:
        target.mkdir(parents=True, exist_ok=True)
        for name in ITEMS:
            src, dst = SOURCE / name, target / name
            if src.is_dir():
                shutil.copytree(src, dst, dirs_exist_ok=True,
                                ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(src, dst)
    if not config.config_path().exists():
        config.save(config.load())
    print(f"Skill installé : {target}\nConfiguration : {config.config_path()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
