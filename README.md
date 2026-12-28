# FollowGuard

**A distance warning for your party partner in World of Warcraft: Forever.**

![FollowGuard artwork showing an orc following a human](assets/logo-v2.png)

FollowGuard shows your partner's full name and distance on your main character's
screen. Enable it on character 1 and control both characters as usual. FollowGuard
reads the party distance about every 100 ms while you are outdoors.

**Version 0.1.0**, targeting WoW Forever 1.60.1, interface **16001**.
See [validation and limitations](docs/VALIDATION.md) for the recorded client
evidence, automated checks, and in-game test procedure.

## Installation and use

Download the **followguard-test-package** artifact from a successful
[GitHub Actions run](https://github.com/gammelgaard52/wow-forever-addon-dualbox-follow-warning/actions)
and open it to find `FollowGuard-0.1.0.zip`, or build that ZIP locally in
`dist/`. For a published version, use
[GitHub Releases](https://github.com/gammelgaard52/wow-forever-addon-dualbox-follow-warning/releases).
Extract the `FollowGuard` folder from the addon ZIP into the Forever client's
`Interface/AddOns/`. It should contain `FollowGuard.toc`, `FollowGuard.lua`,
and `LICENSE`.

1. Enable FollowGuard for character 1 only.
2. Join an outdoor party. In a party of two, FollowGuard selects the other member
   automatically.
3. In a party of three to five, select your partner as your target and type
   **`/followguard watch`** exactly as shown. FollowGuard reads your current
   target, and you can switch targets after registering your partner.

| Distance | Warning |
|---|---|
| Below 22.0 yd | Hidden |
| 22.0 yd to below 30.0 yd | Golden yellow |
| 30.0 yd or more | Red |

The same cutoffs apply as distance increases and decreases. The displayed distance
rounds down to one decimal place, so a reading just below 30.0 yd shows 29.9 yd in
yellow.

## Commands

| Command | Effect |
|---|---|
| `/followguard` | Toggle the movable warning preview |
| `/followguard watch` | Save the currently selected party member for larger parties |
| `/followguard clear` | Forget the saved party member |
| `/followguard reset` | Move the warning back above the center of the screen |
| `/followguard help` | Show the command list |

Drag the preview with the left mouse button and type `/followguard` again to
resume the live display. The selected party member and warning position are saved
per character.

## Limitations and upgrades

Monitoring pauses during solo play, in raids, and in instances. In larger parties,
the warning waits for the saved member to be present. A disconnect or unavailable
reading clears the warning until usable distance data returns.

The 30.0 yd cutoff reflects a reported in-game test in which Follow could start
at 29.9 yd and failed at 30.0 yd. Follow, movement, targeting, and gameplay inputs
stay under manual control. The warning preview uses its own frame because
Forever's public Edit Mode API exposes layout operations only. See the [API and policy notes](docs/VALIDATION.md#blizzard-apis-and-policy).

When updating an existing installation, replace the files in the same
`FollowGuard` addon folder and reload the UI. The selected member and window
position live in the character's SavedVariables under `WTF`.

## Development

Run `python scripts/validate.py` and
`python -m unittest discover -s tests -p "test_*.py"`.
See [release notes](CHANGELOG.md), [validation](docs/VALIDATION.md) and
[repository instructions](AGENTS.md). CI tests the Lua logic and installation ZIP.
Use the [in-game acceptance steps](docs/VALIDATION.md#in-game-acceptance) to
verify live distance readings and the warning display.

To release a prepared version, run **Release addon (Alpha, Beta or Release)**
manually on `main`, select the type and click **Run workflow** to approve publication. The workflow
uses the version prepared by the agent, validates, creates the tag and GitHub
release, and uploads to CurseForge for automatic publication after moderation.
Alpha and Beta are GitHub prereleases. Release is the stable channel. See
[publishing setup and recovery](docs/CURSEFORGE.md#publish-and-recover).
**Validate addon** runs automatically on PRs and main, and
**Monitor Forever versions** performs compatibility checks.
Changes visible outside GitHub count toward the addon version and release notes,
including the installation package and CurseForge display names, notes, links and
metadata in administration or on the public project page. The
[repository instructions](AGENTS.md) define the version policy.

PR checks include a blocking **release-policy** check against the agent's
`release-plan.json` decision, plus an advisory **Addon version assessment** in the Actions
job summary. Addon and publication changes get a proposal, and packaging changes
also require ZIP review. To run the assessment locally, use
`python scripts/version_plan.py --base origin/main`.
Use `--bump minor` or `--bump major` when reviewing features or breaking changes.

For reviewed release preparation, `scripts/prepare_release.py` can update the TOC,
prepend supplied release notes and record the semantic decision on a clean
branch. It supports initial releases and compares against the latest release
tag for later versions. The script previews changes by default. See the
[preparation commands](docs/CURSEFORGE.md#prepare-a-release).

## Forever version monitoring

Once enabled, **Monitor Forever versions** checks CurseForge's configured
Forever category every six hours. A newer, untracked game version triggers tests,
a rebuild of the existing addon version and a compatibility-review issue with the
result. The ZIP is a temporary Actions artifact for compatibility review.

Run the workflow manually on main for a check and select `notify` to enable issue
creation for that run. See [monitor operation and limitations](docs/CURSEFORGE.md#forever-catalog-monitoring).

## Rollback

Exit the game and back up this addon's per-character `FollowGuard.lua`
SavedVariables file under `WTF`. Replace only `Interface/AddOns/FollowGuard` with
the previous package, restoring this addon's saved file if needed.
To stop using the addon, disable it in the AddOns menu.

## License

Copyright © 2026 Martin Gammelgård Rasmussen. **[MIT License](LICENSE)**,
including original repository artwork. World of Warcraft and Blizzard are
trademarks of their respective owners. FollowGuard is independent of Blizzard Entertainment.
