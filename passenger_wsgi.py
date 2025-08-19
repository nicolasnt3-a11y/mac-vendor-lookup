import os
import sys


# S'assurer que le répertoire de l'application est dans le PYTHONPATH
APP_DIR = os.path.abspath(os.path.dirname(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

# Importer l'application Flask
from app import app as application  # noqa: E402,F401

# Optionnel: forcer le mode production
os.environ.setdefault("FLASK_ENV", "production")


