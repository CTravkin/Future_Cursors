import json
import os
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from Source import release


def published(tag, **overrides):
    return {"tag_name": tag, "draft": False, "prerelease": False, **overrides}


class WorkflowTests(unittest.TestCase):
    def test_workflow_steps_use_the_same_manifest_and_commit(self):
        manifest = Path(release.__file__).with_name("theme.toml")
        metadata = tomllib.loads(manifest.read_text(encoding="utf-8"))["release"]
        version = metadata["version"]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "outputs"
            self.enterContext(patch.dict(os.environ, GITHUB_OUTPUT=str(output), RUNNER_TEMP=directory,
                                         GITHUB_REPOSITORY="owner/project", GITHUB_SHA="abc",
                                         GITHUB_REF_TYPE="branch", GITHUB_REF="refs/heads/release"))
            with patch.object(sys, "argv", ["release", "metadata"]):
                release.main()
            self.assertEqual(output.read_text().splitlines(), [f"version={version}"])
            tag = f"Future/{version}"
            os.environ.update(GITHUB_REF_TYPE="tag", GITHUB_REF_NAME=tag, GITHUB_REF=f"refs/tags/{tag}")
            with (
                patch.object(sys, "argv", ["release", "resolve"]),
                patch.object(release, "verify_tag") as verify,
                patch.object(release, "verified_build", return_value=(90, 72)) as lookup,
            ):
                release.main()
                verify.assert_called_once_with(tag, "abc")
                lookup.assert_called_once_with("owner/project", "abc", tag)
            self.assertEqual(output.read_text().splitlines()[1:], ["run_id=90", "artifact_id=72"])
            with patch.object(sys, "argv", ["release", "draft"]), patch.object(release, "draft") as draft:
                release.main()
                draft.assert_called_once_with(tag, version, metadata["build"], "Future", Path(directory) / "packages")


class ProductTests(unittest.TestCase):
    def test_remote_tag_must_still_match_verified_commit(self):
        for sha, signed in (("abc", True), ("other", True), ("abc", False)):
            commit = {"sha": sha, "commit": {"verification": {"verified": signed}}}
            with patch.object(release, "api", return_value=commit) as api:
                if sha == "abc" and signed:
                    release.verify_tag("Future/1.28.4", "abc")
                else:
                    with self.assertRaises(ValueError):
                        release.verify_tag("Future/1.28.4", "abc")
                api.assert_called_once_with("commits/refs%2Ftags%2FFuture%2F1.28.4")

    def test_tag_requires_exact_prefix_and_manifest_version(self):
        for name in ("Poise", "Future"):
            self.assertEqual(release.product_for(name + "/1.28.4", "1.28.4"), name)
        for tag in ("1.28.4", "poise/1.28.4", "Future-1.28.4", "Poise/1.28.3",
                    "Future/1.28.4/stable", "Poise/v1.28.4", "Poise/01.28.4"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                release.product_for(tag, "1.28.4")

    def test_baselines_ignore_drafts_other_products_and_later_versions(self):
        releases = [
            published("1.17.8"), published("Future/1.28.4"), published("Poise/2.0.9"),
            published("Poise/2.0.10"), published("Poise/2.0.11", draft=True),
            published("Poise/2.0.12", prerelease=True), published("Poise/2.0.15"),
            published("Poise/2.0.13-rc1"), published("Future/2.0.13"),
        ]
        self.assertEqual(release.previous_tag(releases, "Poise", "2.0.14"), "Poise/2.0.10")
        self.assertEqual(release.previous_tag(releases, "Future", "2.0.0"), "Future/1.28.4")
        self.assertEqual(release.previous_tag(releases, "Future", "1.28.4"), "1.17.8")
        self.assertIsNone(release.previous_tag(releases, "Poise", "2.0.0"))


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.run = dict(id=90, head_sha="abc", head_repository={"full_name": "owner/project"},
                        path=".github/workflows/build.yml", head_branch="release", event="push",
                        run_number=15, status="completed", conclusion="success")
        self.jobs = [dict(name=name, conclusion="success", run_attempt=1,
                          started_at=f"2026-12-23T17:{start}:00Z", completed_at=f"2026-12-23T17:{end}:00Z")
                     for name, start, end in (("build", 17, 32), ("windows", 32, 35), ("macos", 47, 48))]
        self.history = []
        self.expected_attempt = 1
        self.artifact = dict(id=72, name="cursor-packages-1", workflow_run={"id": 90, "head_sha": "abc"},
                             expired=False, digest="sha256:" + "a" * 64)

    def resolve(self, *runs):
        def api(endpoint):
            if endpoint.startswith("actions/workflows/build.yml/runs?head_sha=abc"):
                return {"workflow_runs": list(runs or [self.run])}
            if endpoint == "actions/runs/90/jobs?filter=all&per_page=100":
                return {"jobs": self.jobs + self.history, "total_count": len(self.jobs) + len(self.history)}
            if endpoint == "actions/runs/90/jobs?filter=latest&per_page=100":
                return {"jobs": self.jobs}
            self.assertEqual(endpoint, f"actions/runs/90/artifacts?name=cursor-packages-{self.expected_attempt}")
            return {"artifacts": [self.artifact]}

        with patch.object(release, "api", api):
            return release.verified_build("owner/project", "abc", "Future/1.28.4")

    def test_platform_retry_reuses_the_build_artifact(self):
        # GitHub copies successful jobs into the retry with new IDs and attempt numbers.
        self.history = [self.jobs[0].copy(), self.jobs[1].copy(), self.jobs[2] | dict(conclusion="cancelled")]
        for job in self.jobs:
            job["run_attempt"] = 2
        self.assertEqual(self.resolve(), (90, 72))
        self.run.update(event="workflow_dispatch", head_branch="Future/1.28.4")
        self.assertEqual(self.resolve(), (90, 72))

    def test_full_rebuild_never_reuses_an_earlier_artifact(self):
        self.history = [self.jobs[0] | dict(started_at="2026-12-23T16:30:00Z", completed_at="2026-12-23T16:45:00Z")]
        for job in self.jobs:
            job["run_attempt"] = 2
        self.expected_attempt = 2
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.resolve()
        self.artifact["name"] = "cursor-packages-2"
        self.assertEqual(self.resolve(), (90, 72))
        self.jobs[1]["started_at"] = "2026-12-23T16:45:00Z"
        with self.assertRaisesRegex(ValueError, "predate"):
            self.resolve()

    def test_wrong_origin_or_failed_run_is_not_eligible(self):
        for change in (dict(head_sha="other"), dict(head_branch="main"), dict(event="pull_request"),
                       dict(head_repository={"full_name": "fork/project"}), dict(path="other.yml"),
                       dict(conclusion="failure"), dict(status="in_progress"),
                       dict(event="workflow_dispatch", head_branch="Poise/1.28.4")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.resolve(self.run | change)
        with self.assertRaises(ValueError):
            self.resolve(self.run, self.run | dict(run_number=16, conclusion="failure"))

    def test_platform_checks_must_actually_pass(self):
        self.jobs[0]["run_attempt"] = 2
        with self.assertRaisesRegex(ValueError, "predate"):
            self.resolve()
        self.jobs[0]["run_attempt"] = 1
        self.jobs[2]["conclusion"] = "skipped"
        with self.assertRaises(ValueError):
            self.resolve()

    def test_artifact_must_match_run_and_commit(self):
        original = self.artifact
        for change in (dict(expired=True), dict(name="cursor-packages-2"), dict(digest=None),
                       dict(workflow_run={"id": 90, "head_sha": "def"}),
                       dict(workflow_run={"id": 89, "head_sha": "abc"})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.artifact = original | change
                self.resolve()


class DraftTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.version = "2.0.0"
        for edition in ("Poise", "Future Original", "Future Legacy"):
            (self.root / edition).mkdir()
            for filename in release.archive_names(self.version, edition).values():
                (self.root / edition / filename).write_bytes(filename.encode())
        self.enterContext(patch.dict(os.environ, GITHUB_REPOSITORY="owner/project", GITHUB_SHA="abc"))

    def test_bad_inventory_is_rejected_before_release_access(self):
        path = next((self.root / "Poise").iterdir())
        path.write_bytes(b"")
        with self.assertRaises(ValueError):
            release.packages(self.root, self.version, "Future")
        path.unlink()
        with self.assertRaises(ValueError):
            release.packages(self.root, self.version, "Future")

    def test_draft_creation_is_scoped_and_retries_preserve_notes(self):
        for product, name, count in (("Future", "Future Cursors", 6), ("Poise", "Poise Cursor", 3)):
            tag = product + "/" + self.version
            record = published(tag, id=33, name=f"{name} 2.0.0 (build 101)", draft=True, assets=[])
            assets = release.packages(self.root, self.version, product)
            self.assertEqual(len(assets), count)
            self.assertTrue(all(n.startswith(product + "_") for n in assets))
            uploaded = [dict(name=n, digest=digest, state="uploaded") for n, (_, digest) in assets.items()]

            def send(command, *, check):
                self.assertTrue(check)
                if command[2] == "create":
                    self.assertIn("--draft", command)
                    self.assertIn("--verify-tag", command)
                    if product == "Future":
                        self.assertEqual(command[-2:], ["--notes-start-tag", "1.17.8"])
                    else:
                        self.assertNotIn("--generate-notes", command)
                else:
                    self.assertEqual(command[2:4], ["upload", tag])
                    self.assertNotIn("--clobber", command)
                    self.assertEqual(set(command[6:]), {assets[a["name"]][0] for a in uploaded
                                                       if a not in record["assets"]})
                    record["assets"] = uploaded.copy()

            def api(path):
                if path.startswith("commits/"):
                    return {"sha": "abc", "commit": {"verification": {"verified": True}}}
                return [record] if "?" in path else record

            previous = json.dumps([[published("1.17.8")]])
            with (
                patch.object(release.subprocess, "check_output", return_value=previous) as listing,
                patch.object(release, "api", api),
                patch.object(release.subprocess, "run", side_effect=send) as write,
            ):
                release.draft(tag, self.version, 101, product, self.root)
                self.assertEqual(write.call_count, 2)
                record["body"] = "Edited notes"
                for existing, calls in ((uploaded[:-1], 1), (uploaded, 0)):
                    write.reset_mock()
                    record["assets"] = existing
                    listing.return_value = json.dumps([[record]])
                    release.draft(tag, self.version, 101, product, self.root)
                    self.assertEqual(write.call_count, calls)

    def test_new_draft_can_take_time_to_appear(self):
        tag = "Poise/2.0.0"
        assets = release.packages(self.root, self.version, "Poise")
        record = published(tag, id=33, name="Poise Cursor 2.0.0 (build 101)", draft=True,
                           assets=[dict(name=n, digest=digest, state="uploaded")
                                   for n, (_, digest) in assets.items()])
        with (
            patch.object(release, "verify_tag"),
            patch.object(release.subprocess, "check_output", return_value=b"[[]]"),
            patch.object(release.subprocess, "run") as write,
            patch.object(release, "api", side_effect=[
                [], [published("Future/1.28.4")], [record], record | dict(assets=[]), record,
            ]),
            patch("time.sleep") as wait,
        ):
            release.draft(tag, self.version, 101, "Poise", self.root)
            self.assertEqual(wait.call_count, 2)
            self.assertEqual([call.args[0][:4] for call in write.call_args_list],
                             [["gh", "release", "create", tag], ["gh", "release", "upload", tag]])

    def test_missing_draft_stops_without_recreating_it(self):
        with (
            patch.object(release, "verify_tag"),
            patch.object(release.subprocess, "check_output", return_value=b"[[]]"),
            patch.object(release.subprocess, "run") as write,
            patch.object(release, "api", return_value=[]),
            patch("time.sleep"),
            self.assertRaisesRegex(ValueError, "Poise/2.0.0"),
        ):
            release.draft("Poise/2.0.0", self.version, 101, "Poise", self.root)
        self.assertEqual(write.call_count, 1)

    def test_never_overwrite_published_or_unexpected_assets(self):
        assets = release.packages(self.root, self.version, "Poise")
        tag = "Poise/2.0.0"
        record = published(tag, name="Poise", draft=True, assets=[])
        for change in (dict(draft=False), dict(tag_name="Future/2.0.0"), dict(name="Wrong"),
                       dict(assets=[dict(name="extra")]),
                       dict(assets=[dict(name=next(iter(assets)), state="uploaded", digest="wrong")])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                release.missing_assets(record | change, tag, "Poise", assets)
