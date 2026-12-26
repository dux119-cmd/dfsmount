import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch

from dfsmount import mount, mount_options

from .support import target_paths


@patch.object(mount_options, "dwarfs_executable", return_value="dwarfs")
@patch.object(mount, "dwarfs_executable")
@patch.object(mount, "require_executable")
@patch.object(mount, "is_mounted", return_value=False)
class MountTest(unittest.TestCase):
    def test_runs_shared_commands(self, *_: object) -> None:
        with tempfile.TemporaryDirectory() as root:
            paths = target_paths(Path(root))
            paths.archives_dir.mkdir()
            pack = paths.archives_dir / "game-rev1.dfs"
            pack.touch()

            with patch.object(mount, "run_command") as run:
                mount.mount(paths)

            self.assertEqual(
                run.call_args_list,
                [
                    call(mount_options.dwarfs_command(paths, pack)),
                    call(mount_options.overlay_command(paths)),
                ],
            )

    def test_missing_pack_raises(self, *_: object) -> None:
        with (
            tempfile.TemporaryDirectory() as root,
            self.assertRaises(FileNotFoundError),
        ):
            mount.mount(target_paths(Path(root)))
