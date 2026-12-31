from pathlib import Path
import secrets

BASE_DIR = Path(__file__).parent.resolve()

# Chemins
DATABASE_PATH = BASE_DIR / "data" / "nexora.db"
BACKUP_DIR    = BASE_DIR / "data" / "backups"
LOG_PATH      = BASE_DIR / "data" / "logs" / "nexora.log"
PLUGIN_DIR    = BASE_DIR / "plugins"

# Serveur
HOST  = "127.0.0.1"
PORT  = 5000
DEBUG = False
TESTING = False

# Clé secrète Flask (persistée entre les redémarrages)
_secret_key_file = BASE_DIR / ".secret_key"
if _secret_key_file.exists():
    SECRET_KEY = _secret_key_file.read_text().strip()
else:
    SECRET_KEY = secrets.token_hex(32)
    _secret_key_file.write_text(SECRET_KEY)
