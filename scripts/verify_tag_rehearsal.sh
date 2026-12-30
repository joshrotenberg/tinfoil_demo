#!/usr/bin/env bash
set -euo pipefail

if [[ "$RUNNER_OS" == Windows ]]; then
  python=python
else
  python=python3
fi

"$python" - "$1" <<'PY'
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import zipfile

assets = Path(sys.argv[1])
archives = [*assets.glob("*.tar.gz"), *assets.glob("*.zip")]
assert len(archives) == 1, archives
archive = archives[0]
name = "tinfoil_demo.exe" if archive.suffix == ".zip" else "tinfoil_demo"
version = os.environ["GITHUB_REF_NAME"].removeprefix("v")

with tempfile.TemporaryDirectory() as work:
    binary = Path(work) / name
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as contents:
            binary.write_bytes(contents.read(name))
    else:
        with tarfile.open(archive) as contents:
            assert contents.getmember(name).mode & 0o111
            with contents.extractfile(name) as executable:
                binary.write_bytes(executable.read())
        binary.chmod(0o755)

    def run(*args):
        return subprocess.check_output([binary, *args], text=True, timeout=60).strip()

    assert run("--version") == f"tinfoil_demo {version}"
    assert run("hello", "release rehearsal") == "Hello, release rehearsal!"
    print(f"Passed version and CLI smoke checks for {archive.name}")
PY
