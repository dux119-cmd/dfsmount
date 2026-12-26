import unittest
from pathlib import Path
from unittest.mock import patch

from dfsmount import mount_options

from .support import target_paths


class MountOptionsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = target_paths(Path("/r"))

    @patch("os.getgid", return_value=1002)
    @patch("os.getuid", return_value=1001)
    @patch.object(mount_options, "dwarfs_executable", return_value="/bin/dwarfs")
    def test_dwarfs_command(self, *_: object) -> None:
        command = mount_options.dwarfs_command(self.paths, Path("/r/game-rev1.dfs"))

        self.assertEqual(
            command,
            (
                "/bin/dwarfs",
                "-o", f"workers={mount_options.DWARFS_WORKERS}",
                "-o", "uid=1001",
                "-o", "gid=1002",
                "-o", "block_allocator=mmap",
                "-o", "readahead=32K",
                "/r/game-rev1.dfs",
                "/r/work/game/ro",
            ),
        )  # fmt: skip

    def test_overlay_command(self) -> None:
        self.assertEqual(
            mount_options.overlay_command(self.paths),
            (
                "fuse-overlayfs",
                "-o",
                "lowerdir=/r/work/game/ro,upperdir=/r/work/game/upper,"
                "workdir=/r/work/game/work",
                "/r/mnt/game",
            ),
        )
