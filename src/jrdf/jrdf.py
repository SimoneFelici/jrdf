#!/usr/bin/env python3

from pathlib import Path
import argparse
import logging
import sys
from guessit import guessit

log = logging.getLogger(__name__)

VIDEO_EXTS = {
    ".3g2",
    ".3gp",
    ".asf",
    ".avi",
    ".divx",
    ".f4v",
    ".flv",
    ".m2ts",
    ".m4v",
    ".mk3d",
    ".mkv",
    ".mov",
    ".mp4",
    ".mpeg",
    ".mpg",
    ".mts",
    ".ogm",
    ".ogv",
    ".rm",
    ".rmvb",
    ".ts",
    ".vob",
    ".webm",
    ".wmv",
    ".wtv",
}
SUBTITLE_EXTS = {
    ".ass",
    ".idx",
    ".mks",
    ".sami",
    ".smi",
    ".srt",
    ".ssa",
    ".sub",
    ".sup",
    ".vtt",
}
AUDIO_EXTS = {
    ".aac",
    ".ac3",
    ".dts",
    ".eac3",
    ".ec3",
    ".flac",
    ".m4a",
    ".mka",
    ".mp3",
    ".ogg",
    ".opus",
    ".wav",
}
TRACK_FLAGS = ("default", "forced", "foreign", "sdh", "cc", "hi")
# https://jellyfin.org/docs/general/server/media/movies/#extras
EXTRA_DIRS = {
    "backdrops",
    "behind the scenes",
    "clips",
    "deleted scenes",
    "extras",
    "featurettes",
    "interviews",
    "other",
    "samples",
    "scenes",
    "shorts",
    "theme-music",
    "trailers",
}
EXTRA_SUFFIXES = (
    "-behindthescenes",
    "-clip",
    "-deleted",
    "-deletedscene",
    "-extra",
    "-featurette",
    "-interview",
    "-other",
    "-scene",
    "-short",
    *(f"{sep}{kind}" for sep in "-._ " for kind in ("sample", "trailer")),
)
FORBIDDEN_CHARS = str.maketrans(dict.fromkeys('<>:"/\\|?*', " "))


class C:
    _enabled = sys.stdout.isatty()

    DIM = "\033[2m" if _enabled else ""
    GREEN = "\033[32m" if _enabled else ""
    YELLOW = "\033[33m" if _enabled else ""
    RED = "\033[31m" if _enabled else ""
    ORANGE = "\033[38;5;208m" if _enabled else ""
    RESET = "\033[0m" if _enabled else ""


def _dry(tag: str) -> str:
    return C.DIM + "[dry-run] " + C.RESET + tag


def _tag_create() -> str:
    return C.GREEN + "[+]" + C.RESET


def _tag_rename() -> str:
    return C.YELLOW + "[*]" + C.RESET


def _tag_remove() -> str:
    return C.RED + "[-]" + C.RESET


def _tag_warn() -> str:
    return C.ORANGE + "[!]" + C.RESET


def _print_rename(src: str, dst: str, dry_run: bool) -> None:
    tag = _dry(_tag_rename()) if dry_run else _tag_rename()
    indent = " " * (len("[dry-run] [*] ") - 3 if dry_run else len("[*] ") - 3)
    arrow = C.DIM + "->" + C.RESET
    print(f"{tag} {src}")
    print(f"{indent}{arrow} {dst}")


def is_video(file: Path) -> bool:
    return file.suffix.lower() in VIDEO_EXTS


def is_season_dir(directory: Path) -> bool:
    return directory.name.startswith("Season ") and directory.name[7:].isdigit()


def in_extra_dir(file: Path, root: Path) -> bool:
    parents = file.relative_to(root).parts[:-1]
    return any(parent.lower() in EXTRA_DIRS for parent in parents)


def is_sample(info) -> bool:
    return "Sample" in as_list(info.get("other"))


def is_extra(file: Path) -> bool:
    name = file.stem.lower()
    return name in ("sample", "trailer") or name.endswith(EXTRA_SUFFIXES)


def season_hint_from_season_dir(file: Path) -> int | None:
    for parent in file.parents:
        if is_season_dir(parent):
            return int(parent.name[7:])
    return None


def as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def first(value):
    values = as_list(value)
    return values[0] if values else None


def get_title(info) -> str | None:
    return first(info.get("title"))


def plain(text: str) -> str:
    return "".join(c for c in text.casefold() if c.isalnum())


def same_title(a: str, b: str) -> bool:
    return plain(a) == plain(b)


def names_the_show(file: Path, info, show: str) -> bool:
    """False for "E13 - Title.mkv", where the title is the one of the episode."""
    title = get_title(info)
    return bool(title) and (
        same_title(title, show) or plain(file.name).startswith(plain(title))
    )


def get_part(info) -> int | None:
    parts = as_list(info.get("part"))
    # more than one means that the parts are together in the same file
    return parts[0] if len(parts) == 1 else None


def with_year(title: str, year) -> str:
    return f"{title} ({year})" if year else title


def clean(name: str) -> str:
    """Remove the characters that Jellyfin forbids."""
    return " ".join(name.translate(FORBIDDEN_CHARS).split())


def folder_name(info) -> str:
    name = with_year(get_title(info), first(info.get("year")))
    for provider in ("imdb", "tmdb", "tvdb"):
        provider_id = first(info.get(f"{provider}_id"))
        if provider_id is not None:
            name += f" [{provider}id-{provider_id}]"
    return clean(name)


def episode_part(episodes) -> str:
    episodes = episodes if isinstance(episodes, list) else [episodes]
    part = f"E{int(episodes[0]):02d}"
    if episodes[0] != episodes[-1]:
        part += f"-E{int(episodes[-1]):02d}"
    return part


def cleanup_empty_source_dirs(
    root: Path, dry_run: bool, planned_sources: set[Path], planned_dsts: set[Path]
):
    candidate_dirs: set[Path] = set()
    for src in planned_sources:
        parent = src.parent
        while parent != root:
            candidate_dirs.add(parent)
            parent = parent.parent

    removable_dirs: set[Path] = set()

    for directory in sorted(candidate_dirs, key=lambda p: len(p.parts), reverse=True):
        if not directory.exists():
            continue

        if dry_run:
            if any(directory in dst.parents for dst in planned_dsts):
                continue
            empty = True
            for child in directory.iterdir():
                if child.is_file() and child not in planned_sources:
                    empty = False
                    break
                if child.is_dir() and child not in removable_dirs:
                    empty = False
                    break

            if empty:
                tag = _dry(_tag_remove())
                print(f"{tag} removing empty directory {directory.relative_to(root)}")
                removable_dirs.add(directory)
        else:
            try:
                directory.rmdir()
                print(
                    f"{_tag_remove()} removed empty directory {directory.relative_to(root)}"
                )
            except OSError:
                pass


def move_file(
    file: Path,
    dst: Path,
    base: Path,
    dry_run: bool,
    planned_dirs: set[Path],
    planned_dsts: set[Path],
) -> bool:
    if dst.exists() or dst in planned_dsts:
        print(f"{_tag_warn()} {dst} already exists, skipping {file.name}")
        return False

    if not dst.parent.exists() and dst.parent not in planned_dirs:
        if dry_run:
            print(f"{_dry(_tag_create())} creating {dst.parent}")
        else:
            dst.parent.mkdir(parents=True)
            print(f"{_tag_create()} creating {dst.parent}")
        planned_dirs.add(dst.parent)

    _print_rename(file.name, str(dst.relative_to(base)), dry_run)
    if not dry_run:
        file.rename(dst)

    planned_dsts.add(dst)
    return True


def is_release_dir(directory: Path, dir_info, video_infos: list) -> bool:
    seasons = as_list(dir_info.get("season"))
    episodes = as_list(dir_info.get("episode"))
    if not get_title(dir_info) or not (seasons or episodes):
        return False

    # guessit reads "Mob Psycho 100" as S01E00 and "12 Monkeys" as the episode 12,
    # but if the files have that same title it's the name of the show
    if any(same_title(get_title(i) or "", directory.name) for i in video_infos):
        return False

    numbered = [i for i in video_infos if i.get("episode") is not None]
    if not numbered:
        return bool(seasons)

    def agrees(info) -> bool:
        season = first(info.get("season"))
        if season is not None and season not in seasons:
            return False
        return not episodes or first(info["episode"]) in episodes

    # without a season there is less to compare, so all the files have to agree
    return (any if seasons else all)(agrees(i) for i in numbered)


def tv_name(info, title: str, year, season: int, episodes) -> str:
    """Series Name (2021) S01E01 Title Part 1"""
    name = f"{with_year(title, year)} S{season:02d}{episode_part(episodes)}"
    episode_title = first(info.get("episode_title"))
    if episode_title:
        name += f" {episode_title}"
    part = get_part(info)
    return clean(f"{name} Part {part}" if part is not None else name)


def track_suffix(file: Path, info) -> str:
    parts = []
    language = first(info.get("subtitle_language") or info.get("language"))
    # a babelfish Language, or the text "und" when guessit only knows it's a subtitle
    code = getattr(language, "alpha3", language)
    if code not in (None, "und", "mul"):
        parts.append(code)
    tokens = file.stem.lower().split(".")
    # without a language next to it, "hi" is Hindi and not hearing impaired
    parts += [f for f in TRACK_FLAGS if f in tokens and (f != "hi" or parts)]
    return "".join(f".{part}" for part in parts) + file.suffix


def match_companion(
    file: Path,
    root: Path,
    videos: dict[Path, dict],
    media_type: str,
    one_title: bool,
):
    """Find the video a file belongs to, and the suffix it keeps after the rename.

    one_title: the folder is the one of a single movie or episode.
    """
    is_track = file.suffix.lower() in SUBTITLE_EXTS | AUDIO_EXTS
    same_name = [
        v
        for v in videos
        if file.name.startswith(
            (v.stem + ".", v.stem + "-", v.stem + "_", v.stem + " ")
        )
    ]
    if same_name:
        video = max(same_name, key=lambda v: (len(v.stem), v.parent == file.parent))
        suffix = file.name[len(video.stem) :]
        # Jellyfin reads languages and flags only after a dot
        return video, "." + suffix[1:] if is_track else suffix

    if not is_track:
        return None

    info = guessit(str(file.relative_to(root)), {"type": media_type})
    log.debug("track: %s guessit: %s", file.name, dict(info))
    suffix = track_suffix(file, info)
    if suffix == file.suffix and file.suffix.lower() in AUDIO_EXTS:
        # nothing says that it's a track, e.g. theme.mp3
        return None

    episode = info.get("episode")
    if one_title and info.get("season") is None:
        # Subs/2_English.srt is the second track, not the one of the episode 2
        episode = None
    if episode is None:
        # e.g. Subs/English.srt, only safe when there is a single video
        matches = list(videos) if len(videos) == 1 else []
    else:
        season = first(info.get("season"))
        part = get_part(info)
        matches = [
            v
            for v, target in videos.items()
            if first(episode) in as_list(target.get("episodes"))
            and season in (None, target.get("season"))
            and part in (None, target.get("part"))
        ]
    if len(matches) != 1:
        return None
    return matches[0], suffix


def find_companions(
    files: list[Path],
    root: Path,
    videos: dict[Path, dict],
    media_type: str,
    one_title: bool,
) -> dict[Path, list[tuple[Path, str]]]:
    companions: dict[Path, list[tuple[Path, str]]] = {v: [] for v in videos}
    if not videos:
        return companions
    for file in files:
        if is_video(file) or in_extra_dir(file, root):
            continue
        match = match_companion(file, root, videos, media_type, one_title)
        if not match:
            continue
        video, suffix = match
        # two tracks with the same language: Name.eng.srt and Name.2.eng.srt
        taken = {s.lower() for _, s in companions[video]}
        number, unique = 1, suffix
        while unique.lower() in taken:
            number += 1
            unique = f".{number}{suffix}"
        companions[video].append((file, unique))
    return companions


def organize_tv(
    directory: Path,
    files: list[Path],
    dry_run: bool,
    planned_dirs: set[Path],
    planned_dsts: set[Path],
    loose: bool = False,
) -> Path:
    dir_info = guessit(directory.name)
    infos = {}
    for file in files:
        if is_video(file) and not in_extra_dir(file, directory):
            info = guessit(str(file.relative_to(directory)), {"type": "episode"})
            log.debug("file: %s guessit: %s", file.name, dict(info))
            if is_sample(info):
                log.debug("SKIP: sample")
                continue
            infos[file] = info

    release = is_release_dir(directory, dir_info, list(infos.values()))
    dir_title = get_title(dir_info)
    # without a title the year is the title, e.g. the show "1923"
    dir_year = first(dir_info.get("year")) if dir_title else None
    show_root = directory.parent / folder_name(dir_info) if release else directory
    base = show_root.parent if release else directory
    # "12 Monkeys" is read as the episode 12 of "Monkeys"
    trust_dir = release or not (
        as_list(dir_info.get("season")) or as_list(dir_info.get("episode"))
    )

    if loose and not release:
        for info in infos.values():
            title = get_title(info)
            if title and not any(
                same_title(title, name) for name in (dir_title or "", directory.name)
            ):
                # e.g. downloads/Show.S01E01.mkv, the folder isn't the show
                show_root = directory / folder_name(info)
                trust_dir = False
    log.debug("dir: %s release=%s show_root=%s", directory.name, release, show_root)

    videos: dict[Path, dict] = {}
    for file, info in infos.items():
        season = first(info.get("season"))
        if season is None:
            season = season_hint_from_season_dir(file)
        if season is None and release:
            season = first(dir_info.get("season"))
        if season is None:
            season = 1

        episodes = info.get("episode")
        if episodes is None and release and len(infos) == 1:
            episodes = dir_info.get("episode")

        title = (dir_title if trust_dir else None) or get_title(info) or directory.name

        if not (
            release or info.get("episode_title") or names_the_show(file, info, title)
        ):
            # guessit needs the show folder too, to find the title of the episode
            full = guessit(str(file.relative_to(directory.parent)), {"type": "episode"})
            episode_title = first(full.get("episode_title")) or ""
            if (
                full.get("episode") == episodes
                and same_title(get_title(full) or "", title)
                and not same_title(episode_title, title)
            ):
                info["episode_title"] = episode_title

        if episodes is None:
            log.debug("SKIP: season=%s episodes=%s title=%r", season, episodes, title)
            continue

        year = (dir_year if trust_dir else None) or first(info.get("year"))
        videos[file] = {
            "season": int(season),
            "episodes": episodes,
            "part": get_part(info),
            "dir": show_root / f"Season {int(season):02d}",
            "name": tv_name(info, title, year, int(season), episodes),
        }

    one_episode = release and dir_info.get("episode") is not None and len(videos) == 1
    companions = find_companions(files, directory, videos, "episode", one_episode)
    moved: set[Path] = set()
    for video, target in videos.items():
        for file, suffix in [(video, video.suffix), *companions[video]]:
            dst = target["dir"] / (target["name"] + suffix)
            if file == dst:
                log.debug("SKIP: already correct")
            elif move_file(file, dst, base, dry_run, planned_dirs, planned_dsts):
                moved.add(file)
            elif file == video:
                break

    cleanup_empty_source_dirs(
        directory.parent if release else directory, dry_run, moved, planned_dsts
    )
    if release:
        for file in files:
            if file not in moved:
                left = file.relative_to(directory.parent)
                print(f"{_tag_warn()} not moved: {left}")
    return show_root


def change_dir_tv(
    directory: Path,
    dry_run: bool,
    planned_dirs: set[Path],
    planned_dsts: set[Path],
):
    files = sorted(f for f in directory.rglob("*") if f.is_file())
    root = directory.parent if is_season_dir(directory) else directory
    show_root = organize_tv(root, files, dry_run, planned_dirs, planned_dsts)
    if show_root == directory:
        rename_directory_if_possible(directory, dry_run)


def with_companions(video: Path) -> list[Path]:
    """A single video and the files next to it that have its name."""
    siblings = [f for f in video.parent.iterdir() if f.is_file()]
    stems = [f.stem for f in siblings if is_video(f)]

    def owner(file: Path) -> str:
        return max((s for s in stems if file.name.startswith(s)), key=len, default="")

    return sorted(
        f
        for f in siblings
        if f == video or (not is_video(f) and owner(f) == video.stem)
    )


def change_file_tv(
    path: Path,
    dry_run: bool,
    planned_dirs: set[Path],
    planned_dsts: set[Path],
):
    in_season = is_season_dir(path.parent)
    organize_tv(
        path.parent.parent if in_season else path.parent,
        with_companions(path),
        dry_run,
        planned_dirs,
        planned_dsts,
        loose=not in_season,
    )


def guess_movie(name: str) -> dict:
    info = guessit(name, {"type": "movie"})
    log.debug("movie: %s guessit: %s", name, dict(info))
    return info


def is_episode(info) -> bool:
    """S01E01 is found even when guessit is told that it's a movie."""
    return info.get("season") is not None and info.get("episode") is not None


def is_movie_dir(directory: Path, dir_info, info) -> bool:
    """True for the folder of this movie, False for one that only contains it."""
    title, dir_title = get_title(info), get_title(dir_info)
    if title and any(same_title(title, t) for t in (dir_title or "", directory.name)):
        return True
    if not dir_title:
        return False

    # different titles, e.g. a release folder with an obfuscated or translated file
    year = first(info.get("year"))
    if dir_info.get("year"):
        return year is None or year in as_list(dir_info["year"])
    is_release = any(
        dir_info.get(tag)
        for tag in ("source", "screen_size", "video_codec", "release_group")
    )
    return year is None and is_release


def movie_name(dir_info, infos: list) -> str:
    """Movie (2021) [imdbid-tt1234567], dir_info wins over the files."""
    known = [i for i in (dir_info, *infos) if i]
    movie = {
        key: next((i[key] for i in known if i.get(key)), None)
        for key in ("title", "year", "imdb_id", "tmdb_id", "tvdb_id")
    }
    # "The Godfather Part III", but not the two halves of the same movie
    part = get_part(dir_info or {})
    if part is None and not (dir_info and dir_info.get("year")):
        parts = {get_part(i) for i in infos}
        part = parts.pop() if len(parts) == 1 else None
    if part is not None:
        movie["title"] = f"{get_title(movie)} Part {part}"
    return folder_name(movie)


def stack_suffix(info, infos: list) -> str:
    """-cd1 or -part1, for a movie split in more files."""
    cd = first(info.get("cd"))
    if cd is not None:
        return f"-cd{cd}"
    part = get_part(info)
    if part is not None and len({get_part(i) for i in infos}) > 1:
        return f"-part{part}"
    return ""


def version_labels(videos: dict[Path, dict], name: str) -> dict[Path, str]:
    """What follows the name, with only the tags needed to tell the versions apart.

    A single video has none, two versions become " - 1080p" and " - 720p".
    """
    infos = list(videos.values())
    stacks = {v: stack_suffix(info, infos) for v, info in videos.items()}

    def unique(labels: dict[Path, str]) -> bool:
        return len({(stacks[v], labels[v].lower()) for v in videos}) == len(videos)

    labels = dict.fromkeys(videos, "")
    tags: list[str] = []
    for more in (
        [],
        ["edition", "screen_size"],
        ["source"],
        ["video_codec"],
        ["release_group"],
    ):
        tags += more
        for v, info in videos.items():
            values = [str(value) for tag in tags for value in as_list(info.get(tag))]
            labels[v] = clean(" ".join(values))
        if unique(labels):
            break
    else:
        # nothing that guessit knows, keep the labels that are already there
        for v in videos:
            _, found, label = v.stem.partition(f"{name} - ")
            labels[v] = label.removesuffix(stacks[v]) if found else ""

    return {
        v: (f" - {label}" if label else "") + stacks[v] for v, label in labels.items()
    }


def move_movie(
    videos: dict[Path, dict],
    files: list[Path],
    root: Path,
    folder: Path,
    name: str,
    dry_run: bool,
    planned_dirs: set[Path],
    planned_dsts: set[Path],
) -> None:
    labels = version_labels(videos, name)
    companions = find_companions(files, root, videos, "movie", True)

    moved: set[Path] = set()
    for video in videos:
        for file, suffix in [(video, video.suffix), *companions[video]]:
            dst = folder / f"{name}{labels[video]}{suffix}"
            if file == dst:
                log.debug("SKIP: already correct")
            elif move_file(file, dst, root, dry_run, planned_dirs, planned_dsts):
                moved.add(file)
            elif file == video:
                break
    cleanup_empty_source_dirs(root, dry_run, moved, planned_dsts)


def rename_directory(directory: Path, name: str, dry_run: bool) -> None:
    if directory.name == name:
        return
    if dry_run:
        print(f"{_dry(_tag_create())} {directory.name} -> {name}")
    else:
        directory.rename(directory.with_name(name))
        print(f"{_tag_create()} {directory.name} -> {name}")


def change_movie_dir(
    directory: Path,
    dry_run: bool,
    planned_dirs: set[Path],
    planned_dsts: set[Path],
):
    children = sorted(directory.iterdir())
    dir_info = guess_movie(directory.name)
    is_disc = any(
        c.is_dir() and c.name.upper() in ("BDMV", "VIDEO_TS") for c in children
    )

    videos = {
        f: guess_movie(f.name)
        for f in children
        if f.is_file() and is_video(f) and not is_extra(f)
    }
    videos = {f: i for f, i in videos.items() if not is_sample(i)}

    if is_disc:
        videos = {}
        if not is_movie_dir(directory, dir_info, {}):
            return
    elif not videos:
        log.debug("SKIP: no videos in %s", directory)
        return
    else:
        main = max(videos, key=lambda f: f.stat().st_size)
        known = {
            (plain(get_title(i)), first(i["year"]))
            for i in videos.values()
            if get_title(i) and i.get("year")
        }
        if len(known) > 1 or not is_movie_dir(directory, dir_info, videos[main]):
            # a folder with more movies, each one goes in its own
            for video, info in videos.items():
                if get_title(info) and info.get("year"):
                    change_loose_movie(video, dry_run, planned_dirs, planned_dsts)
                else:
                    print(f"{_tag_warn()} which movie is it? skipping {video.name}")
            return

        # the other versions and parts, everything else keeps its name
        title = get_title(videos[main]) or ""
        videos = {
            f: i
            for f, i in videos.items()
            if f == main or (title and same_title(get_title(i) or "", title))
        }

    infos = list(videos.values())
    if any(is_episode(i) for i in (dir_info, *infos)):
        print(f"{_tag_warn()} {directory.name} looks like an episode, use -T")
        return

    # "2012" is read as a year, but the file knows that it's the title
    trust_dir = bool(get_title(dir_info))
    name = movie_name(dir_info if trust_dir else None, infos)
    new_path = directory.with_name(name)
    if new_path != directory and (new_path.exists() or new_path in planned_dirs):
        print(f"{_tag_warn()} {new_path} already exists, skipping {directory.name}")
        return
    planned_dirs.add(new_path)

    if videos:
        files = sorted(f for f in directory.rglob("*") if f.is_file())
        others = [f for f in files if is_video(f) and f not in videos]
        # the subtitles of an extra aren't the ones of the movie
        files = [
            f for f in files if not any(f.name.startswith(f"{o.stem}.") for o in others)
        ]
        move_movie(
            videos,
            files,
            directory,
            directory,
            name,
            dry_run,
            planned_dirs,
            planned_dsts,
        )
    rename_directory(directory, name, dry_run)


def change_loose_movie(
    file: Path,
    dry_run: bool,
    planned_dirs: set[Path],
    planned_dsts: set[Path],
):
    info = guess_movie(file.name)
    if is_episode(info):
        print(f"{_tag_warn()} {file.name} looks like an episode, use -T")
        return
    if not get_title(info) or is_extra(file) or is_sample(info):
        log.debug("SKIP: %s", file.name)
        return

    name = movie_name(None, [info])
    move_movie(
        {file: info},
        with_companions(file),
        file.parent,
        file.parent / name,
        name,
        dry_run,
        planned_dirs,
        planned_dsts,
    )


def rename_directory_if_possible(directory: Path, dry_run: bool):
    info = guessit(directory.name)

    if get_title(info) and info.get("year"):
        new_path = directory.with_name(folder_name(info))
        if new_path != directory and new_path.exists():
            print(f"{_tag_warn()} {new_path} already exists, skipping {directory.name}")
            return
        rename_directory(directory, new_path.name, dry_run)


def parse_args():
    parser = argparse.ArgumentParser(
        prog="jrdf",
        description="Just Rename the Damn Files",
    )
    parser.add_argument("paths", nargs="+", help="File or directory to rename")

    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "-M",
        "--movie",
        action="store_true",
        help="Movie mode (one folder for each movie)",
    )
    mode.add_argument(
        "-T",
        "--tv",
        action="store_true",
        help="TV mode (renames all episodes and organize)",
    )

    parser.add_argument(
        "-d", "--dry-run", action="store_true", help="Run without writing the changes"
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Show debug info from guessit parsing",
    )

    return parser.parse_args()


def jrdf() -> None:
    args = parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="[~] %(message)s",
    )

    planned_dirs: set[Path] = set()
    planned_dsts: set[Path] = set()

    paths = []
    for path_str in args.paths:
        path = Path(path_str).expanduser().resolve()
        if path.exists():
            paths.append(path)
        else:
            print(f"{path} not found")

    movie_dirs: set[Path] = set()
    for path in paths:
        if path.parent in movie_dirs or not path.exists():
            # already moved together with another path
            continue

        if args.tv:
            if path.is_dir():
                change_dir_tv(path, args.dry_run, planned_dirs, planned_dsts)
            else:
                change_file_tv(path, args.dry_run, planned_dirs, planned_dsts)
            continue

        if path.is_file():
            if not is_video(path):
                continue
            directory = path.parent
            if not is_movie_dir(
                directory, guess_movie(directory.name), guess_movie(path.name)
            ):
                change_loose_movie(path, args.dry_run, planned_dirs, planned_dsts)
                continue
            path = directory
        movie_dirs.add(path)
        change_movie_dir(path, args.dry_run, planned_dirs, planned_dsts)
