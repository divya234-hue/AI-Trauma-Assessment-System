"""Import before anything from `backend`: tests never use your key or database.

Not named test_*, so test discovery does not collect it.
"""

import atexit
import os
from tempfile import TemporaryDirectory



_directory = TemporaryDirectory(ignore_cleanup_errors=True)
atexit.register(_directory.cleanup)

os.environ["SAHAARA_DATABASE_PATH"] = os.path.join(_directory.name, "app.sqlite3")
# A fixed, public value that protects nothing.
os.environ["SAHAARA_ENCRYPTION_KEY"] = "dGVzdC1vbmx5LWtleS1kby1ub3QtdXNlLTAwMDAwMDA="
os.environ["SAHAARA_ENCRYPTION_PREVIOUS_KEYS"] = ""
os.environ["SAHAARA_RETENTION_DAYS"] = "0"
os.environ["SAHAARA_TEXT_MODELS"] = "off"
