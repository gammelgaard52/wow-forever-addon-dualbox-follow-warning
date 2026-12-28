# CurseForge and release setup

The GitHub Actions workflows support infrastructure-only commits. CI runs offline automation tests immediately. Once the addon exists, CI checks its TOC, compiles its Lua files with the Lua 5.1 compiler and builds a ZIP under `dist/`. Local validation also supports Lupa's Lua 5.1 runtime if the native compiler is unavailable. The ZIP contains the addon directory and the repository license. Put every runtime file the addon needs in its tracked directory and keep test fixtures and tooling outside it. The top-level directory and TOC must use the same name.

## GitHub Actions configuration

Set these when the project's CurseForge access and Forever client compatibility are known.

| Kind | Setting | Purpose |
| --- | --- | --- |
| Secret | `CURSEFORGE_API_TOKEN` | CurseForge author token with access to this project |
| Variable | `CURSEFORGE_PROJECT_ID` | Numeric CurseForge project ID for this addon |
| Variable | `CURSEFORGE_GAME_VERSION_ID` | Verified Forever game-version ID |
| Variable | `CURSEFORGE_GAME_VERSION_NAME` | Exact verified name of that catalog entry |
| Variable | `CURSEFORGE_GAME_VERSION_TYPE_ID` | Game-version type ID for that entry |
| Variable | `FOREVER_MONITOR_ENABLED` | Set to `true` when ready to start monitoring |

Use the repository's **Settings → Secrets and variables → Actions**. The configured game-version ID, name and type must identify the same catalog entry. Give the author token access to the intended CurseForge project before the first release. A successful catalog read verifies the game-version entry and the token's ability to read the catalog. Project upload permission is exercised by the approved release.

## Prepare a release

Work on a dedicated branch with a clean tree and all release tags available. For the first release, commit the addon with its chosen numeric TOC version, then run the first command below. For later releases, use the second command with the latest release tag and the reviewed increment. Store the notes outside the worktree until preparation is complete.

```text
python scripts/prepare_release.py --initial --apply --notes-file <path> --reason "<review>"
python scripts/prepare_release.py --base <latest-tag> --bump <patch|minor|major> --apply --notes-file <path> --reason "<review>"
```

Omit `--apply` for a preview. The notes file contains the selected version's notes without a document or version heading. The script writes the changelog and reviewed release decision, and updates the TOC if the increment requires it. Commit the reviewed result before running the checks. If the owner explicitly approves a version-only patch, record that request in `release-plan.json` as `version_only_approval`, with the exact base and proposed version and the same installed content.

```text
python -m unittest discover -s tests -p "test_*.py"
python scripts/release_policy.py
python scripts/validate.py
python scripts/publish_release.py --release-type alpha --check
```

The last command checks a prepared release locally. Review packaging changes by comparing the ZIPs. Record live Forever test results separately from CI. Validate the applicable client build and Interface value before claiming compatibility.

## Publish and recover

Once the reviewed preparation is on `main`, the owner opens **Actions → Release addon (Alpha, Beta or Release) → Run workflow**, selects `main` and the distribution channel, and dispatches it. Alpha and Beta appear as GitHub prereleases. CurseForge processes the submission for automatic publication after moderation.

The workflow builds the ZIP from the dispatched commit and checks the reviewed version, catalog entry and existing tag and release state. It creates the tag and GitHub release, compares the downloaded GitHub asset with the validated ZIP, and submits the same bytes and filename to CurseForge.

For a partial failure, inspect the run and its commit, the GitHub tag and release asset, and the CurseForge project's file list. Compare the published asset with a ZIP rebuilt from the approved commit and record which steps completed. Obtain owner approval for the specific recovery before making any changes. Preserve existing published bytes. An uncertain upload response can already represent a submitted file.

## Forever catalog monitoring

The monitor runs every six hours after activation and is also available for manual dispatch on `main`. It waits for the addon and catalog settings. For a newer Forever version of the configured type, it rebuilds the existing addon and retains the ZIP as a workflow artifact if the rebuild succeeds. Scheduled runs can open one compatibility issue per observed version. Manual runs require `notify` for issue creation. Open and closed issues both count for deduplication.

A catalog observation starts a compatibility review. Check the actual client build, Interface and addon behavior before updating the catalog baseline. The monitor uses the existing addon version and performs only builds and compatibility reporting.
