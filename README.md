# FollowGuard

FollowGuard shows a text-only distance warning for a partner in an outdoor party in World of Warcraft: Forever. It runs on character 1 and reads the game's local party data. Character 2 can use the default client.

## Install and use

1. Extract the test ZIP so the TOC is at `_forever_/Interface/AddOns/FollowGuard/FollowGuard.toc`.
2. Enable FollowGuard for character 1 in the AddOns list and leave it disabled for character 2 if both characters share the installation.
3. Join an outdoor party. In a party of two, FollowGuard automatically watches the other member. In a party of three to five, select your partner as your target and type **`/followguard watch`** exactly as shown. The addon reads the name from your current target. You can change targets afterward.

The selection is saved per character and resumes when that member rejoins your party. Use `/followguard clear` to remove it. In larger parties, the warning waits until the saved member is present. FollowGuard checks their distance about every 100 ms and displays their first name, surname and distance in yards. Type `/followguard help` in game to see the available commands.

| Distance | Warning |
| --- | --- |
| Below 23 yd | No new warning |
| 23 to below 28 yd | Yellow |
| 28 yd or more | Red |
| Below 21 yd on return | Clears the warning |

The red cutoff is 28 yd in both directions. The distance rounds down to one decimal place, so a reading just below 28 yd shows 27.9 yd in yellow. Yellow remains visible until below 21 yd. Solo play, raids and instances pause monitoring. A disconnect or unavailable reading clears the current warning, and valid readings resume automatically. The 28 yd threshold uses the documented Follow interaction range. Actual initiation distance on the installed build still needs a live check. [Follow interaction range](https://warcraft.wiki.gg/wiki/CheckInteractDistance)

## Move the warning

Type `/followguard` to show a movable preview. Drag it with the left mouse button, then type `/followguard` again to resume the live display. The client saves the position per character across reloads and logins. Use `/followguard reset` to restore the position above screen center. This preview uses the addon's own frame because Forever's public Edit Mode API exposes layout operations only. [Blizzard's generated Edit Mode reference](https://raw.githubusercontent.com/Gethe/wow-ui-source/forever/Interface/AddOns/Blizzard_APIDocumentationGenerated/EditModeManagerDocumentation.lua)

## Compatibility, APIs and policy

The TOC targets WoW Forever 1.60.1, Interface 16001. The installed executable reported build 71619, which matches the reviewed API snapshot. Live-client acceptance is pending. [Forever API snapshot and build](https://wowaddons.gg/forever-api)

| APIs | Use and limits |
| --- | --- |
| `GetNumGroupMembers`, `IsInRaid`, `IsInInstance`; `PLAYER_LOGIN`, `PLAYER_ENTERING_WORLD`, `GROUP_ROSTER_UPDATE` | Select outdoor parties and update eligibility. |
| `UnitDistanceSquared`, `UnitIsConnected`, `UnitGUID`, `UnitName` and the Forever surname separator | Read the watched `party1` to `party4` slot. Use the GUID to resolve the registered member's current slot and join both readable name parts for display. Distance is unavailable in instances. [Blizzard unit reference](https://raw.githubusercontent.com/Gethe/wow-ui-source/forever/Interface/AddOns/Blizzard_APIDocumentationGenerated/UnitDocumentation.lua) · [Forever name format](https://raw.githubusercontent.com/Gethe/wow-ui-source/forever/Interface/AddOns/Blizzard_FrameXMLUtil/Camelot/NameUtil.lua) · [Distance restrictions](https://warcraft.wiki.gg/wiki/UnitDistanceSquared) |
| `issecretvalue`, `hasanysecretvalues`, `C_Timer.NewTicker` and `Cancel` | Skip secret data and poll only while the party is eligible. [Secret values](https://wowaddons.gg/forever-api/FrameScript) · [Timer API](https://wowaddons.gg/forever-api/C_Timer) |
| `CreateFrame`, `UIParent`, frame and font string methods, `SlashCmdList` and per-character saved variables | Display and reposition an unprotected addon-owned frame. Dragging applies only to the preview. [Frame methods](https://wowaddons.gg/forever-api/SimpleFrameAPI) · [Font string methods](https://wowaddons.gg/forever-api/SimpleFontStringAPI) · [Frame dragging restrictions](https://warcraft.wiki.gg/wiki/API_Frame_StartMoving) |

FollowGuard only observes distance and renders the warning locally. Follow, movement, targeting and all gameplay inputs stay under manual control. Blizzard prohibits broadcasting input and applying mechanisms that automate or streamline multiboxing. Public API usage and the regression tests do not establish formal Blizzard approval. [Blizzard AddOn Policy](https://us.forums.blizzard.com/en/wow/t/ui-add-on-development-policy/24534) · [WoW multiboxing policy](https://us.forums.blizzard.com/en/wow/t/policy-update-for-input-broadcasting-may-2021/956613/1) · [Blizzard EULA](https://www.blizzard.com/en-gb/legal/08b946df-660a-40e4-a072-1fbde65173b1/blizzard-end-user-license-agreement)

## Test and build

```text
python -m unittest discover -s tests -p "test_*.py"
python scripts/release_policy.py
python scripts/validate.py
```

The tests execute the production Lua with mocked Blizzard APIs. CI checks the API boundary, TOC, Lua syntax, release policy and ZIP packaging. The ZIP contains the addon files and license. Use native Lua 5.1 or Lupa's Lua 5.1 runtime for local tests.

### In-game acceptance

1. With FollowGuard enabled only for character 1, join character 2 in an outdoor party.
2. Keep character 2 stationary and move character 1 away. Verify the name and distance, yellow at 23 yd and red at 28 yd. Move closer and verify yellow just below 28 yd and a clear display below 21 yd.
3. Try initiating `/follow` manually just inside and just outside the documented limit. Repeat the distance test after manually starting and interrupting Follow. Verify that the warning still tracks distance.
4. Open `/followguard`, drag the preview, close it with the same command, and reload the UI. Verify the saved position and then check `/followguard reset`.
5. Add a third party member. Select character 2 and type `/followguard watch`. Switch targets and reload the UI. Verify the warning still follows character 2, then use `/followguard clear` and verify the larger-party warning stops.

See [CurseForge and release setup](docs/CURSEFORGE.md) for publication and Forever version monitoring.
