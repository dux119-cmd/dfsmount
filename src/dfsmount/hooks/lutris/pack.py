#!/usr/bin/env python3
"""dfsmount pack hook: capture a game's Lutris metadata.

Run as `builtin:lutris/pack.py <source_dir>` before source_dir is archived.
Writes the fields listed in database-to-config-fields.yaml into the
"game:" section of a portable .dfsmount/config.yml (plus .dfsmount/art/),
and deletes game-tree paths Lutris/Wine/Proton regenerate on their own.
Exits 1, stopping the pack, if the game's Lutris YAML, slug or any artwork
can't be obtained.
"""

from __future__ import annotations

import shutil
import sqlite3
import sys
from pathlib import Path
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lutris_common import (  # noqa: E402
    ARTWORK_EXTENSIONS,
    EXCLUDED_GAME_PATHS,
    ROOT_PLACEHOLDER,
    LutrisPaths,
    artwork_paths,
    config_path,
    connect,
    dfsmount_art_dir,
    dfsmount_config_path,
    find_artwork,
    find_dfsmount_art,
    find_game_root,
    list_games,
    load_database_to_config_fields,
    set_game_section_fields,
    slugify,
    strip_config_keys,
)


class PackError(Exception):
    pass


def find_game(paths: LutrisPaths, source_dir: Path) -> dict[str, Any]:
    """The games row for source_dir, with a usable slug and existing YAML."""
    if not paths.db_path.is_file():
        raise PackError(f"Lutris database not found: {paths.db_path}")
    with connect(paths.db_path) as connection:
        games = list_games(connection)

    missing_yaml: Path | str | None = None
    for game in games:
        directory = game.get("directory")
        is_listed_here = bool(directory) and Path(directory).resolve() == source_dir
        configpath = game.get("configpath")
        yaml_path = config_path(paths, configpath) if configpath else None
        if yaml_path is None or not yaml_path.is_file():
            if is_listed_here:
                missing_yaml = yaml_path or "(no configpath in database)"
            continue

        slug = game.get("slug") or slugify(game.get("name") or "")
        if slug:
            config_text = yaml_path.read_text(encoding="utf-8")
            root = find_game_root(paths, config_text, slug, directory)
            is_match = root is not None and root.resolve() == source_dir
        else:
            is_match = is_listed_here
        if not is_match:
            continue
        if not slug:
            raise PackError(f"no slug, and none can be built from name: {yaml_path}")
        return {**game, "slug": slug}

    if missing_yaml:
        raise PackError(f"source Lutris YAML not found: {missing_yaml}")
    raise PackError(f"no Lutris YAML found for {source_dir}")


def read_art(
    paths: LutrisPaths, slug: str, source_dir: Path
) -> dict[str, tuple[str, bytes]]:
    """name -> (suffix, data), from Lutris, else what source_dir already holds."""
    sources = {
        name: find_artwork(stem) or find_dfsmount_art(source_dir, name)
        for name, stem in artwork_paths(paths, slug).items()
    }
    missing = [
        f"{name} (expected {artwork_paths(paths, slug)[name]}.png/.jpg)"
        for name, source in sources.items()
        if source is None
    ]
    if missing:
        raise PackError(f"missing artwork: {', '.join(missing)}")
    return {
        name: (source.suffix, source.read_bytes()) for name, source in sources.items()
    }


def capture_config(paths: LutrisPaths, game: dict[str, Any], source_dir: Path) -> Path:
    config_text = strip_config_keys(
        config_path(paths, game["configpath"])
        .read_text(encoding="utf-8")
        .replace(str(source_dir), ROOT_PLACEHOLDER)
    )

    field_map = load_database_to_config_fields()
    fields = {
        yaml_field: str(game.get(db_column) or "")
        for db_column, yaml_field in field_map.items()
    }
    config_text = set_game_section_fields(config_text, fields)

    destination = dfsmount_config_path(source_dir)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(config_text, encoding="utf-8")
    return destination


def write_art(art: dict[str, tuple[str, bytes]], source_dir: Path) -> None:
    art_dir = dfsmount_art_dir(source_dir)
    art_dir.mkdir(parents=True, exist_ok=True)
    for name, (suffix, data) in art.items():
        # Drop the other format, which could otherwise shadow the new file.
        for extension in ARTWORK_EXTENSIONS:
            (art_dir / f"{name}.{extension}").unlink(missing_ok=True)
        (art_dir / f"{name}{suffix}").write_bytes(data)


def prune_excluded_paths(source_dir: Path) -> None:
    for excluded in EXCLUDED_GAME_PATHS:
        _remove(source_dir / excluded)


def _remove(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path, ignore_errors=True)
    else:
        path.unlink(missing_ok=True)


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: pack.py <source_dir>", file=sys.stderr)
        return 1

    source_dir = Path(sys.argv[1]).resolve()
    paths = LutrisPaths.for_home(Path.home())

    try:
        game = find_game(paths, source_dir)
        art = read_art(paths, game["slug"], source_dir)
        config_file = capture_config(paths, game, source_dir)
        write_art(art, source_dir)
    except (PackError, OSError, sqlite3.Error, yaml.YAMLError) as exc:
        print(f"pack: error: {exc}", file=sys.stderr)
        return 1

    prune_excluded_paths(source_dir)
    print(f"pack: captured '{game['slug']}' Lutris metadata into {config_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
