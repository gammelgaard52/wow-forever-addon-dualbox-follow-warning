"""Read package inputs from a Git commit, independent of checkout line endings."""
from dataclasses import dataclass
from pathlib import PurePosixPath
import re
import subprocess


VERSION_RE = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
TOC_VERSION = re.compile(rb"(?im)^((?:\xef\xbb\xbf)?[ \t]*##[ \t]*Version[ \t]*:[ \t]*)(" +
                         VERSION_RE.encode() + rb")(?=[ \t]*\r?$)")
PACKAGING = ("scripts/addon.py", "scripts/validate.py")
PUBLICATION = ("scripts/curseforge.py", "scripts/publish_release.py", "CHANGELOG.md")
DISTRIBUTION = PACKAGING + PUBLICATION


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


@dataclass(frozen=True)
class Snapshot:
    commit: str
    toc: str | None
    version: str | None
    files: dict[str, bytes]
    decision: bytes | None

    @property
    def name(self):
        return self.toc.split("/", 1)[0] if self.toc else None

    def package_files(self):
        if self.toc is None:
            raise ValueError("No addon TOC is present")
        return {name if name != "LICENSE" else f"{self.name}/LICENSE": data
                for name, data in self.files.items() if name not in DISTRIBUTION}

    def version_inputs(self):
        if self.toc is None:
            return {}
        return {**self.files, self.toc: TOC_VERSION.sub(rb"\g<1><version>", self.files[self.toc])}


def snapshot(ref="HEAD"):
    commit = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    entries = {}
    for row in git("ls-tree", "-r", "-z", "--full-tree", commit).decode("utf-8").split("\0"):
        if row:
            entry, path = row.split("\t", 1)
            entries[path] = entry.split()

    candidates = [path for path in entries if path.count("/") <= 1 and path.lower().endswith(".toc")]
    if not candidates:
        if "release-plan.json" in entries or "CHANGELOG.md" in entries:
            raise ValueError("Addon TOC is missing but release metadata exists")
        return Snapshot(commit, None, None, {}, None)
    if len(candidates) != 1:
        raise ValueError("Expected exactly one top-level addon TOC")
    toc = candidates[0]
    name = toc.split("/", 1)[0]
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*", name) or toc != f"{name}/{name}.toc":
        raise ValueError("Use the addon layout <name>/<name>.toc")
    if "LICENSE" not in entries:
        raise ValueError("The package requires the repository LICENSE")

    def read(path):
        mode, _, object_id = entries[path]
        if mode not in ("100644", "100755"):
            raise ValueError(f"Expected a regular tracked file: {path}")
        return git("cat-file", "blob", object_id)

    payload = sorted(path for path in entries if path.startswith(name + "/"))
    folded = {f"{name}/LICENSE".casefold()}
    for path in payload:
        if (path.casefold() in folded or re.search(r'[<>:"\\|?*\x00-\x1f]', path)
                or any(part.startswith(".") or part.endswith((".", " "))
                       for part in path.split("/"))):
            raise ValueError(f"Unsafe or conflicting package path: {path}")
        folded.add(path.casefold())
    paths = payload + ["LICENSE"] + [path for path in DISTRIBUTION if path in entries]
    files = {path: read(path) for path in paths}
    decision = read("release-plan.json") if "release-plan.json" in entries else None
    version = check_toc(name, files[toc], files)
    return Snapshot(commit, toc, version, files, decision)


def check_toc(name, data, files):
    fields = {}
    for line in data.decode("utf-8-sig").splitlines():
        line = line.strip()
        if line.startswith("##"):
            key, _, value = line[2:].partition(":")
            key = key.strip().lower()
            if key in ("interface", "version"):
                if key in fields:
                    raise ValueError(f"Duplicate TOC field: {key}")
                fields[key] = value.strip()
        elif line and not line.startswith("#"):
            path = line.replace("\\", "/")
            if (PurePosixPath(path).is_absolute() or ".." in path.split("/")
                    or not files.get(f"{name}/{path}")):
                raise ValueError(f"TOC references a missing or invalid file: {line}")
    if not re.fullmatch(r"[1-9][0-9]*(?:\s*,\s*[1-9][0-9]*)*", fields.get("interface", "")):
        raise ValueError("TOC needs a numeric Interface value")
    versions = TOC_VERSION.findall(data)
    version = fields.get("version")
    if not version or len(versions) != 1 or versions[0][1].decode() != version:
        raise ValueError("TOC needs exactly one numeric X.Y.Z Version")
    return version
