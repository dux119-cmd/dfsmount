import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dfsmount import regenerate
from dfsmount.models import LauncherConfig, ServiceConfig


class RegenerateTest(unittest.TestCase):
    def test_rewrites_installed_and_removes_stale(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("kept", "never-installed"):
                (root / f"{name}-rev1.dfs").touch()
            launcher = LauncherConfig("lutris", root, root / "w", root / "m")
            config = ServiceConfig(poll_interval=1, launchers=(launcher,))
            installed = {"old.service": "lutris/kept", "gone.mount": "lutris/gone"}

            with (
                patch.object(regenerate, "owned_units", return_value=installed),
                patch.object(
                    regenerate, "render", return_value={"new.service": "x"}
                ) as render,
                patch.object(regenerate, "remove_units") as remove,
                patch.object(regenerate, "write_units") as write,
                patch.object(regenerate, "daemon_reload"),
            ):
                result = regenerate.regenerate_units(config)

        render.assert_called_once()
        remove.assert_called_once_with(["gone.mount", "old.service"])
        write.assert_called_once_with({"new.service": "x"})
        self.assertEqual(result, (["new.service"], ["gone.mount", "old.service"]))
