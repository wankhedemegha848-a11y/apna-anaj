import os
import tempfile

# Use a throw-away SQLite file so API tests need no PostgreSQL.
# This must be set BEFORE the app is imported.
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name}"
