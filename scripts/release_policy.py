"""Verify the reviewed release decision against committed content and tags."""
import json
import subprocess
import sys

from addon import git, snapshot
from curseforge import release_notes
from version_plan import next_version, plan, publication_digest, release_tags, shipped_digest


def check_policy(head=None):
    if head is None:
        head = snapshot()
    tags = release_tags()
    if head.version is None:
        if tags:
            raise ValueError("Addon TOC is missing from a repository with release tags")
        return None

    decision = json.loads(head.decision or b"null")
    required = {"base_tag", "version", "bump", "reason", "content_sha256", "publication_sha256"}
    if (not isinstance(decision, dict) or not required <= decision.keys()
            or decision.keys() - required - {"version_only_approval"}):
        raise ValueError("Commit a reviewed release-plan.json before validating an addon version")
    if decision["version"] != head.version:
        raise ValueError("Release decision and committed TOC version differ")
    if not isinstance(decision["reason"], str) or not decision["reason"].strip():
        raise ValueError("Record the reason for the reviewed version")

    current_tag = "v" + head.version
    previous = [tag for tag in tags if tag != current_tag]
    base_tag = decision["base_tag"]
    bump = decision["bump"]
    files = head.version_inputs()
    if not previous:
        if base_tag is not None or bump != "initial" or "version_only_approval" in decision:
            raise ValueError("The first release requires a null base_tag and the initial decision")
    else:
        if base_tag != previous[-1] or bump not in ("patch", "minor", "major"):
            raise ValueError("Use the latest previous release tag and a SemVer increment")
        base = snapshot("refs/tags/" + base_tag)
        if base.version != base_tag[1:]:
            raise ValueError("Baseline tag and its TOC version disagree")
        git("merge-base", "--is-ancestor", base.commit, head.commit)
        expected = next_version(base.version, bump)
        if head.version != expected:
            raise ValueError(f"The reviewed SemVer increment requires {expected}")
        changes = plan(base.version, head.version, base.version_inputs(), files, bump)
        if "version_only_approval" in decision:
            approval = decision["version_only_approval"]
            if (not isinstance(approval, str) or not approval.strip() or bump != "patch"
                    or changes["content_changes"]):
                raise ValueError("Version-only approval requires an owner request, a patch and unchanged installed content")
        elif changes["decision"] not in ("addon-change", "publication-change"):
            raise ValueError("A version bump requires addon or publication changes")

    if current_tag in tags:
        tagged = snapshot("refs/tags/" + current_tag)
        git("merge-base", "--is-ancestor", tagged.commit, head.commit)
        if tagged.version != head.version or tagged.version_inputs() != files:
            raise ValueError("Addon or publication changed after tagging; prepare a new version")

    if decision["content_sha256"] != shipped_digest(files):
        raise ValueError("Installed content differs from the reviewed decision")
    if decision["publication_sha256"] != publication_digest(files):
        raise ValueError("Packaging or publication differs from the reviewed decision")
    release_notes(head.files.get("CHANGELOG.md", b"").decode("utf-8-sig"), current_tag, base_tag)
    return decision


if __name__ == "__main__":
    try:
        decision = check_policy()
        print(json.dumps(decision, indent=2) if decision else "Infrastructure validation: no release decision required")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"STOPPED: {exc}")
