#!/usr/bin/env python3
"""Environment check. --live lists models with each key (no generation)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mai import auth, config  # noqa: E402
from mai.errors import OrchestratorError  # noqa: E402
from mai.providers import REGISTRY  # noqa: E402


def main() -> int:
    failed = sys.version_info < (3, 11)
    print(f"Python {sys.version.split()[0]}: {'TROP ANCIEN (3.11+)' if failed else 'OK'}")
    print("Runtime:", "Muse (coffre-fort)" if auth.is_muse() else "local (variables d'environnement)")
    try:
        cfg = config.load()
    except OrchestratorError as exc:
        print("Configuration:", exc)
        return 1
    for name, cls in REGISTRY.items():
        settings = cfg["providers"][name]
        if not settings["enabled"]:
            print(f"{name}: désactivé")
            continue
        line = f"{name}: modèle={settings['model'] or 'NON DÉFINI'}"
        try:
            auth.secret_for(name, cls.base, cls.host)
            line += " | identifiant présent"
            if "--live" in sys.argv:
                count = len(cls(20, 0).list_models())
                line += f" | API OK ({count} modèles)"
        except OrchestratorError as exc:
            line += f" | {exc.kind}: {exc}"
        print(line)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
