import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import addon
import curseforge
import prepare_release
import publish_release
import release_policy
import validate
import version_plan


FIXTURE = "ExampleAddon"
VERSION = "0.2.0"
TOC = f"{FIXTURE}/{FIXTURE}.toc"
LUA = f"{FIXTURE}/src/module.lua"
NOTES = "- First synthetic feature."
CATALOG = [{"id": 401, "name": "8.42.1", "gameVersionTypeID": 77}]


class GitFixture(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "repo"
        self.root.mkdir()
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        addon.git("init", "--initial-branch=work", "--quiet")
        for key, value in (("user.name", "Test"), ("user.email", "test@example.invalid"),
                           ("core.autocrlf", "false"), ("commit.gpgsign", "false"),
                           ("core.hooksPath", str(Path(temporary.name) / "no-hooks"))):
            addon.git("config", key, value)
        self.write("LICENSE", b"Synthetic license\n")
        self.write("README.md", b"Scaffold\n")
        self.scaffold = self.commit("Scaffold")
        self.notes_path = Path(temporary.name) / "notes.md"
        self.notes_path.write_text(NOTES, encoding="utf-8")

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def commit(self, message):
        addon.git("add", "-A")
        addon.git("commit", "--quiet", "-m", message)
        return addon.git("rev-parse", "HEAD").decode().strip()

    def add_fixture(self):
        self.write(TOC, f"## Interface: 12345\r\n## Version: {VERSION}\r\nsrc\\module.lua\r\n".encode())
        self.write(LUA, b"return true\n")
        self.write(f"{FIXTURE}/media/runtime.asset", b"\x00\x01\xff")
        self.commit("Add synthetic addon")

    def review_initial(self):
        self.add_fixture()
        prepare_release.prepare(apply=True, notes_file=self.notes_path, reason="Initial fixture")
        return self.commit("Review initial release")


class RepoTest(GitFixture):
    def test_scaffold_passes_without_package_decision_or_network(self):
        head = addon.snapshot()
        self.assertIsNone(head.version)
        self.assertIsNone(release_policy.check_policy())
        self.assertEqual(version_plan.plan(None, None, {}, {})["decision"], "management-only")
        with patch.object(publish_release, "github") as gh, patch.object(curseforge, "api") as cf:
            with self.assertRaisesRegex(ValueError, "Commit an addon"):
                publish_release.release_plan(head, "alpha")
        gh.assert_not_called()
        cf.assert_not_called()
        self.assertFalse((self.root / "dist").exists())

    def test_initial_release_records_the_committed_version_and_link(self):
        self.add_fixture()
        head = addon.snapshot()
        result = version_plan.plan(None, head.version, {}, head.version_inputs())
        self.assertEqual(result["decision"], "initial-release")
        self.assertFalse(prepare_release.prepare()["written"])
        self.assertFalse((self.root / "release-plan.json").exists())
        with self.assertRaisesRegex(ValueError, "reviewed release-plan"):
            release_policy.check_policy()
        prepare_release.prepare(apply=True, notes_file=self.notes_path, reason="First review")
        self.assertTrue((self.root / "CHANGELOG.md").read_bytes().endswith(NOTES.encode() + b"\n"))
        self.commit("Record release decision")
        decision = release_policy.check_policy()
        self.assertIsNone(decision["base_tag"])
        self.assertEqual(decision["bump"], "initial")
        plan = publish_release.release_plan(addon.snapshot(), "beta")
        self.assertEqual(plan["archive"], f"{FIXTURE}-{VERSION}.zip")
        self.assertIn(f"/blob/v{VERSION}/CHANGELOG.md", plan["notes"])
        self.assertIn(NOTES, plan["notes"])

    def test_zip_contains_only_payload_and_license_and_is_reproducible(self):
        self.add_fixture()
        head = addon.snapshot()
        original = validate.archive_bytes(head)
        self.write(LUA, b"working-tree changes do not affect committed artifacts")
        with zipfile.ZipFile(io.BytesIO(original)) as archive:
            self.assertEqual(set(archive.namelist()), {
                TOC, LUA, f"{FIXTURE}/media/runtime.asset", f"{FIXTURE}/LICENSE",
            })
            self.assertIsNone(archive.testzip())
            self.assertEqual(archive.read(LUA), b"return true\n")
        self.assertEqual(validate.archive_bytes(addon.snapshot()), original)

    def test_removal_of_the_addon_during_bootstrap_fails_comparison(self):
        self.add_fixture()
        head = addon.snapshot()
        addon.git("rm", "-r", FIXTURE)
        self.commit("Remove addon")
        with self.assertRaisesRegex(ValueError, "removed"):
            version_plan.plan(head.version, None, head.version_inputs(), {})

    def test_ambiguous_toc_and_missing_reference_fail(self):
        self.add_fixture()
        self.write("Other/Other.toc", b"## Version: 1.0.0\n")
        self.commit("Add second TOC")
        with self.assertRaisesRegex(ValueError, "exactly one"):
            addon.snapshot()
        addon.git("rm", "Other/Other.toc", LUA)
        self.commit("Remove ambiguous TOC and runtime file")
        with self.assertRaisesRegex(ValueError, "missing or invalid file"):
            addon.snapshot()

    def test_management_changes_keep_version_and_tagged_payload_is_immutable(self):
        self.review_initial()
        addon.git("tag", "v" + VERSION)
        self.write("README.md", b"Management-only\n")
        self.commit("Update README")
        self.assertEqual(release_policy.check_policy()["version"], VERSION)
        self.assertEqual(prepare_release.prepare("v" + VERSION, "patch")["decision"], "management-only")
        self.write(LUA, b"return false\n")
        self.commit("Change installed behavior")
        with self.assertRaisesRegex(ValueError, "after tagging"):
            release_policy.check_policy()
        prepare_release.prepare("v" + VERSION, "patch", apply=True, notes_file=self.notes_path,
                                reason="A compatible fixture fix")
        self.commit("Review patch")
        self.assertEqual(release_policy.check_policy()["version"], "0.2.1")

    def test_publication_review_detects_stale_content_before_tag(self):
        self.review_initial()
        self.write(LUA, b"return false\n")
        self.commit("Change after review")
        with self.assertRaisesRegex(ValueError, "differs from the reviewed decision"):
            release_policy.check_policy()

    def test_lua_check_passes_committed_source_and_reports_compiler_failures(self):
        self.add_fixture()
        head = addon.snapshot()
        with patch.object(validate.shutil, "which", return_value="luac5.1"), \
                patch.object(validate.subprocess, "run", side_effect=[
                    subprocess.CompletedProcess([], 0, b"Lua 5.1.5", b""),
                    subprocess.CompletedProcess([], 1, b"", b"syntax error"),
                ]) as run:
            with self.assertRaisesRegex(ValueError, "module.lua: syntax error"):
                validate.check_lua(head)
        self.assertEqual(run.call_args.kwargs["input"], b"return true\n")


class PublishTest(GitFixture):
    def setUp(self):
        super().setUp()
        self.sha = self.review_initial()
        self.archive_name = f"{FIXTURE}-{VERSION}.zip"
        self.package = validate.archive_bytes(addon.snapshot())
        self.write(f"dist/{self.archive_name}", self.package)
        self.env = {
            "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/main",
            "GITHUB_REPOSITORY": curseforge.REPOSITORY, "GITHUB_SHA": self.sha,
            "GH_TOKEN": "synthetic-github-token", "CURSEFORGE_API_TOKEN": "synthetic-author-token",
            "CURSEFORGE_PROJECT_ID": "302", "CURSEFORGE_GAME_VERSION_ID": "401",
            "CURSEFORGE_GAME_VERSION_NAME": "8.42.1", "CURSEFORGE_GAME_VERSION_TYPE_ID": "77",
        }
        self.enterContext(patch.object(publish_release, "ROOT", self.root))
        self.enterContext(patch.dict(os.environ, self.env, clear=False))
        os.environ.pop("GITHUB_STEP_SUMMARY", None)

    def test_missing_approval_or_config_stops_before_api_calls(self):
        with patch.object(publish_release, "github") as gh, patch.object(curseforge, "api") as cf:
            with self.assertRaisesRegex(ValueError, "explicit"):
                publish_release.publish(VERSION, "alpha")
            with patch.dict(os.environ, {"GITHUB_REF": "refs/heads/another"}):
                with self.assertRaisesRegex(ValueError, "main branch"):
                    publish_release.publish(VERSION, "alpha", approved=True)
            with patch.dict(os.environ, {"CURSEFORGE_PROJECT_ID": ""}):
                with self.assertRaisesRegex(ValueError, "CURSEFORGE_PROJECT_ID"):
                    publish_release.publish(VERSION, "alpha", approved=True)
        gh.assert_not_called()
        cf.assert_not_called()

    def test_remote_existing_tag_and_corrupted_artifact_stop_before_upload(self):
        with patch.object(publish_release, "github", return_value={}) as gh, \
                patch.object(curseforge, "api") as cf:
            with self.assertRaisesRegex(ValueError, "already exists"):
                publish_release.publish(VERSION, "release", approved=True)
            gh.assert_called_once_with(f"/git/ref/tags/v{VERSION}", missing_ok=True)
            self.write(f"dist/{self.archive_name}", b"tampered")
            with self.assertRaisesRegex(ValueError, "differs from the approved source"):
                publish_release.publish(VERSION, "release", approved=True)
        cf.assert_not_called()
        self.assertEqual(gh.call_count, 1)

    def test_inconsistent_catalog_entry_stops_before_tag_creation(self):
        mismatched = [{**CATALOG[0], "gameVersionTypeID": 88}]
        with patch.object(publish_release, "github", return_value=None) as gh, \
                patch.object(curseforge, "api", return_value=mismatched) as cf:
            with self.assertRaisesRegex(ValueError, "version name/type mismatch"):
                publish_release.publish(VERSION, "release", approved=True)
        cf.assert_called_once_with("/game/versions", self.env["CURSEFORGE_API_TOKEN"])
        self.assertEqual([call.args[0] for call in gh.call_args_list],
                         [f"/git/ref/tags/v{VERSION}", f"/releases/tags/v{VERSION}"])

    def simulate_publication(self, *, uploaded=True, downloaded=None):
        events = []
        state = {}

        def github(path, payload=None, missing_ok=False):
            if payload is None:
                self.assertTrue(missing_ok)
                return state.get(path)
            events.append("tag")
            self.assertEqual(payload, {"ref": f"refs/tags/v{VERSION}", "sha": self.sha})
            state[f"/git/ref/tags/v{VERSION}"] = payload

        def gh(*args):
            events.append(args[1])
            if args[1] == "create":
                self.assertIn("--prerelease", args)
                self.assertIn("--latest=false", args)
                self.assertEqual(Path(args[3]).name, self.archive_name)
            if args[1] == "download":
                path = Path(args[args.index("--dir") + 1]) / self.archive_name
                path.write_bytes(self.package if downloaded is None else downloaded)

        def api(path, token, body=None, content_type=None):
            if path == "/game/versions":
                events.append("catalog")
                return CATALOG
            events.append("upload")
            self.assertEqual(path, "/projects/302/upload-file")
            self.assertEqual(token, self.env["CURSEFORGE_API_TOKEN"])
            self.assertIn(f'filename="{self.archive_name}"'.encode(), body)
            self.assertIn(self.package, body)
            self.assertIn("multipart/form-data", content_type)
            metadata = json.loads(body.split(b"application/json\r\n\r\n", 1)[1].split(b"\r\n", 1)[0])
            self.assertEqual(metadata["releaseType"], "beta")
            self.assertEqual(metadata["gameVersions"], [401])
            self.assertFalse(metadata["isMarkedForManualRelease"])
            if not uploaded:
                raise TimeoutError("synthetic uncertain upload")
            return {"id": 501}

        self.enterContext(patch.object(publish_release, "github", side_effect=github))
        self.enterContext(patch.object(publish_release, "gh", side_effect=gh))
        self.enterContext(patch.object(curseforge, "api", side_effect=api))
        self.enterContext(patch("builtins.print"))
        return events

    def test_publishes_the_same_versioned_zip_to_both_services(self):
        events = self.simulate_publication()
        self.assertEqual(publish_release.publish(VERSION, "beta", approved=True), 501)
        self.assertEqual(events, ["catalog", "tag", "create", "download", "upload"])

    def test_download_mismatch_stops_before_curseforge_submission(self):
        events = self.simulate_publication(downloaded=b"unexpected")
        with self.assertRaisesRegex(ValueError, "Published GitHub ZIP differs"):
            publish_release.publish(VERSION, "beta", approved=True)
        self.assertEqual(events, ["catalog", "tag", "create", "download"])

    def test_uncertain_upload_is_not_retried_and_remote_tag_blocks_a_rerun(self):
        events = self.simulate_publication(uploaded=False)
        with self.assertRaises(TimeoutError):
            publish_release.publish(VERSION, "beta", approved=True)
        with self.assertRaisesRegex(ValueError, "already exists"):
            publish_release.publish(VERSION, "beta", approved=True)
        self.assertEqual(events, ["catalog", "tag", "create", "download", "upload"])


if __name__ == "__main__":
    unittest.main()
