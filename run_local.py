"""Запуск без Docker: SQLite + Flask, витрина на http://127.0.0.1:5000

  python run_local.py
  python run_local.py --full     ещё генератор и анализатор
"""

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"


def _install() -> None:
    req = BACKEND / "requirements.txt"
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "-r", str(req)])
    subprocess.check_call(
        [sys.executable, "-m", "pip", "install", "-q", "-r", str(ROOT / "generator" / "requirements.txt")]
    )


def _workers() -> None:
    env = os.environ.copy()
    env["BACKEND_URL"] = "http://127.0.0.1:5000"
    env["INTERVAL_SEC"] = env.get("INTERVAL_SEC", "8")
    env.pop("CONSUL_URL", None)
    time.sleep(2)
    subprocess.Popen([sys.executable, str(ROOT / "generator" / "main.py")], env=env, cwd=str(ROOT))
    ana_env = env.copy()
    ana_env["PYTHONPATH"] = str(BACKEND)
    ana_env["METRICS_PORT"] = "8001"
    subprocess.Popen([sys.executable, str(ROOT / "analyzer" / "main.py")], env=ana_env, cwd=str(ROOT))
    print("генератор и анализатор запущены рядом с API")


def main() -> None:
    os.environ.pop("DB_HOST", None)
    os.environ.pop("SKIP_SEED", None)
    _install()
    if "--full" in sys.argv:
        threading.Thread(target=_workers, daemon=True).start()
    print("Откройте http://127.0.0.1:5000")
    print("Swagger: http://127.0.0.1:5000/api/docs")
    subprocess.check_call([sys.executable, str(BACKEND / "app.py")], cwd=str(BACKEND))


if __name__ == "__main__":
    main()
