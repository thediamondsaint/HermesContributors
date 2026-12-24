import os
import subprocess
import sys
import unittest
from pathlib import Path

PREVIEW = Path(__file__).resolve().parents[1] / 'scripts' / 'preview' / 'serve.py'


class PreviewTests(unittest.TestCase):
    def test_bridge_refuses_non_loopback_backend_before_reading_credentials(self):
        result = subprocess.run(
            [sys.executable, str(PREVIEW)],
            env={**os.environ, 'PREVIEW_BACKEND': 'https://example.invalid', 'PREVIEW_TOKEN_FILE': str(PREVIEW / 'missing')},
            capture_output=True, text=True, timeout=5, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Preview backend must be an HTTP URL on 127.0.0.1', result.stderr)
