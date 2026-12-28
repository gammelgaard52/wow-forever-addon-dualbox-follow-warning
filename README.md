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

Run local validation from the repository root with these commands.

```text
python -m unittest discover -s tests -p "test_*.py"
python scripts/release_policy.py
python scripts/validate.py
```

See [release notes](CHANGELOG.md), [validation](docs/VALIDATION.md), and
[repository instructions](AGENTS.md). CI runs the production Lua against mocked
Blizzard APIs and checks the API boundary, TOC, release policy, and ZIP contents.
The [in-game acceptance steps](docs/VALIDATION.md#in-game-acceptance) cover the
live distance readings and warning display.

**Validate addon** runs on pull requests and pushes to `main`. Its version
assessment is advisory, and its release-policy check verifies the reviewed
`release-plan.json`. GitHub-only changes keep the current addon version.
Use [release preparation](docs/CURSEFORGE.md#prepare-a-release) for changes to
the addon or its public distribution.

The owner may dispatch **Release addon (Alpha, Beta or Release)** on `main`
after a version is prepared. The workflow validates the ZIP, creates the GitHub
tag and release, and uploads the same ZIP to CurseForge for moderation. See
[publishing setup and recovery](docs/CURSEFORGE.md#publish-and-recover).

## Forever version monitoring

Once enabled, **Monitor Forever versions** checks the configured CurseForge
catalog every six hours. A newer, untracked version triggers validation and a
rebuild of the current addon. The workflow retains a temporary ZIP artifact and
can open a compatibility-review issue. Manual runs create an issue only when
`notify` is selected. See [monitor setup and operation](docs/CURSEFORGE.md#forever-catalog-monitoring).

## Rollback

Exit Forever and back up this addon's per-character `FollowGuard.lua`
SavedVariables file under `WTF`. Replace the `Interface/AddOns/FollowGuard`
folder with the previous package and restore the saved settings if needed.
To stop using FollowGuard, disable it in the AddOns menu.

## License

Copyright © 2026 Martin Gammelgaard Rasmussen. **[MIT License](LICENSE)**,
including repository artwork.
