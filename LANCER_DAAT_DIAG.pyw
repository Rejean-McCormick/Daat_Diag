"""Lance DaAT_Diag sans console Windows (Python + Tkinter requis).

Placer ce fichier dans C:\\mycode\\DaAT_Diag, a cote de levelupdiag_core/.
"""
from __future__ import annotations

import os
from pathlib import Path
import sys
import traceback


def run() -> None:
    root = Path(__file__).resolve().parent
    os.chdir(root)
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    try:
        from levelupdiag_core.desktop_ui import main
        main(root)
    except Exception:
        report = traceback.format_exc()
        log_path = root / ".daat_diag" / "launcher-error.log"
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(report, encoding="utf-8")
            details = f"Erreur de lancement. Consultez :\n{log_path}"
        except OSError:
            details = "Erreur de lancement. Impossible d'ecrire le journal d'erreur."

        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.user32.MessageBoxW(0, details, "DaAT_Diag", 0x10)
            except Exception:
                pass
        else:
            print(details, file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    run()
