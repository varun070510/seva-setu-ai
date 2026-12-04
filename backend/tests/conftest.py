from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

_TEST_TMP_DIR = Path(tempfile.mkdtemp(prefix="sevasetu_pytest_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TEST_TMP_DIR / 'pytest.db').as_posix()}"
os.environ["QDRANT_URL"] = ""
os.environ["QDRANT_LOCAL_PATH"] = str(_TEST_TMP_DIR / "qdrant")
os.environ["TEMP_UPLOAD_DIR"] = str(_TEST_TMP_DIR / "uploads")
os.environ["GEMINI_API_KEY"] = ""
