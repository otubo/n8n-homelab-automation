from pathlib import Path
from tplink_deco_api import DecoClient
import os

USERNAME = "admin"

PASSWORD_FILE = (
    Path.home() / ".config/deco-lab/password"
)


def connect() -> DecoClient:
    return DecoClient(
        os.environ["DECO_HOST"],
        USERNAME,
        PASSWORD_FILE.read_text(),
        timeout=60.0
    )
