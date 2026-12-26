import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from dfsmount import cli, exclusions, units
from dfsmount.models import LauncherConfig, TargetPaths, TargetUnits


class RemoveTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.launcher = LauncherConfig(
            name="lutris",
            archives_dir=self.root,
            working_dir=self.root / "work",
            target_mount_dir=self.root / "mnt",
        )
        (self.root / "game-rev1.dfs").touch()
        self.paths = TargetPaths.for_target(self.launcher, "game")

    def test_exclude_then_include(self) -> None:
        exclusions.exclude(self.paths)
        self.assertEqual(exclusions.active_targets(self.launcher), set())

        exclusions.include(self.paths)
        self.assertEqual(exclusions.active_targets(self.launcher), {"game"})

    def test_remove_drops_units_before_unmounting(self) -> None:
        order = Mock()
        with (
            patch.object(cli.mount_mod, "mount", order.mount),
            patch.object(cli.mount_mod, "unmount", order.unmount),
            patch.object(cli.units, "unregister", order.unregister),
        ):
            cli._remove_game(self.paths)

        self.assertEqual(
            [name for name, *_ in order.mock_calls],
            ["mount", "unregister", "unmount"],
        )
        self.assertTrue(self.paths.removed_marker.exists())

    def test_unregister_deletes_unit_files_and_reloads(self) -> None:
        names = TargetUnits(dwarfs_service="d.service", overlay_mount="o.mount")
        for name in names.all_names():
            (self.root / name).touch()

        with (
            patch.object(units, "UNIT_DIR", self.root),
            patch.object(units, "unit_names", return_value=names),
            patch.object(units, "remove_units") as remove,
            patch.object(units, "daemon_reload") as reload,
        ):
            units.unregister(self.paths)

        remove.assert_called_once_with(names.all_names())
        reload.assert_called_once_with()
