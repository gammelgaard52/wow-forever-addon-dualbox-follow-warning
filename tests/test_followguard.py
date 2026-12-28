import re
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "FollowGuard" / "FollowGuard.lua"
LUA_TEST = ROOT / "tests" / "followguard_test.lua"


class FollowGuardTests(unittest.TestCase):
    def test_distance_warning_and_movable_preview(self):
        executable = shutil.which("lua5.1") or shutil.which("lua")
        if executable:
            subprocess.run([executable, "-e", "assert(_VERSION == 'Lua 5.1')", str(LUA_TEST), str(SOURCE)],
                           cwd=ROOT, check=True)
        else:
            from lupa.lua51 import LuaRuntime

            LuaRuntime().execute(LUA_TEST.read_text(encoding="utf-8"), str(SOURCE))

    def test_passive_api_boundary_and_forever_toc(self):
        forbidden = (
            "AUTOFOLLOW_BEGIN", "AUTOFOLLOW_END", "CHAT_MSG_ADDON", "SendAddonMessage",
            "C_ChatInfo", "SendChatMessage", "FollowUnit", "FollowByName", "TargetUnit",
            "TargetNearestEnemy", "InteractUnit", "CastSpell", "CastSpellByName", "C_Spell",
            "UseAction", "UseItemByName", "RunScript", "RunMacro", "RunMacroText", "C_Macro",
            "MoveForwardStart", "MoveBackwardStart", "JumpOrAscendStart", "SetBindingClick",
            "SecureActionButtonTemplate", "RegisterStateDriver", "securecallfunction",
            "UnitPosition", "C_Map", "EditModeManagerFrame", "EventRegistry", "_G",
            "getfenv", "setfenv", "loadstring", "loadfile", "require", "os", "io", "debug",
        )
        tokens = set(re.findall(r"\b\w+\b", SOURCE.read_text(encoding="utf-8")))
        self.assertFalse(tokens.intersection(forbidden), tokens.intersection(forbidden))
        toc = SOURCE.with_suffix(".toc").read_text(encoding="utf-8").splitlines()
        self.assertIn("## Interface: 16001", toc)
        self.assertIn("## SavedVariablesPerCharacter: FollowGuardPosition, FollowGuardPartner", toc)
        self.assertEqual([line for line in toc if line and not line.startswith("#")], ["FollowGuard.lua"])


if __name__ == "__main__":
    unittest.main()
