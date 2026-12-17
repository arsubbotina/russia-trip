import os
import ssl
import sys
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

def https_context():
    context = ssl.create_default_context()
    system_bundle = Path("/etc/ssl/cert.pem")
    if sys.platform == "darwin" and ssl.get_default_verify_paths().cafile is None and system_bundle.is_file():
        context.load_verify_locations(cafile=str(system_bundle))
    return context


HTTPS_CONTEXT = https_context()
