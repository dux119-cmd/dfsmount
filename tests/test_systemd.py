import shlex
import unittest
from pathlib import Path
from unittest.mock import patch

from dfsmount import mount_options, systemd
from dfsmount.models import TargetUnits

from .support import target_paths

UNITS = TargetUnits(dwarfs_service="d.service", overlay_mount="o.mount")


def unit_value(content: str, key: str) -> str:
    prefix = f"{key}="
    return next(
        line.removeprefix(prefix)
        for line in content.splitlines()
        if line.startswith(prefix)
    )


@patch.object(mount_options, "dwarfs_executable", return_value="/bin/dwarfs")
@patch.object(systemd, "unit_names", return_value=UNITS)
class RenderTest(unittest.TestCase):
    def test_units_match_cli_commands(self, *_: object) -> None:
        paths = target_paths(Path("/r"), "My Game")
        pack = Path("/r/archives/My Game-rev1.dfs")

        units = systemd.render(paths, pack, "lutris")

        # shlex agrees with systemd's quoting for these inputs
        self.assertEqual(
            tuple(shlex.split(unit_value(units["d.service"], "ExecStart"))),
            mount_options.dwarfs_command(paths, pack),
        )
        self.assertEqual(
            unit_value(units["o.mount"], "Options"),
            mount_options.overlay_options(paths),
        )


class QuoteTest(unittest.TestCase):
    def test_exec_arg_escaping(self) -> None:
        cases = {
            "plain": "plain",
            "a b": '"a b"',
            "100%": "100%%",
            "$HOME": "$$HOME",
            'say "hi"': '"say \\"hi\\""',
            "a\\b": '"a\\\\b"',
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(systemd._quote_exec_arg(raw), expected)
