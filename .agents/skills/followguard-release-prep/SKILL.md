---
name: followguard-release-prep
description: Prepare FollowGuard locally for release. Review changes, choose the version, write release notes, run tests, and build a validated ZIP.
---

# Local FollowGuard release preparation

1. Work on a dedicated branch with the relevant release tags available. Read the [repository instructions](../../../AGENTS.md) and [local preparation guide](../../../docs/CURSEFORGE.md#prepare-a-release).
2. Review addon, ZIP, and public distribution changes since the latest release. Compare ZIP bytes for packaging changes and include relevant CurseForge project-page changes supplied by the owner. Use patch for compatible fixes, minor for compatible features, and major for breaking changes, including before 1.0.
3. Use the committed TOC version for the first release. Keep an already prepared version if it still covers the changes. Use `scripts/prepare_release.py` to record the version, rationale, release notes, and reviewed inputs.
4. Run the release policy, package validation, and offline tests against the prepared commit. Report the version, validated ZIP, and test results. The owner chooses the release channel and [dispatches publication on `main`](../../../docs/CURSEFORGE.md#publish-and-recover).
