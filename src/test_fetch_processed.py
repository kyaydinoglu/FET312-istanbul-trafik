"""Veri indirme denetimleri. Ağ bağlantısı gerektirmez."""
import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from . import fetch_processed as data


class DownloadTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.target = self.root / "test.npz"
        hashes = patch.object(data, "HASHES", {"test.npz": hashlib.sha256(b"grid").hexdigest()})
        hashes.start()
        self.addCleanup(hashes.stop)

    @patch.object(data.requests, "get")
    def test_download_and_reuse(self, get):
        get.return_value.__enter__.return_value.iter_content.return_value = [b"gr", b"id"]
        data.fetch(self.root)
        data.fetch(self.root)
        self.assertEqual(self.target.read_bytes(), b"grid")
        get.assert_called_once()

    @patch.object(data.requests, "get")
    def test_reject_partial(self, get):
        get.return_value.__enter__.return_value.iter_content.return_value = [b"gr"]
        with self.assertRaises(ValueError):
            data.fetch(self.root)
        self.assertEqual(list(self.root.iterdir()), [])

    @patch.object(data.requests, "get")
    def test_protect_existing(self, get):
        self.target.write_bytes(b"local")
        with self.assertRaises(ValueError):
            data.fetch(self.root)
        get.assert_not_called()
        self.assertEqual(self.target.read_bytes(), b"local")
