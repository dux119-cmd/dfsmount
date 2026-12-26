import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dfsmount import mount, service
from dfsmount.models import LauncherConfig

from .support import target_paths


class PrepareDirectoriesTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_leaves_live_mounts_untouched(self) -> None:
        paths = target_paths(self.root)

        with patch.object(mount, "is_mounted", lambda path: path == paths.ro_mount):
            mount.prepare_directories(paths)

        self.assertFalse(paths.ro_mount.exists())
        self.assertTrue(paths.upper.is_dir())

    def test_arming_recreates_purged_directories(self) -> None:
        launcher = LauncherConfig("lutris", self.root, self.root / "w", self.root / "m")

        with (
            patch.object(service, "unit_names"),
            patch.object(service, "start_units"),
        ):
            service._arm_target(launcher, "game")

        self.assertTrue((self.root / "w" / "game" / "ro").is_dir())
