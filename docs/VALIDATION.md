# Validation and limitations

## Forever client evidence

FollowGuard targets WoW Forever 1.60.1, Interface 16001. The installed
executable reported build 71619, which matches the reviewed API snapshot.
A reported in-game test found that Follow could start at 29.9 yd and failed at
30.0 yd. The automated tests verify FollowGuard's response to those readings
with mocked APIs. The full in-game acceptance sequence remains pending. [Forever API snapshot and build](https://wowaddons.gg/forever-api)

## Blizzard APIs and policy

| APIs | Use and limits |
|---|---|
| `GetNumGroupMembers`, `IsInRaid`, `IsInInstance`; `PLAYER_LOGIN`, `PLAYER_ENTERING_WORLD`, `GROUP_ROSTER_UPDATE` | Select outdoor parties and update eligibility. |
| `UnitDistanceSquared`, `UnitIsConnected`, `UnitGUID`, `UnitName` and the Forever surname separator | Read the watched `party1` to `party4` slot. Use the GUID to resolve the registered member's current slot and join both readable name parts for display. Distance is unavailable in instances. [Blizzard unit reference](https://raw.githubusercontent.com/Gethe/wow-ui-source/forever/Interface/AddOns/Blizzard_APIDocumentationGenerated/UnitDocumentation.lua) · [Forever name format](https://raw.githubusercontent.com/Gethe/wow-ui-source/forever/Interface/AddOns/Blizzard_FrameXMLUtil/Camelot/NameUtil.lua) · [Distance restrictions](https://warcraft.wiki.gg/wiki/UnitDistanceSquared) |
| `issecretvalue`, `hasanysecretvalues`, `C_Timer.NewTicker` and `Cancel` | Skip secret data and poll only while the party is eligible. [Secret values](https://wowaddons.gg/forever-api/FrameScript) · [Timer API](https://wowaddons.gg/forever-api/C_Timer) |
| `CreateFrame`, `UIParent`, frame and font string methods, `SlashCmdList` and per-character saved variables | Display and reposition an unprotected addon-owned frame. Dragging applies only to the preview. [Frame methods](https://wowaddons.gg/forever-api/SimpleFrameAPI) · [Font string methods](https://wowaddons.gg/forever-api/SimpleFontStringAPI) · [Frame dragging restrictions](https://warcraft.wiki.gg/wiki/API_Frame_StartMoving) |

Forever's public Edit Mode API exposes layout operations. FollowGuard uses its
own frame for the movable preview. [Blizzard's generated Edit Mode reference](https://raw.githubusercontent.com/Gethe/wow-ui-source/forever/Interface/AddOns/Blizzard_APIDocumentationGenerated/EditModeManagerDocumentation.lua)

FollowGuard observes distance and renders the warning locally. Follow, movement,
targeting, and gameplay inputs stay under manual control. Blizzard prohibits
broadcasting input and applying mechanisms that automate or streamline
multiboxing. Formal approval is Blizzard's decision. [Blizzard AddOn Policy](https://us.forums.blizzard.com/en/wow/t/ui-add-on-development-policy/24534) · [WoW multiboxing policy](https://us.forums.blizzard.com/en/wow/t/policy-update-for-input-broadcasting-may-2021/956613/1) · [Blizzard EULA](https://www.blizzard.com/en-gb/legal/08b946df-660a-40e4-a072-1fbde65173b1/blizzard-end-user-license-agreement)

## Automated validation

Use native Lua 5.1 or Lupa's Lua 5.1 runtime for local tests. The tests execute
the production Lua with mocked Blizzard APIs. CI checks the API boundary, TOC,
Lua syntax, release policy, and packaging. The ZIP contains the addon files and
license. See [development commands](../README.md#development).

## In-game acceptance

1. With FollowGuard enabled only for character 1, join character 2 in an outdoor
   party.
2. Keep character 2 stationary and move character 1 away. Verify the name and
   distance, yellow from 22.0 yd, and red from 30.0 yd. Move closer and verify
   yellow just below 30.0 yd and a clear display below 22.0 yd.
3. Try initiating `/follow` manually at 29.9 yd and at 30.0 yd. Repeat the
   distance test after manually starting and interrupting Follow. Verify that
   the warning still tracks distance.
4. Open `/followguard`, drag the preview, close it with the same command, and
   reload the UI. Verify the saved position and then check `/followguard reset`.
5. Add a third party member. Select character 2 and type `/followguard watch`.
   Switch targets and reload the UI. Verify the warning still follows character
   2, then use `/followguard clear` and verify the larger-party warning stops.
