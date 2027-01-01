from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mobile_profile import refresh_resources


class ResourceCacheTest(unittest.TestCase):
    def test_only_refresh_after_change(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            profile = root / "profile"
            profile.mkdir()
            for version, expected in (("a", True), ("a", False), ("b", True)):
                (root / "resource-id").write_text(version)
                env = {}
                refresh_resources(profile, root, env)
                self.assertEqual(env.get("MOZ_PURGE_CACHES"), "1" if expected else None)
