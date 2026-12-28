"""Strange names and strange trees, checked against the Jellyfin conventions.

https://jellyfin.org/docs/general/server/media/movies/
https://jellyfin.org/docs/general/server/media/shows/

Most names are real ones, taken from guessit's own tests:
https://github.com/guessit-io/guessit/tree/develop/guessit/test
"""

import random
import shutil
import string
import sys
import tempfile
from pathlib import Path

import pytest

from jrdf import main


@pytest.fixture
def run(monkeypatch):
    """Create the files, run jrdf and return {new path: original path}.

    files is a list, or a dict with the size when the biggest one matters.
    """
    # not tmp_path: -M gives guessit the whole path, and the numbers
    # in "pytest-12/test_name_2012_0" could be taken for a year or an episode
    name = "".join(random.choices(string.ascii_lowercase, k=16))
    root = Path(tempfile.gettempdir()) / name
    root.mkdir()

    def _run(mode, files, paths=None, *flags):
        for file in files:
            size = files[file] if isinstance(files, dict) else 0
            (root / file).parent.mkdir(parents=True, exist_ok=True)
            (root / file).write_text(file + "\n" + "x" * size)
        if paths is None:
            paths = sorted({file.split("/")[0] for file in files})
        monkeypatch.chdir(root)
        monkeypatch.setattr(sys, "argv", ["jrdf", mode, *flags, "--", *paths])
        main()
        return {
            str(p.relative_to(root)): p.read_text().split("\n")[0]
            for p in root.rglob("*")
            if p.is_file()
        }

    yield _run
    monkeypatch.undo()
    shutil.rmtree(root)


def same(*files):
    """The files that have to stay where they are."""
    return {file: file for file in files}


# --------------------------------------------------------------------- movies

# release folder with a file of the same name -> Movie (year)
MOVIES = {
    # numbers and years in the title
    "2012.2009.720p.BluRay.x264.DTS WiKi.mkv": "2012 (2009)",
    "2001.A.Space.Odyssey.1968.HDDVD.1080p.DTS.x264.dxva EuReKA.mkv": "2001 A Space Odyssey (1968)",
    "1.Angry.Man.1957.mkv": "1 Angry Man (1957)",
    "12.Angry.Men.1957.mkv": "12 Angry Men (1957)",
    "123.Angry.Men.1957.mkv": "123 Angry Men (1957)",
    "Ghost.In.The.Shell.2.0.2008.1080p.BluRay.x264-MOOVEE.mkv": "Ghost In The Shell 2.0 (2008)",
    "M3GAN.2.0.2025.UNRATED.1080p.BluRay.x264-ROEN.mkv": "M3GAN 2.0 (2025)",
    "Bad Santa 2 2016 THEATRiCAL FRENCH BDRip XviD-EXTREME.avi": "Bad Santa 2 (2016)",
    "www.1TamilMV.pics - 777 Charlie (2022) 720p x264.mkv": "777 Charlie (2022)",
    # titles that look like something else
    "Us.2019.mkv": "Us (2019)",
    "It.Ends.With.Us.2024.1080p.mkv": "It Ends With Us (2024)",
    "xXx.2002.1080p.mkv": "xXx (2002)",
    "F1.The.Movie.2025.1080p.AMZN.WEB-DL.DDP5.1.Atmos.H.264-BYNDR.mkv": "F1 The Movie (2025)",
    "The.Collector.2009.1080p.mkv": "The Collector (2009)",
    "The.Convert.2024.1080p.mkv": "The Convert (2024)",
    "Opus.2025.Hybrid.2160p.WEB-DL.DV.HDR.DDP5.1.Atmos.H265-AOC.mkv": "Opus (2025)",
    "Special.Correspondents.2016.iTA.ENG.4K.2160p.NetflixUHD.TeamPremium.mp4": "Special Correspondents (2016)",
    "We.Are.X.2016.LIMITED.BDRip.x264-BiPOLAR.mkv": "We Are X (2016)",
    "The.Immigrant.1917.1080p.BluRay.x264-GRP.mkv": "The Immigrant (1917)",
    # punctuation, accents and other alphabets
    "Howl's_Moving_Castle_(2004)_[720p,HDTV,x264,DTS]-FlexGet.avi": "Howl's Moving Castle (2004)",
    "The.Director’s.Notebook.2006.Blu-Ray.x264.DXVA.720p.AC3-de[42].mkv": "The Director’s Notebook (2006)",
    "X-Men.Apocalypse.2016.complete.hdts.pcm.TrueFrench-Scarface45.avi": "X-Men Apocalypse (2016)",
    "Mise à Sac (Alain Cavalier, 1967) [Vhs.Rip.Vff].avi": "Mise à Sac (1967)",
    "[阿维达].Avida.2006.FRENCH.DVDRiP.XViD-PROD.avi": "Avida (2006)",
    "Indiana.Jones.and.the.Temple.of.Doom.1984.HDTV.720p.x264.AC3.5.1-REDµX.mkv": "Indiana Jones and the Temple of Doom (1984)",
    # junk around the title
    "www.TamilBlasters.vip - Shang-Chi (2021) 720p BDRip x264.mkv": "Shang-Chi (2021)",
    "[nextorrent.org] Bienvenue.Au.Gondwana.2016.FRENCH.DVDRiP.XViD-AViTECH.avi": "Bienvenue Au Gondwana (2016)",
    "The Rack (VHS) [1956] Paul Newman.avi": "The Rack (1956)",
    "Youth.In.Revolt.(Be.Bad).2009.MULTI.1080p.LAME3*92-MEDIOZZ.mkv": "Youth In Revolt (2009)",
    "Test (2013) [WEBDL-1080p] [x264 AC3] [ENG+RU+PT] [NTb].mkv": "Test (2013)",
    "FROZEN [2010] LiMiTED DVDRip H262 AAC[ ENG SUBS]-MANTESH.avi": "FROZEN (2010)",
}


@pytest.mark.parametrize("name, movie", MOVIES.items(), ids=MOVIES.values())
def test_movie_release(run, name, movie):
    file = Path(name)
    path = f"{file.stem}/{name}"
    assert run("-M", [path]) == {f"{movie}/{movie}{file.suffix}": path}


@pytest.mark.parametrize("movie", MOVIES.values())
def test_right_movie_stays_the_same(run, movie):
    files = same(f"{movie}/{movie}.mkv")
    assert run("-M", files.keys()) == files


@pytest.mark.parametrize("labels", [(" - 1080p", " - 720p"), ("-cd1", "-cd2")])
def test_right_versions_and_cds_stay_the_same(run, labels):
    files = same(*(f"Moon (2009)/Moon (2009){label}.mkv" for label in labels))
    assert run("-M", files.keys()) == files


# folder and file don't have the same name, only one of the two makes sense
@pytest.mark.parametrize(
    "path, movie",
    [
        ("Somewhere.2010.DVDRip.XviD-iLG/i-smwhr.avi", "Somewhere (2010)"),
        (
            "Cosmopolis.2012.LiMiTED.720p.BluRay.x264-AN0NYM0US[bb]/ano-cosmo.720p.mkv",
            "Cosmopolis (2012)",
        ),
        (
            "American.The.Bill.Hicks.Story.2009.DVDRip.XviD-EPiSODE.[UsaBit.com]/UsaBit.com_esd-americanbh.avi",
            "American The Bill Hicks Story (2009)",
        ),
        (
            "Dead Man Down (2013) BRRiP XViD DD5_1 Custom NLSubs =-_lt Q_o_Q gt-=_/XD607ebb-BRc59935-5155473f-1c5f49.avi",
            "Dead Man Down (2013)",
        ),
        (
            "How.To.Be.Single.2016.1080p.BluRay.x264-BLOW/blow-how.to.be.single.2016.1080p.bluray.x264.mkv",
            "How To Be Single (2016)",
        ),
        (
            "La Science des Rêves (2006)/La.Science.Des.Reves.FRENCH.DVDRip.XviD-MP-AceBot.avi",
            "La Science des Rêves (2006)",
        ),
        (
            "Fear and Loathing in Las Vegas (1998)/Fear.and.Loathing.in.Las.Vegas.720p.HDDVD.DTS.x264-ESiR.mkv",
            "Fear and Loathing in Las Vegas (1998)",
        ),
        (
            "21 (2008)/21.(2008).DVDRip.x264.AC3-FtS.[sharethefiles.com].mkv",
            "21 (2008)",
        ),
        (
            "9 (2009)/9.2009.Blu-ray.DTS.720p.x264.HDBRiSe.[sharethefiles.com].mkv",
            "9 (2009)",
        ),
        ("Wild Zero (2000)/Wild.Zero.DVDivX-EPiC.avi", "Wild Zero (2000)"),
    ],
)
def test_movie_folder_and_file_disagree(run, path, movie):
    assert run("-M", [path]) == {f"{movie}/{movie}{Path(path).suffix}": path}


def test_movie_sample_and_junk(run):
    d = "Kes.1969.1080p.BluRay.FLAC1.0.x264-DON"
    files = [
        f"{d}/{d}.mkv",
        f"{d}/Sample/kes-sample.mkv",
        f"{d}/sample.mkv",
        f"{d}/RARBG.txt",
    ]
    assert run("-M", files) == {
        "Kes (1969)/Kes (1969).mkv": files[0],
        "Kes (1969)/Sample/kes-sample.mkv": files[1],
        "Kes (1969)/sample.mkv": files[2],
        "Kes (1969)/RARBG.txt": files[3],
    }


def test_movie_extras_and_images_keep_their_names(run):
    d = "Heat.1995.1080p.BluRay.x264-GRP"
    extras = [
        "trailers/trailer1.mp4",
        "behind the scenes/Finding the right score.mp4",
        "interviews/Interview with the Director.mp4",
        "Making of-behindthescenes.mp4",
        "poster.jpg",
        "backdrop-1.jpg",
        "theme.mp3",
    ]
    result = run("-M", {f"{d}/{d}.mkv": 1000, **{f"{d}/{e}": 0 for e in extras}})
    assert result == {
        "Heat (1995)/Heat (1995).mkv": f"{d}/{d}.mkv",
        **{f"Heat (1995)/{e}": f"{d}/{e}" for e in extras},
    }


def test_movie_dry_run(run):
    files = same(*(f"{Path(n).stem}/{n}" for n in MOVIES))
    assert run("-M", files.keys(), None, "-d") == files


def test_same_movie_twice(run):
    a, b = (
        "The.Boss.Baby.2017.HDCAM.XviD-MrGrey",
        "The.Boss.Baby.2017.BluRay.1080p.DTS-ES.x264-PRoDJi",
    )
    result = run("-M", [f"{a}/{a}.avi", f"{b}/{b}.mkv"])
    # nothing is lost or overwritten, whatever name the second one gets
    assert sorted(result.values()) == sorted([f"{a}/{a}.avi", f"{b}/{b}.mkv"])
    assert any(new.startswith("The Boss Baby (2017)/") for new in result)


@pytest.mark.parametrize(
    "name, movie",
    [
        (
            "The.Taking.of.Pelham.1.2.3.2009.1080p.BluRay.DTS.x264-EbP",
            "The Taking of Pelham 1.2.3 (2009)",
        ),
        ("Jackass.2.5.2007.DVDRip.x264.AC3-DEEP", "Jackass 2.5 (2007)"),
        ("Jackass.3.5.2011.Unrated.720p.BluRay.DD5.1.x264-EbP", "Jackass 3.5 (2011)"),
    ],
)
def test_movie_that_looks_like_an_episode(run, name, movie):
    assert run("-M", [f"{name}/{name}.mkv"]) == {
        f"{movie}/{movie}.mkv": f"{name}/{name}.mkv"
    }


@pytest.mark.parametrize(
    "name, movie",
    [
        ("REDLINE (BD 1080p H264 10bit FLAC) [3xR]", "REDLINE"),
        ("Hua.Mulan.BRRIP.MP4.x264.720p-HR", "Hua Mulan"),
        (
            "The.Arrival.4K.HDR.HEVC.10bit.BT2020.DTS.HD-MA-MadVR.HDR10.Dolby.Vision-VISIONPLUSHDR1000",
            "The Arrival",
        ),
    ],
)
def test_movie_without_year(run, name, movie):
    assert run("-M", [f"{name}/{name}.mkv"]) == {
        f"{movie}/{movie}.mkv": f"{name}/{name}.mkv"
    }


def test_movie_external_tracks(run):
    d = "Life.Of.Pi.2012.1080p.BluRay.DTS.x264.D-Z0N3"
    tracks = [
        ".en.forced.srt",
        ".default.ita.srt",
        ".English Commentary.en.mp3",
        ".nfo",
    ]
    m = "Life Of Pi (2012)/Life Of Pi (2012)"
    assert run("-M", [f"{d}/{d}.mkv", *(f"{d}/{d}{t}" for t in tracks)]) == {
        f"{m}.mkv": f"{d}/{d}.mkv",
        **{f"{m}{t}": f"{d}/{d}{t}" for t in tracks},
    }


def test_movie_subs_folder(run):
    d = "Congo.The.Grand.Inga.Project.2013.720p.BluRay.H264.AAC-RARBG"
    m = "Congo The Grand Inga Project (2013)/Congo The Grand Inga Project (2013)"
    assert run("-M", [f"{d}/{d}.mp4", f"{d}/Subs/2_English.srt"]) == {
        f"{m}.mp4": f"{d}/{d}.mp4",
        f"{m}.eng.srt": f"{d}/Subs/2_English.srt",
    }


def test_movie_provider_id(run):
    d = "Movie.Name.2020.{tmdb-12345}.1080p.x264-GRP"
    m = "Movie Name (2020) [tmdbid-12345]"
    assert run("-M", [f"{d}/{d}.mkv"]) == {f"{m}/{m}.mkv": f"{d}/{d}.mkv"}


def test_movie_in_two_cds(run):
    d = "Blade Runner (1982)"
    cds = [
        f"{d}/Blade.Runner.(1982).(Director's.Cut).CD{i}.DVDRip.XviD.AC3-WAF.avi"
        for i in (1, 2)
    ]
    assert run("-M", cds) == {f"{d}/{d}-cd1.avi": cds[0], f"{d}/{d}-cd2.avi": cds[1]}


def test_movie_in_two_versions(run):
    d = "Open Season 2 (2008)"
    files = [f"{d}/{d} - Bluray-{size}.x264.DTS.mkv" for size in ("1080p", "720p")]
    assert run("-M", files) == {
        f"{d}/{d} - 1080p.mkv": files[0],
        f"{d}/{d} - 720p.mkv": files[1],
    }


def test_movie_bluray_disc(run):
    d = "The.Matrix.1999.COMPLETE.BLURAY-GRP"
    disc = ["BDMV/index.bdmv", "BDMV/STREAM/00000.m2ts", "BDMV/STREAM/00001.m2ts"]
    assert run("-M", [f"{d}/{f}" for f in disc]) == {
        f"The Matrix (1999)/{f}": f"{d}/{f}" for f in disc
    }


def test_movie_loose_file(run):
    file = "complete/Moon_(2009).mkv"
    assert run("-M", [file], [file]) == {"complete/Moon (2009)/Moon (2009).mkv": file}


def test_movie_forbidden_characters(run):
    name = "Star Wars: Episode IV - A New Hope (2004) Special Edition"
    (new,) = run("-M", [f"{name}/{name}.mkv"])
    assert not set('<>:"\\|?*') & set(new)


def test_movie_part_of_the_title(run):
    """Without the part it would be the first Godfather."""
    d = "The.Godfather.Part.III.1990.1080p.BluRay.x264-GRP"
    m = "The Godfather Part 3 (1990)"
    assert run("-M", [f"{d}/{d}.mkv"]) == {f"{m}/{m}.mkv": f"{d}/{d}.mkv"}
    assert run("-M", [], [m]) == {f"{m}/{m}.mkv": f"{d}/{d}.mkv"}


def test_movie_split_in_parts(run):
    d = "Movie Name (2010)"
    parts = [f"{d}/Movie.Name.2010.Part.{i}.DVDRip.x264-GRP.avi" for i in (1, 2)]
    assert run("-M", parts) == {
        f"{d}/{d}-part{i}.avi": part for i, part in enumerate(parts, 1)
    }


def test_movie_versions_with_other_labels(run):
    """The labels are free, the ones that guessit doesn't know have to stay."""
    d = "Movie Name (2010)"
    files = same(f"{d}/{d} - Black and White.mkv", f"{d}/{d} - Colour.mkv")
    assert run("-M", files.keys()) == files


@pytest.mark.parametrize(
    "arg", ["complete", "complete/Kes.1969.1080p.BluRay.FLAC1.0.x264-DON.mkv"]
)
def test_folder_with_many_movies(run, arg):
    """A folder of movies isn't the folder of its biggest movie."""
    kes = "complete/Kes.1969.1080p.BluRay.FLAC1.0.x264-DON"
    martian = "complete/The.Martian.2015.4K.UHD.UPSCALED-ETRG"
    result = run("-M", [f"{kes}.mkv", f"{kes}.en.srt", f"{martian}.mkv"], [arg])
    done = "complete/The Martian (2015)/The Martian (2015)"
    assert result == {
        "complete/Kes (1969)/Kes (1969).mkv": f"{kes}.mkv",
        "complete/Kes (1969)/Kes (1969).en.srt": f"{kes}.en.srt",
        (f"{done}.mkv" if arg == "complete" else f"{martian}.mkv"): f"{martian}.mkv",
    }


def test_movie_all_its_files_as_arguments(run):
    """jrdf -M folder/*"""
    d = "Life.Of.Pi.2012.1080p.BluRay.DTS.x264.D-Z0N3"
    files = [f"{d}/{d}.en.srt", f"{d}/{d}.mkv", f"{d}/poster.jpg"]
    assert run("-M", files, files) == {
        "Life Of Pi (2012)/Life Of Pi (2012).en.srt": files[0],
        "Life Of Pi (2012)/Life Of Pi (2012).mkv": files[1],
        "Life Of Pi (2012)/poster.jpg": files[2],
    }


def test_episode_in_movie_mode(run):
    d = "12.Monkeys.S01E12.FRENCH.BDRip.x264-VENUE"
    files = same(f"{d}/{d}.mkv", f"complete/{d}.mkv")
    assert run("-M", files.keys(), [d, f"complete/{d}.mkv"]) == files


def test_tracks_that_are_not_of_the_movie(run):
    d = "Heat.1995.1080p.BluRay.x264-GRP"
    others = [
        "trailers/trailer1.en.srt",
        "Making of-behindthescenes.en.srt",
        "theme-music/intro.mp3",
    ]
    files = {f"{d}/{d}.mkv": 1000, f"{d}/Making of-behindthescenes.mkv": 0}
    result = run("-M", {**files, **{f"{d}/{o}": 0 for o in others}})
    assert result == {
        "Heat (1995)/Heat (1995).mkv": f"{d}/{d}.mkv",
        "Heat (1995)/Making of-behindthescenes.mkv": f"{d}/Making of-behindthescenes.mkv",
        **{f"Heat (1995)/{o}": f"{d}/{o}" for o in others},
    }


def test_episode_subtitles_in_a_movie_folder(run):
    d = "Kes.1969.1080p.BluRay.FLAC1.0.x264-DON"
    other = "Wheels.S03E06.720p.HDTV.x264-IMMERSE.srt"
    assert run("-M", [f"{d}/{d}.mkv", f"{d}/{other}"]) == {
        "Kes (1969)/Kes (1969).mkv": f"{d}/{d}.mkv",
        f"Kes (1969)/{other}": f"{d}/{other}",
    }


# ------------------------------------------------------------------------- tv

# release folder with a file of the same name -> Series S01E01 Title
EPISODES = {
    # numbers in the title
    "the.100.109.hdtv-lol.mp4": "the 100 S01E09",
    "2.Broke.Girls.S03E10.480p.HDTV.x264-mSD.mkv": "2 Broke Girls S03E10",
    "12.Monkeys.S01E12.FRENCH.BDRip.x264-VENUE.mkv": "12 Monkeys S01E12",
    "1923.S02E04.1080p.mkv": "1923 S02E04",
    "The.Mentalist.2x21.18-5-4.ENG.-.sub.FR.HDTV.XviD-AlFleNi-TeaM.[tvu.org.ru].avi": "The Mentalist S02E21 18-5-4",
    # other ways to write S01E01
    "new.girl.117.hdtv-lol.mp4": "new girl S01E17",
    "The Sopranos - [05x07] - In Camelot.mp4": "The Sopranos S05E07 In Camelot",
    "Parks_and_Recreation-s03-e02-Flu_Season.mkv": "Parks and Recreation S03E02 Flu Season",
    "Da Vinci's Demons - 1x04 - The Magician.mkv": "Da Vinci's Demons S01E04 The Magician",
    "Game of Thrones S03E06 1080i HDTV DD5.1 MPEG2-TrollHD.ts": "Game of Thrones S03E06",
    # more episodes in a file
    "Wheels.S03E01E02.720p.HDTV.x264-IMMERSE.mkv": "Wheels S03E01-E02",
    "Wheels.S03E01-04.720p.HDTV.x264-IMMERSE.mkv": "Wheels S03E01-E04",
    "Kaamelott - 5x44x45x46x47x48x49x50.avi": "Kaamelott S05E44-E50",
    "Astro.Le.Petit.Robot.S01E01+02.FRENCH.DVDRiP.X264.INT-BOOLZ.mkv": "Astro Le Petit Robot S01E01-E02",
    # strange titles
    "J.A.G - 1x01 - A New Life.avi": "J.A.G S01E01 A New Life",
    "Marvels.Agents.of.S.H.I.E.L.D-S01E06.720p.HDTV.X264-DIMENSION.mkv": "Marvels Agents of S.H.I.E.L.D S01E06",
    "The.Simpsons.S24E03.Adventures.in.Baby-Getting.720p.WEB-DL.DD5.1.H.264-CtrlHD.mkv": "The Simpsons S24E03 Adventures in Baby-Getting",
    "Family.Guy.S13E14.JOLO.German.AC3D.DL.720p.WebHD.x264-CDD.mkv": "Family Guy S13E14 JOLO",
    "Elementary.S01E01.Pilot.DVDSCR.x264.PREAiR-NoGRP.mkv": "Elementary S01E01 Pilot",
    "Homeland.S05E11.Our.Man.in.Damascus.German.Sub.720p.HDTV.x264.iNTERNAL-BaCKToRG.mkv": "Homeland S05E11 Our Man in Damascus",
    "Once.Upon.a.Time.S05E19.HDTV.x264.REPACK-LOL[ettv].mkv": "Once Upon a Time S05E19",
    # year, part and specials
    "Doctor.Who.2005.S04E06.FRENCH.LD.DVDRip.XviD-TRACKS.avi": "Doctor Who (2005) S04E06",
    "merlin_2008.5x02.arthurs_bane_part_two.repack.720p_hdtv_x264-fov.mkv": "merlin (2008) S05E02 arthurs bane Part 2",
    "Total.Forgiveness.S00E01.INTERNAL.Grant.OBrien.1080p.x265-NOXXUS.mkv": "Total Forgiveness S00E01 Grant OBrien",
}


def episode_path(episode, suffix):
    """Series S01E01 Title -> Series/Season 01/Series S01E01 Title.mkv"""
    words = episode.split(" ")
    i = next(i for i, w in enumerate(words) if w[0] == "S" and w[1:3].isdigit())
    return f"{' '.join(words[:i])}/Season {words[i][1:3]}/{episode}{suffix}"


@pytest.mark.parametrize("name, episode", EPISODES.items(), ids=EPISODES.values())
def test_episode_release(run, name, episode):
    file = Path(name)
    path = f"{file.stem}/{name}"
    assert run("-T", [path]) == {episode_path(episode, file.suffix): path}


@pytest.mark.parametrize("name, episode", EPISODES.items(), ids=EPISODES.values())
def test_episode_loose_file(run, name, episode):
    path = f"complete/{name}"
    new = episode_path(episode, Path(name).suffix)
    assert run("-T", [path], [path]) == {f"complete/{new}": path}


@pytest.mark.parametrize("episode", EPISODES.values())
def test_right_episode_stays_the_same(run, episode):
    files = same(episode_path(episode, ".mkv"))
    assert run("-T", files.keys()) == files


# guessit reads these show folders as a year or as an episode
@pytest.mark.parametrize("as_file", [True, False])
@pytest.mark.parametrize(
    "path, new",
    [
        ("1923/1923.S02E04.1080p.mkv", "1923/Season 02/1923 S02E04.mkv"),
        (
            "12 Monkeys/12.Monkeys.S01E12.FRENCH.BDRip.x264-VENUE.mkv",
            "12 Monkeys/Season 01/12 Monkeys S01E12.mkv",
        ),
        (
            "Mob Psycho 100/Mob Psycho 100 - 09 [1080p].mkv",
            "Mob Psycho 100/Season 01/Mob Psycho 100 S01E09.mkv",
        ),
        ("The 100/the.100.109.hdtv-lol.mp4", "The 100/Season 01/the 100 S01E09.mp4"),
    ],
)
def test_show_folder_with_a_number(run, path, new, as_file):
    assert run("-T", [path], [path] if as_file else None) == {new: path}


# strange trees, always given to jrdf by their first folder
@pytest.mark.parametrize(
    "path, new",
    [
        (
            "Californication/Season 2/Californication.2x05.Vaginatown.HDTV.XviD-0TV.avi",
            "Californication/Season 02/Californication S02E05 Vaginatown.avi",
        ),
        (
            "The Office/Season 4/The Office [401] Fun Run.avi",
            "The Office/Season 04/The Office S04E01 Fun Run.avi",
        ),
        (
            "The Office/Season 6/The Office - S06xE01.avi",
            "The Office/Season 06/The Office S06E01.avi",
        ),
        (
            "The Big Bang Theory/S01/The.Big.Bang.Theory.S01E01.mkv",
            "The Big Bang Theory/Season 01/The Big Bang Theory S01E01.mkv",
        ),
        # the show is only in the folder
        (
            "Doctor Who/Season 06/E13 - The Wedding of River Song.mkv",
            "Doctor Who/Season 06/Doctor Who S06E13 The Wedding of River Song.mkv",
        ),
        (
            "Doctor Who (2005)/Saison 6/Doctor Who (2005) - S06E13 - The Wedding of River Song.mkv",
            "Doctor Who (2005)/Season 06/Doctor Who (2005) S06E13 The Wedding of River Song.mkv",
        ),
        # the title is a year too
        (
            "1923 (2022)/Season 1/1923.S01E01.mkv",
            "1923 (2022)/Season 01/1923 (2022) S01E01.mkv",
        ),
        (
            "Duckman/Duckman - 101 (01) - 20021107 - I, Duckman.avi",
            "Duckman/Season 01/Duckman S01E01 I, Duckman.avi",
        ),
        (
            "Futurama/Season 3 (mkv)/[™] Futurama - S03E22 - Le chef de fer à 30% ( 30 Percent Iron Chef ).mkv",
            "Futurama/Season 03/Futurama S03E22 Le chef de fer à 30%.mkv",
        ),
        # a release inside a season inside a show
        (
            "Scrubs/SEASON-06/Scrubs.S06E09.My.Perspective.DVDRip.XviD-WAT/scrubs.s06e09.dvdrip.xvid-wat.avi",
            "Scrubs/Season 06/Scrubs S06E09 My Perspective.avi",
        ),
        # packs
        (
            "Mad Men Season 1 Complete/Mad.Men.S01E01.avi",
            "Mad Men/Season 01/Mad Men S01E01.avi",
        ),
        (
            "Show.Name.S01.720p.HDTV.DD5.1.x264-Group/show.name.0106.720p-group.mkv",
            "Show Name/Season 01/Show Name S01E06.mkv",
        ),
        (
            "Coupling Season 1 - 4 Complete DVDRip/Coupling Season 4/Coupling - (4x03) - Bed Time.mkv",
            "Coupling/Season 04/Coupling S04E03 Bed Time.mkv",
        ),
    ],
)
def test_strange_show_tree(run, path, new):
    assert run("-T", [path]) == {new: path}


# without a season it's always the first one
@pytest.mark.parametrize(
    "name, episode",
    [
        ("[HorribleSubs] Ao Haru Ride - 06 [480p]", "Ao Haru Ride S01E06"),
        (
            "[NoobSubs] Sword Art Online II 06 (720p 8bit AAC)",
            "Sword Art Online II S01E06",
        ),
        ("[DeadFish] 01 - Tari Tari [BD][720p][AAC]", "Tari Tari S01E01"),
        ("Mob Psycho 100 - 09 [1080p]", "Mob Psycho 100 S01E09"),
        ("One.Piece.E576.VOSTFR.720p.HDTV.x264-MARINE-FORD", "One Piece S01E576"),
    ],
)
class TestAnime:
    def test_loose_file(self, run, name, episode):
        path = f"complete/{name}.mkv"
        assert run("-T", [path], [path]) == {
            f"complete/{episode_path(episode, '.mkv')}": path
        }

    def test_release_folder(self, run, name, episode):
        path = f"{name}/{name}.mkv"
        assert run("-T", [path]) == {episode_path(episode, ".mkv"): path}


@pytest.mark.parametrize(
    "path",
    [
        # no episode number: better to do nothing than to invent one
        "complete/Real.Time.With.Bill.Maher.2014.10.31.HDTV.XviD-AFG.avi",
        "complete/Battlestar.Galactica.S00.Pilot.FRENCH.DVDRip.XviD-NOTAG.avi",
        "My Name Is Earl/My.Name.Is.Earl.S01Extras.-.Bad.Karma.DVDRip.XviD.avi",
        "Futurama/Season 3/Futurama_-_S03_DVD_Bonus_-_Deleted_Scenes_Part_3.ogm",
        "Band of Brothers/Band_of_Brothers-x02-We_Stand_Alone_Together.mkv",
    ],
)
def test_no_episode_number(run, path):
    paths = [path] if path.startswith("complete/") else None
    assert run("-T", [path], paths) == same(path)


def test_many_shows_at_once(run):
    files = {
        f"{Path(n).stem}/{n}": episode_path(e, Path(n).suffix)
        for n, e in EPISODES.items()
    }
    assert run("-T", files.keys()) == {new: old for old, new in files.items()}


def test_psych_pack_with_subtitles(run):
    d = "Psych S02 Season 2 Complete English DVD"
    files = [
        f"{d}/Psych.S02E02.65.Million.Years.Off.avi",
        f"{d}/Psych.S02E03.Psy.Vs.Psy.avi",
        f"{d}/Psych.S02E03.Psy.Vs.Psy.Français.srt",
    ]
    new = list(run("-T", files).items())
    assert ("Psych/Season 02/Psych S02E02 65 Million Years Off.avi", files[0]) in new
    assert ("Psych/Season 02/Psych S02E03 Psy Vs Psy.avi", files[1]) in new
    assert ("Psych/Season 02/Psych S02E03 Psy Vs Psy.Français.srt", files[2]) in new


def test_subs_folder_for_each_episode(run):
    """Subs/<episode>/2_English.srt, as in the RARBG season packs."""
    d = "Wheels.S03.720p.HDTV.x264-IMMERSE"
    old = [f"Wheels.S03E0{i}.720p.HDTV.x264-IMMERSE" for i in (5, 6)]
    files = [f"{d}/{e}.mkv" for e in old] + [f"{d}/Subs/{e}/2_English.srt" for e in old]
    assert run("-T", files) == {
        "Wheels/Season 03/Wheels S03E05.mkv": files[0],
        "Wheels/Season 03/Wheels S03E06.mkv": files[1],
        "Wheels/Season 03/Wheels S03E05.eng.srt": files[2],
        "Wheels/Season 03/Wheels S03E06.eng.srt": files[3],
    }


def test_two_tracks_with_the_same_language(run):
    d = "Wheels.S03E05.720p.HDTV.x264-IMMERSE"
    files = [f"{d}/{d}.mkv", f"{d}/Subs/2_English.srt", f"{d}/Subs/3_English.srt"]
    result = run("-T", files)
    assert set(result.values()) == set(files)
    assert all(new.startswith("Wheels/Season 03/Wheels S03E05.") for new in result)


def test_track_of_another_episode(run):
    """The number in the name of a track counts, unless it's only an index."""
    d = "Wheels.S03E05.720p.HDTV.x264-IMMERSE"
    other = f"{d}/Subs/Wheels.S03E06.720p.HDTV.x264-IMMERSE.srt"
    assert run("-T", [f"{d}/{d}.mkv", other]) == {
        "Wheels/Season 03/Wheels S03E05.mkv": f"{d}/{d}.mkv",
        other: other,
    }


@pytest.mark.parametrize(
    "mode, release, new",
    [
        (
            "-T",
            "Wheels.S03E05.720p.HDTV.x264-IMMERSE",
            "Wheels/Season 03/Wheels S03E05",
        ),
        ("-M", "Kes.1969.1080p.BluRay.FLAC1.0.x264-DON", "Kes (1969)/Kes (1969)"),
    ],
)
def test_track_without_language(run, mode, release, new):
    files = [
        f"{release}/{release}.mkv",
        f"{release}/Subs/{release}.720p.srt",
        f"{release}/Subs/track.srt",
    ]
    assert run(mode, files) == {
        f"{new}.mkv": files[0],
        f"{new}.720p.srt": files[1],
        f"{new}.srt": files[2],
    }


def test_language_after_a_dash(run):
    d = "Freaks And Geeks/Season 1/Episode 4 - Kim Kelly Is My Friend"
    new = "Freaks And Geeks/Season 01/Freaks And Geeks S01E04 Kim Kelly Is My Friend"
    assert run("-T", [f"{d}.avi", f"{d}-eng.srt"]) == {
        f"{new}.avi": f"{d}.avi",
        f"{new}.eng.srt": f"{d}-eng.srt",
    }


def test_episode_forbidden_characters(run):
    name = "How to Make It in America - S02E06 - I'm Sorry, Who's Yosi?"
    (new,) = run("-T", [f"{name}/{name}.mkv"])
    assert not set('<>:"\\|?*') & set(new)


def test_theme_song_is_not_a_track(run):
    d = "Doctor Who/Season 06"
    files = same(
        f"{d}/Doctor Who S06E13.mkv",
        "Doctor Who/theme.mp3",
        "Doctor Who/theme-music/Season 01 OP.mp3",
        "Doctor Who/featurettes/Doctor Who S06E13 Making Of.mkv",
    )
    assert run("-T", files.keys()) == files
