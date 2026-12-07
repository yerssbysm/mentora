# US21: WSGI file for PythonAnywhere (free plan, the disk there is persistent).
# Web tab -> "WSGI configuration file" -> replace its content with this file and change USER below.
import os, sys
USER = "yourusername"                                         # <- your PythonAnywhere user name
PROJECT = f"/home/{USER}/AI_Learning_Support_Final"
os.environ.setdefault("DATA_DIR", f"/home/{USER}/learning_data")   # database + uploads, outside the code folder
os.environ.setdefault("SECRET_KEY", "change-me-to-a-long-random-string")
os.environ.setdefault("SESSION_COOKIE_SECURE", "1")
sys.path.insert(0, PROJECT)
from app import app as application   # noqa: E402
