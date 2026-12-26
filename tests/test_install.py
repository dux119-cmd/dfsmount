import unittest
from pathlib import Path
from unittest.mock import patch

from dfsmount import cli

from .support import target_paths


@patch.object(cli.exclusions, "include")
@patch.object(cli.mount_mod, "unmount")
@patch.object(cli.mount_mod, "mount")
@patch.object(cli.mount_mod, "is_mounted", return_value=False)
class InstallTest(unittest.TestCase):
    def setUp(self) -> None:
        self.paths = target_paths(Path("/r"))

    def test_unmounts_after_install(self, _mounted, _mount, unmount, include) -> None:
        cli._install_game(self.paths)

        unmount.assert_called_once_with(self.paths)
        include.assert_called_once_with(self.paths)

    def test_unmounts_when_hook_fails(self, _mounted, _mount, unmount, include) -> None:
        error = cli.hooks_mod.HookError("boom")

        with (
            patch.object(cli.hooks_mod, "run_hook", side_effect=error),
            self.assertRaises(cli.hooks_mod.HookError),
        ):
            cli._install_game(self.paths)

        unmount.assert_called_once_with(self.paths)
        include.assert_not_called()

    def test_keeps_existing_mount(self, mounted, _mount, unmount, _include) -> None:
        mounted.return_value = True

        cli._install_game(self.paths)

        unmount.assert_not_called()
