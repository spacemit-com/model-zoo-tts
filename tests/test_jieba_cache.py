# SPDX-License-Identifier: Apache-2.0
"""Exercise the real dictionary downloader and CMake in a file-only Git environment."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def verify(home):
    cache = home / ".cache/thirdparty/cppjieba"
    mirror = home / "mirror"
    mirror.mkdir()
    env = dict(os.environ, HOME=str(home), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(home / ".gitconfig"),
               GIT_ALLOW_PROTOCOL="file", SROBOTIS_THIRDPARTY_CACHE=str(cache.parent))

    def run(*args, cwd=home, **kwargs):
        subprocess.run(args, cwd=cwd, env=env, check=True, **kwargs)

    run("git", "config", "--global", "user.name", "Test")
    run("git", "config", "--global", "user.email", "test@example.invalid")
    run("git", "config", "--global", f"url.{mirror.as_uri()}/.insteadOf", "https://gitee.com/spacemit-robotics/")
    repo, lib = mirror / "cppjieba.git", mirror / "limonp.git"
    for path in (lib, repo):
        run("git", "init", "-q", path)
    header = Path("include/limonp/Logging.hpp")
    (lib / header).parent.mkdir(parents=True)
    (lib / header).write_text("pinned")
    run("git", "add", ".", cwd=lib)
    run("git", "commit", "-qm", "pin", cwd=lib)
    run("git", "submodule", "add", "-q", lib.as_uri(), "deps/limonp", cwd=repo)
    run("git", "config", "-f", ".gitmodules", "submodule.deps/limonp.url",
        "https://example.invalid/unreachable.git", cwd=repo)
    (lib / header).write_text("newer")
    run("git", "commit", "-qam", "move tip", cwd=lib)
    (repo / "dict").mkdir()
    for name in ("jieba.dict", "hmm_model", "user.dict", "idf", "stop_words"):
        (repo / "dict" / (name + ".utf8")).write_text("dictionary")
    run("git", "add", ".", cwd=repo)
    run("git", "commit", "-qm", "dictionaries", cwd=repo)

    binary = home / "download"
    run("c++", "-std=c++17", "-I", ROOT / "src", ROOT / "src/backends/matcha/tts_model_downloader.cpp",
        "-x", "c++", "-", "-lcurl", "-o", binary, text=True,
        input='#include "backends/matcha/tts_model_downloader.hpp"\n'
              'int main() { return tts::TTSModelDownloader().ensureCppJieba() ? 0 : 1; }\n')
    run(binary)
    installed = cache / "deps/limonp" / header
    assert not installed.exists()
    cmake = ["cmake", "-P", ROOT / "cmake/cppjieba.cmake"]
    offline = ["cmake", "-DSROBOTIS_THIRDPARTY_FETCH_OFF=ON", *cmake[1:]]
    assert subprocess.run(offline, env=env, cwd=home, capture_output=True).returncode != 0
    assert not installed.exists()
    run(*cmake)
    assert installed.read_text() == "pinned"
    run(*offline)
    # A cached checkout may have the expected header but point at the mirror tip.
    run("git", "checkout", "--detach", "origin/HEAD", cwd=cache / "deps/limonp")
    assert installed.read_text() == "newer"
    mismatch = subprocess.run(offline, env=env, cwd=home, capture_output=True, text=True)
    assert mismatch.returncode != 0 and "limonp" in mismatch.stderr
    assert installed.read_text() == "newer"
    run(*cmake)
    assert installed.read_text() == "pinned"
    run(*offline)
    # A new gitlink may need a commit absent from a live or deinitialized checkout.
    run("git", "remote", "set-url", "origin", "https://example.invalid/old.git", cwd=cache / "deps/limonp")
    for revision in ("updated", "restored"):
        if revision == "restored":
            run("git", "submodule", "deinit", "--", "deps/limonp", cwd=cache)
            assert not installed.exists()
        (lib / header).write_text(revision)
        run("git", "commit", "-qam", "new pin", cwd=lib)
        pin = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=lib, env=env, text=True).strip()
        run("git", "update-index", "--cacheinfo", "160000", pin, "deps/limonp", cwd=cache)
        run("git", "commit", "-qm", "update pin", cwd=cache)
        assert subprocess.run(offline, env=env, cwd=home, capture_output=True).returncode != 0
        run(*cmake)
        assert installed.read_text() == revision
        run(*offline)
    # Source archives lack Git metadata. They still need a complete offline header tree.
    shutil.rmtree(cache / ".git")
    (cache / "deps/limonp/.git").unlink()
    run(*offline)
    run(binary)
    (cache / "dict/idf.utf8").write_text("")
    assert subprocess.run([binary], env=env, cwd=home, capture_output=True).returncode == 1
    assert installed.read_text() == "restored"


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        # The downloader must pass the absolute cache path to Git literally.
        home = Path(directory) / "tts cache $HOME"
        home.mkdir()
        verify(home)
