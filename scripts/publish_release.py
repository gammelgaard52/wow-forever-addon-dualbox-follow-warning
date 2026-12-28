"""Explicit Actions release: validate first, tag once, publish and submit to CurseForge."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

import curseforge as cf
import validate
from addon import snapshot
from release_policy import check_policy
from version_plan import release_tags

ROOT = Path(__file__).resolve().parents[1]


def release_plan(addon, release_type, version=None):
    if release_type not in cf.RELEASE_TYPES:
        raise ValueError("Choose alpha, beta or release")
    if addon.version is None:
        raise ValueError("Commit an addon and a reviewed first release before dispatching publication")
    if version is not None and addon.version != version:
        raise ValueError("Requested version must match the prepared TOC; this workflow never bumps it")
    decision = check_policy(addon)
    tag = "v" + addon.version
    if tag in release_tags():
        raise ValueError("Version already tagged. Inspect the existing release/upload; do not re-submit")
    changelog = addon.files["CHANGELOG.md"].decode("utf-8-sig")
    notes = cf.release_notes(changelog, tag, decision["base_tag"])
    return {"version": addon.version, "tag": tag, "sha": addon.commit, "release_type": release_type,
            "archive": validate.archive_name(addon), "prerelease": release_type != "release", "notes": notes}


def github(path, payload=None, missing_ok=False):
    token = os.environ.get("GH_TOKEN")
    if not token:
        raise ValueError("GitHub Actions token is missing")
    request = urllib.request.Request(
        "https://api.github.com/repos/" + cf.REPOSITORY + path,
        data=None if payload is None else json.dumps(payload).encode(),
        headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json"},
    )
    try:
        with urllib.request.build_opener(cf.NoRedirect()).open(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 404 and missing_ok:
            return None
        raise ValueError(f"GitHub API HTTP {exc.code}; no automatic retry") from None


def gh(*args):
    result = subprocess.run(["gh", *args, "--repo", cf.REPOSITORY], cwd=ROOT,
                            capture_output=True, text=True, timeout=300)
    if result.returncode:
        raise ValueError("GitHub release command failed; inspect tag/release state before recovery")
    return result.stdout


def publish(version, release_type, approved=False):
    if not approved:
        raise ValueError("Publication requires explicit --approve-release")
    if (os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or os.environ.get("GITHUB_REF") != "refs/heads/main"
            or os.environ.get("GITHUB_REPOSITORY") != cf.REPOSITORY):
        raise ValueError("Publication must be manually started on this repository's main branch")
    addon = snapshot()
    proposal = release_plan(addon, release_type, version)
    if proposal["sha"] != os.environ.get("GITHUB_SHA"):
        raise ValueError("Checkout differs from the approved workflow commit")
    project_setting = "CURSEFORGE_PROJECT_ID"
    cf.require_settings(os.environ, (*cf.CATALOG_SETTINGS, project_setting, "GH_TOKEN"))
    token = os.environ["CURSEFORGE_API_TOKEN"]
    project = cf.positive_id(os.environ[project_setting])
    game_id = cf.positive_id(os.environ["CURSEFORGE_GAME_VERSION_ID"])
    type_id = cf.positive_id(os.environ["CURSEFORGE_GAME_VERSION_TYPE_ID"])
    archive = ROOT / "dist" / proposal["archive"]
    validated_bytes = archive.read_bytes()
    # Compare against a rebuild without overwriting the validated artifact.
    if validate.archive_bytes(addon) != validated_bytes:
        raise ValueError("Validated artifact differs from the approved source")
    tag = proposal["tag"]
    if (github("/git/ref/tags/" + tag, missing_ok=True) is not None
            or github("/releases/tags/" + tag, missing_ok=True) is not None):
        raise ValueError("Tag/release already exists; refusing replacement or duplicate upload")
    # Check credentials/catalog identity before making any GitHub release changes.
    metadata = cf.upload_metadata(
        cf.api("/game/versions", token),
        game_id, os.environ["CURSEFORGE_GAME_VERSION_NAME"], type_id,
        addon.name, tag, release_type, proposal["notes"],
    )
    body, content_type = cf.multipart(metadata, archive.name, validated_bytes)
    flags = ["--prerelease", "--latest=false"] if proposal["prerelease"] else ["--latest"]
    with tempfile.TemporaryDirectory(prefix="addon-published-") as directory:
        notes = Path(directory) / "approved-release-notes.md"
        notes.write_text(proposal["notes"], encoding="utf-8")
        github("/git/refs", {"ref": "refs/tags/" + tag, "sha": proposal["sha"]})
        gh("release", "create", tag, str(archive), "--verify-tag", "--title",
           f"{addon.name}-{tag} ({release_type.title()})", "--notes-file", str(notes), *flags)
        gh("release", "download", tag, "--pattern", archive.name, "--dir", directory)
        if (Path(directory) / archive.name).read_bytes() != validated_bytes:
            raise ValueError("Published GitHub ZIP differs from validated ZIP; CurseForge upload stopped")
    # No retry: a timeout may mean the server accepted the file. The tag guards reruns.
    result = cf.api(f"/projects/{project}/upload-file", token, body, content_type)
    if not isinstance(result, dict) or type(result.get("id")) is not int or result["id"] <= 0:
        raise ValueError("Upload result uncertain; inspect CurseForge files before any recovery")
    message = (f"Released {tag} as {release_type} from {proposal['sha']}.\n"
               f"ZIP SHA-256: {hashlib.sha256(validated_bytes).hexdigest()}\n"
               f"CurseForge file: {result['id']}; automatic publication after moderation.\n")
    print(message)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as stream:
            stream.write(message)
    return result["id"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="Optional check against the prepared TOC version")
    parser.add_argument("--release-type", required=True, choices=cf.RELEASE_TYPES)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Local validation only; no API calls")
    mode.add_argument("--approve-release", action="store_true")
    args = parser.parse_args()
    os.chdir(ROOT)
    if args.check:
        proposal = release_plan(snapshot(), args.release_type, args.version)
        print(json.dumps(proposal, indent=2))
        if os.environ.get("GITHUB_OUTPUT"):
            with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as stream:
                stream.write(f"version={proposal['version']}\narchive={proposal['archive']}\n")
    else:
        publish(args.version, args.release_type, args.approve_release)


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as exc:
        sys.exit(f"HTTP {exc.code}; inspect release/upload state before recovery. Response body omitted.")
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"STOPPED: {exc}")
