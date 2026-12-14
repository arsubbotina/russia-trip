import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_config():
    values = {}
    local = ROOT / ".env"
    if local.is_file():
        for line in local.read_text(encoding="utf-8").splitlines():
            name, separator, value = line.partition("=")
            if separator and not name.lstrip().startswith("#"):
                values[name.strip()] = value.strip().strip('"').strip("'")
    return {**values, **os.environ}


CONFIG = read_config()
