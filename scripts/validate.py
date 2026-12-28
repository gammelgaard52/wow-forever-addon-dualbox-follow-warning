"""Validate a committed addon and build a reproducible installation ZIP."""
import argparse
import io
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from addon import git, snapshot


def archive_name(addon):
    return f"{addon.name}-{addon.version}.zip"


def archive_bytes(addon):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(addon.package_files().items()):
            entry = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o644 << 16
            archive.writestr(entry, data)
    return buffer.getvalue()


def check_lua(addon):
    sources = {path: data for path, data in addon.package_files().items()
               if path.lower().endswith(".lua")}
    if not sources:
        return
    compiler = shutil.which("luac5.1") or shutil.which("luac")
    if compiler is None:
        # Optional local runner for Windows. Actions uses the native compiler.
        try:
            from lupa.lua51 import LuaRuntime, LuaSyntaxError
        except ImportError as exc:
            raise ValueError("Install the Lua 5.1 compiler (luac5.1 or luac)") from exc
        runtime = LuaRuntime(encoding=None)
        for name, data in sources.items():
            try:
                runtime.compile(data.removeprefix(b"\xef\xbb\xbf"), name=name.encode())
            except LuaSyntaxError as exc:
                raise ValueError(f"{name}: {exc}") from exc
        return
    version = subprocess.run([compiler, "-v"], capture_output=True, check=True)
    if not (version.stdout + version.stderr).startswith(b"Lua 5.1"):
        raise ValueError("Lua syntax checks require a Lua 5.1 compiler")
    for name, data in sources.items():
        # The client accepts UTF-8 BOMs. Compile everything else as committed.
        result = subprocess.run([compiler, "-p", "-"], input=data.removeprefix(b"\xef\xbb\xbf"),
                                capture_output=True)
        if result.returncode:
            raise ValueError(f"{name}: {result.stderr.decode(errors='replace').strip()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tag", help="Require a complete addon at the given vX.Y.Z tag version")
    mode.add_argument("--present", action="store_true", help="Print true or false without building")
    args = parser.parse_args()
    addon = snapshot()
    if args.present:
        print("true" if addon.toc else "false")
        return
    if args.tag and (not addon.version or args.tag != f"v{addon.version}"):
        raise ValueError("A committed addon with a TOC version matching the requested tag is required")
    if addon.toc is None:
        print("Infrastructure validation: no addon to package")
        return
    check_lua(addon)
    root = Path(git("rev-parse", "--show-toplevel").decode().strip())
    output = root / "dist" / archive_name(addon)
    output.parent.mkdir(exist_ok=True)
    output.write_bytes(archive_bytes(addon))
    print(f"PASS: TOC, Lua 5.1 syntax and package {output.name}")
    print("NOT VERIFIED: compatibility in the live Forever client")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"STOPPED: {exc}")
