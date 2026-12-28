"""Record an agent-reviewed release on a clean branch."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from addon import TOC_VERSION, git, snapshot
from version_plan import next_version, plan, publication_digest, release_tags, shipped_digest


CHANGELOG_TITLE = "# Release notes\n\n"


def release_changelog(data, version, notes):
    text = data.decode("utf-8-sig").replace("\r\n", "\n") if data is not None else CHANGELOG_TITLE
    if not text.startswith(CHANGELOG_TITLE):
        raise ValueError("Changelog must start with '# Release notes' and a blank line")
    heading = re.compile(r"(?ms)^##[ \t]+" + re.escape(version) + r"[ \t]*\n.*?(?=^##[ \t]|\Z)")
    sections = list(heading.finditer(text))
    if len(sections) > 1:
        raise ValueError("Changelog has duplicate sections for the selected version")
    entry = f"## {version}\n\n{notes}\n\n"
    if sections:
        section = sections[0]
        text = text[:section.start()] + entry + text[section.end():]
    else:
        text = CHANGELOG_TITLE + entry + text[len(CHANGELOG_TITLE):]
    return (text.rstrip("\n") + "\n").encode("utf-8")


def write_review(root, outputs):
    originals = {name: (root / name).read_bytes() if (root / name).exists() else None
                 for name in outputs}
    attempted = []
    try:
        for name, data in outputs.items():
            path = root / name
            attempted.append(name)
            path.write_bytes(data)
    except OSError:
        for name in reversed(attempted):
            path = root / name
            if originals[name] is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(originals[name])
        raise


def prepare(base_tag=None, bump=None, *, apply=False, notes_file=None, reason=None):
    if git("status", "--porcelain", "--untracked-files=normal").strip():
        raise ValueError("Commit or preserve working-tree changes before release preparation")
    head = snapshot()
    if head.version is None:
        raise ValueError("Commit the addon and its TOC before preparing a release")
    tags = release_tags()
    if base_tag is None:
        if tags or bump is not None:
            raise ValueError("Initial preparation requires an untagged addon and uses the committed TOC version")
        result = plan(None, head.version, {}, head.version_inputs())
        version, bump = head.version, "initial"
    else:
        if not tags or base_tag != tags[-1] or bump not in ("patch", "minor", "major"):
            raise ValueError("Use the latest release tag as --base and select a SemVer --bump")
        base = snapshot("refs/tags/" + base_tag)
        if base.version != base_tag[1:]:
            raise ValueError("Baseline tag and its TOC version disagree")
        git("merge-base", "--is-ancestor", base.commit, head.commit)
        result = plan(base.version, head.version, base.version_inputs(), head.version_inputs(), bump)
        version = next_version(base.version, bump)
        if result["decision"] not in ("addon-change", "publication-change"):
            return {**result, "written": False}
        if head.version not in (base.version, version):
            raise ValueError("The prepared version differs from the reviewed increment")
    if "v" + version in tags:
        raise ValueError("The target version is already tagged")
    if not apply:
        return {**result, "suggested_version": version, "written": False}

    branch = git("branch", "--show-current").decode().strip()
    if not branch or branch == "main":
        raise ValueError("Apply release preparation on a dedicated branch")
    if notes_file is None or not reason or not reason.strip():
        raise ValueError("--apply requires reviewed --notes-file and --reason")
    notes = notes_file.read_text(encoding="utf-8-sig").strip()
    if not notes or re.search(r"(?m)^#{1,2}\s", notes):
        raise ValueError("Provide nonempty notes without a document or version heading")
    root = Path(git("rev-parse", "--show-toplevel").decode().strip())
    toc = (root / head.toc).read_bytes()
    changelog = release_changelog(head.files.get("CHANGELOG.md"), version, notes)
    outputs = {"CHANGELOG.md": changelog}
    if head.version != version:
        outputs[head.toc] = TOC_VERSION.sub(lambda match: match[1] + version.encode(), toc)
    files = {**head.version_inputs(), "CHANGELOG.md": changelog}
    decision = {"base_tag": base_tag, "version": version, "bump": bump, "reason": reason.strip(),
                "content_sha256": shipped_digest(files), "publication_sha256": publication_digest(files)}
    outputs["release-plan.json"] = (json.dumps(decision, indent=2) + "\n").encode()
    write_review(root, outputs)
    return {**result, "suggested_version": version, "written": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    baseline = parser.add_mutually_exclusive_group(required=True)
    baseline.add_argument("--initial", action="store_true", help="Use the committed first TOC version")
    baseline.add_argument("--base", help="Latest release tag. Fetch all tags before preparing a release.")
    parser.add_argument("--bump", choices=("patch", "minor", "major"))
    parser.add_argument("--notes-file", type=Path)
    parser.add_argument("--reason")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    result = prepare(args.base, args.bump, apply=args.apply, notes_file=args.notes_file, reason=args.reason)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"STOPPED: {exc}")
