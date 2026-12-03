"""Excel nach berichte/ kopieren und Bericht + Tagesdaten ins Repository hochladen.

Läuft im GitHub-Ablauf nach der Suche (auf Arturs Windows-PC, ohne PowerShell-Skripte).
"""
from __future__ import annotations

import shutil
import subprocess
from datetime import date
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=WURZEL, check=True, capture_output=True, text=True).stdout


def main() -> int:
    ausgabe = WURZEL / "ausgabe"
    berichte = WURZEL / "berichte"
    if ausgabe.exists():
        berichte.mkdir(exist_ok=True)
        for datei in ausgabe.glob("*.xlsx"):
            shutil.copy2(datei, berichte / datei.name)
    pfade = [p for p in ("berichte", "daten") if (WURZEL / p).exists()]
    if pfade and git("status", "--porcelain", *pfade).strip():
        git("config", "user.name", "autosuche-bot")
        git("config", "user.email", "autosuche-bot@users.noreply.github.com")
        git("add", "-A", *pfade)
        git("commit", "-m", f"Bericht {date.today().isoformat()}")
        git("push")
        print("Bericht hochgeladen.")
    else:
        print("Nichts Neues zu speichern.")
    if ausgabe.exists():
        shutil.rmtree(ausgabe, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
