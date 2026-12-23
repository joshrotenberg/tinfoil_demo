"""Verify the standalone demo archives that the release rehearsal produced."""

import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import zipfile

VERSION = "0.11.0"
PLATFORMS = {
    "darwin_arm64": "aarch64-apple-darwin.tar.gz",
    "darwin_x86_64": "x86_64-apple-darwin.tar.gz",
    "linux_arm64": "aarch64-unknown-linux-musl.tar.gz",
    "linux_x86_64": "x86_64-unknown-linux-musl.tar.gz",
    "windows_x86_64": "x86_64-pc-windows-msvc.zip",
}


def archive_name(platform):
    return f"tinfoil_demo-{VERSION}-{PLATFORMS[platform]}"


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def checksum(archive):
    return f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n"


def verify_manifest(assets):
    names = {archive_name(platform) for platform in PLATFORMS}
    archives = set(assets.glob("*.tar.gz")) | set(assets.glob("*.zip"))
    check({archive.name for archive in archives} == names, "Unexpected release filenames")
    expected = sorted(checksum(archive) for archive in archives)
    manifest = (assets / "checksums-sha256.txt").read_bytes().decode("ascii")
    check(sorted(manifest.splitlines(keepends=True)) == expected, "Combined checksums differ")
    print(f"Verified {len(archives)} archives and the combined checksum manifest")


def verify_bundle(assets, platform):
    archive = assets / archive_name(platform)
    sidecar = archive.with_name(archive.name + ".sha256")
    check(sidecar.read_bytes() == checksum(archive).encode("ascii"), f"Bad checksum for {archive}")

    windows = platform == "windows_x86_64"
    binary = "tinfoil_demo.exe" if windows else "tinfoil_demo"
    with tempfile.TemporaryDirectory(prefix="demo release ") as temp:
        root = Path(temp).resolve()
        executable = root / binary
        if windows:
            with zipfile.ZipFile(archive) as payload:
                executable.write_bytes(payload.read(binary))
                check(payload.read("LICENSE"), "Missing license")
                check(payload.read("share/doc/tinfoil_demo/README.md"), "Missing README")
        else:
            with tarfile.open(archive, "r:gz") as payload:
                member = payload.getmember(binary)
                check(member.isfile() and member.mode & 0o111, "Binary lost its executable mode")
                executable.write_bytes(payload.extractfile(member).read())
                executable.chmod(member.mode & 0o777)
                check(payload.getmember("LICENSE").size > 0, "Missing license")
                check(payload.getmember("share/doc/tinfoil_demo/README.md").size > 0, "Missing README")

        env = dict(
            HOME=str(root), PATH="/usr/bin:/bin:/usr/sbin:/sbin", TMPDIR=str(root),
            TINFOIL_CACHE_DIR=str(root / "cache"),
        )
        if windows:
            system = Path(os.environ["SystemRoot"])
            env.update(
                SystemRoot=str(system), PATH=str(system / "System32"), USERPROFILE=str(root),
                LOCALAPPDATA=str(root), TEMP=str(root), TMP=str(root),
            )

        def run(*args):
            result = subprocess.run(
                [str(executable), *args], env=env, cwd=root,
                capture_output=True, text=True, timeout=25,
            )
            check(result.returncode == 0, f"{args} failed: {result.stdout} {result.stderr}")
            return result.stdout.strip()

        check(run("--version") == f"tinfoil_demo {VERSION}", "Wrong CLI version")
        check(run("hello", "release check", "--loud") == "HELLO, RELEASE CHECK!", "Wrong greeting")
        info = run("info")
        architecture = "aarch64" if platform.endswith("arm64") else "x86_64"
        check(
            any(line.startswith(f"arch:     {architecture}") for line in info.splitlines()),
            f"Runtime architecture differs: {info}",
        )
        check("github.com/joshrotenberg/tinfoil" in run("link"), "Missing project link")
        print(info)
        print(f"Verified {archive.name} ({archive.stat().st_size:,} bytes)")


if __name__ == "__main__":
    assets = Path(sys.argv[1])
    if len(sys.argv) == 2:
        verify_manifest(assets)
    else:
        verify_bundle(assets, sys.argv[2])
