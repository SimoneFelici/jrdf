import sys
from pathlib import Path

import pytest

from jrdf import main

DEXTER = [
    f"Dexter.Resurrection.S02E{e}.2160p.ATVP.WEB-DL.DV.HDR10+" for e in ("01", "02")
]
DEXTER_DONE = {
    "Dexter Resurrection/Season 02/Dexter Resurrection S02E01.mp4",
    "Dexter Resurrection/Season 02/Dexter Resurrection S02E02.mp4",
}
TAGS = "1080p.WEB-DL.x264-GRP"


@pytest.fixture
def run(tmp_path, monkeypatch):
    """Create the files, run jrdf -T on the given paths and return what's left."""

    def _run(files, paths=None, *flags):
        for file in files:
            (tmp_path / file).parent.mkdir(parents=True, exist_ok=True)
            # the content is the original path, to check that nothing is mixed up
            (tmp_path / file).write_text(file)
        if paths is None:
            paths = sorted(p.name for p in tmp_path.iterdir())
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(sys, "argv", ["jrdf", "-T", *flags, *paths])
        main()
        return {
            str(p.relative_to(tmp_path)): p.read_text()
            for p in Path(tmp_path).rglob("*")
            if p.is_file()
        }

    return _run


def test_releases_share_the_show_folder(run, tmp_path):
    e1, e2 = DEXTER
    release = "DDP5.1.Atmos.H265.MP4-BTM"
    result = run(
        [
            f"{e1}.{release}/{e1}[Ben The Men].mp4",
            f"{e2}.{release}/{e2}[Ben The Men] (2).mp4",
        ]
    )
    assert set(result) == DEXTER_DONE
    assert [p.name for p in tmp_path.iterdir()] == ["Dexter Resurrection"]


def test_season_folder_inside_each_release(run):
    """The layout that jrdf 1.0.3 left behind."""
    files = [
        f"{name}.H265-BTM/Season 02/Dexter Resurrection S02E0{i}.mp4"
        for i, name in enumerate(DEXTER, 1)
    ]
    assert set(run(files)) == DEXTER_DONE


def test_dry_run_changes_nothing(run):
    files = [f"{name}.H265-BTM/{name}.mp4" for name in DEXTER]
    assert set(run(files, None, "-d")) == set(files)


def test_second_run_changes_nothing(run):
    name = f"Series.Name.A.2021.S01E01.Title.Part.1.{TAGS}"
    first = run([f"{name}/{name}.mkv", f"{name}/{name}.en.srt"])
    assert run([]) == first


def test_external_tracks(run):
    name = f"Series.Name.A.2021.S01E01.Title.{TAGS}"
    result = run(
        [
            f"{name}/{name}.mkv",
            f"{name}/{name}.ja.ass",
            f"{name}/{name}.commentary.ja.aac",
            f"{name}/Subs/Italian.forced.srt",
            f"{name}/RARBG.txt",
        ]
    )
    done = "Series Name A (2021)/Season 01/Series Name A (2021) S01E01 Title"
    assert set(result) == {
        f"{done}.mkv",
        f"{done}.ja.ass",
        f"{done}.commentary.ja.aac",
        f"{done}.ita.forced.srt",
        f"{name}/RARBG.txt",
    }


def test_specials(run):
    name = f"Series.Name.A.2021.S00E01.Special.Title.{TAGS}"
    assert set(run([f"{name}/{name}.mkv"])) == {
        "Series Name A (2021)/Season 00/Series Name A (2021) S00E01 Special Title.mkv"
    }


def test_show_folder_keeps_the_provider_id(run):
    show = "Serie B (2020) [tvdbid-12345]"
    assert set(run([f"{show}/Serie.B.S01E01.720p.ts"])) == {
        f"{show}/Season 01/Serie B (2020) S01E01.ts"
    }


def test_show_that_looks_like_an_episode(run):
    assert set(run([f"The 100/The.100.S02E03.{TAGS}.mkv"])) == {
        "The 100/Season 02/The 100 S02E03.mkv"
    }


def test_same_episode_twice(run):
    a, b = f"Show.Name.S01E01.{TAGS}", "Show.Name.S01E01.720p.HDTV.x264-GRP"
    result = run([f"{a}/{a}.mkv", f"{b}/{b}.mkv", f"{b}/{b}.en.srt"])
    assert result == {
        "Show Name/Season 01/Show Name S01E01.mkv": f"{a}/{a}.mkv",
        f"{b}/{b}.mkv": f"{b}/{b}.mkv",
        f"{b}/{b}.en.srt": f"{b}/{b}.en.srt",
    }


def test_multi_part_episode(run):
    pack = f"Show.Name.S02.{TAGS}"
    parts = [f"{pack}/Show.Name.S02E03.Title.Part.{i}.{TAGS}" for i in (1, 2)]
    result = run([f"{p}{ext}" for p in parts for ext in (".mkv", ".en.srt")])
    done = "Show Name/Season 02/Show Name S02E03 Title Part"
    assert result == {
        f"{done} {i}{ext}": f"{p}{ext}"
        for i, p in enumerate(parts, 1)
        for ext in (".mkv", ".en.srt")
    }


def test_loose_files_in_a_downloads_folder(run):
    a, b = f"complete/Show.Name.S02E01.{TAGS}", f"complete/Other.2020.S01E01.{TAGS}"
    result = run(
        [f"{a}.mkv", f"{a}.en.srt", f"{b}.mkv", "complete/notes.txt"],
        [f"{a}.mkv", f"{b}.mkv"],
    )
    assert set(result) == {
        "complete/Show Name/Season 02/Show Name S02E01.mkv",
        "complete/Show Name/Season 02/Show Name S02E01.en.srt",
        "complete/Other (2020)/Season 01/Other (2020) S01E01.mkv",
        "complete/notes.txt",
    }


def test_file_in_its_show_folder(run):
    file = f"Show Name (2021)/show.name.S01E01.{TAGS}.mkv"
    assert set(run([file], [file])) == {
        "Show Name (2021)/Season 01/Show Name (2021) S01E01.mkv"
    }


@pytest.mark.parametrize("as_file", [True, False])
def test_season_folder_or_file_inside_it(run, as_file):
    season = "Show Name (2021)/Season 01"
    file = f"{season}/Show.Name.S01E01.{TAGS}.mkv"
    assert set(run([file], [file if as_file else season])) == {
        f"{season}/Show Name (2021) S01E01.mkv"
    }
