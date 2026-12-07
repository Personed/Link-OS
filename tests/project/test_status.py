import copy
import importlib.util
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("project_tool", ROOT / "scripts/project.py")
project = importlib.util.module_from_spec(spec)
spec.loader.exec_module(project)


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.config, self.tasks, self.evidence = project.load_project(ROOT)
        self.evidence = {"schemaVersion": 1, "candidate": {
            "version": None, "sha256": None, "commit": None, "releaseUrl": None,
        }, "taskEvidence": {}, "gateEvidence": {}}
        self.snapshot = {
            "repository": "Personed/Link-OS", "syncStatus": "live",
            "fetchedAt": "2026-12-03T20:00:00+00:00",
            "issues": [], "releases": [], "workflowRuns": [],
        }

    def close_all(self):
        self.snapshot["issues"] = [{
            "number": index, "title": task["title"], "state": "closed",
            "state_reason": "completed", "body": f"<!-- link-os-task: {task['id']} -->",
            "labels": [], "html_url": f"https://github.com/Personed/Link-OS/issues/{index}",
        } for index, task in enumerate(self.tasks, 1)]

    def approve_all(self):
        self.close_all()
        self.evidence["candidate"] = {
            "version": "test-fixture-only", "sha256": "1" * 64, "commit": "a" * 40,
            "releaseUrl": "https://github.com/Personed/Link-OS/releases/tag/test-fixture-only",
        }
        record = {
            "status": "passed", "commit": "a" * 40, "environment": "review",
            "validatedAt": "2026-12-03T20:00:00+00:00",
            "links": ["https://github.com/Personed/Link-OS/actions/runs/1"],
            "summary": "Fixture exclusiva dos testes; nunca publicada como evidência.",
        }
        self.evidence["taskEvidence"] = {
            task["id"]: {
                **copy.deepcopy(record),
                **({"artifactSha256": "1" * 64} if task["phase"] in {"M1", "M2", "M3", "M4", "M5", "M6"} else {}),
            }
            for task in self.tasks
        }
        self.evidence["gateEvidence"] = {
            g["id"]: {**copy.deepcopy(record), "artifactSha256": "1" * 64}
            for g in self.config["gates"]
        }
        self.evidence["gateEvidence"]["G3"]["environment"] = "vm"
        self.evidence["gateEvidence"]["G7"]["environment"] = "hardware"
        self.evidence["gateEvidence"]["G8"].update({
            "environment": "hardware", "durationDays": 14, "successfulUpdateCycles": 2,
            "ownerAccepted": True,
        })
        self.snapshot["releases"] = [{
            "draft": False, "prerelease": True, "tag_name": "test-fixture-only",
            "name": "Fixture sintética; não representa uma ISO real",
            "html_url": self.evidence["candidate"]["releaseUrl"],
            "published_at": "2026-12-03T20:00:00Z",
            "assets": [{"name": "test-fixture-only.iso"}],
        }]

    def status(self):
        return project.make_status(self.config, self.tasks, self.evidence, self.snapshot)

    def test_malformed_https_urls_fail_validation(self):
        for url in (
            "https://[::1/release",
            "https://@example.org/release",
            "https://example.org:abc/release",
            "https://example.org:65536/release",
            "https://example.org:0/release",
        ):
            with self.subTest(url=url):
                self.evidence["candidate"]["releaseUrl"] = url
                with self.assertRaisesRegex(ValueError, r"candidate\.releaseUrl inválido"):
                    project.validate_project(self.config, self.tasks, self.evidence)

    def test_reports_evidence_fields_with_incorrect_json_types(self):
        self.approve_all()
        task_id = self.tasks[0]["id"]
        self.evidence["candidate"]["sha256"] = 123
        self.evidence["taskEvidence"][task_id].update(commit=None, validatedAt=None)

        with self.assertRaises(ValueError) as error:
            project.validate_project(self.config, self.tasks, self.evidence)

        self.assertIn("candidate.sha256 inválido", str(error.exception))
        self.assertIn(f"{task_id}: commit de aprovação inválido", str(error.exception))
        self.assertIn(f"{task_id}: data de aprovação inválida", str(error.exception))

    def test_reports_invalid_evidence_objects(self):
        self.evidence.update(candidate=[], taskEvidence=None, gateEvidence={"G1": "invalid"})

        with self.assertRaises(ValueError) as error:
            project.validate_project(self.config, self.tasks, self.evidence)

        for field in ("candidate", "taskEvidence", "gateEvidence.G1"):
            self.assertIn(f"O campo {field} deve ser um objeto JSON.", str(error.exception))

    def test_empty_repository_has_zero_proven_readiness(self):
        result = self.status()
        self.assertEqual(result["summary"]["readinessPassed"], 0)
        self.assertEqual(result["readiness"]["status"], "not_ready")
        self.assertEqual(result["nextAction"]["taskId"], "LOS-001")

    def test_new_html_references_current_assets_despite_browser_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "site"
            source.mkdir()
            (source / "index.html").write_text('<link href="./styles.css"><script src="./app.js"></script>')
            (source / "styles.css").write_text('body { color: white; }')
            (source / "app.js").write_text('/* first interface */')
            output = root / "dist"
            project.build_site(root, output, {})
            first = re.findall(r'\./([^\"]+)', (output / "index.html").read_text())
            self.assertTrue(all((output / name).is_file() for name in first))
            (source / "app.js").write_text('/* updated interface */')
            project.build_site(root, output, {})
            second = re.findall(r'\./([^\"]+)', (output / "index.html").read_text())
            self.assertEqual(first[0], second[0])
            self.assertNotEqual(first[1], second[1])
            self.assertEqual((output / second[1]).read_text(), '/* updated interface */')

    def test_build_site_refuses_output_inside_its_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "site"
            source.mkdir()
            output = source / "dist"

            with self.assertRaisesRegex(ValueError, "Diretório de saída precisa ser separado"):
                project.build_site(root, output, {})

            self.assertFalse(output.exists())

    def test_rebuild_refuses_to_reuse_a_missing_source_asset(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "site"
            source.mkdir()
            (source / "index.html").write_text('<script src="./app.js"></script>')
            (source / "app.js").write_text('/* previous application */')
            (source / "styles.css").write_text('body {}')
            output = root / "dist"
            project.build_site(root, output, {"version": "previous"})

            (source / "app.js").unlink()
            with self.assertRaisesRegex(ValueError, r"O site precisa conter app\.js"):
                project.build_site(root, output, {"version": "current"})

            self.assertEqual(project.read_json(output / "data/status.json"), {"version": "previous"})

    def test_closed_issues_without_evidence_never_approve_iso(self):
        self.close_all()
        result = self.status()
        self.assertEqual(result["summary"]["completedTasks"], len(self.tasks))
        self.assertEqual(result["summary"]["verifiedTasks"], 0)
        self.assertEqual(result["summary"]["readinessPercent"], 0)

    def test_all_matching_evidence_and_complete_issues_can_pass(self):
        self.approve_all()
        result = self.status()
        self.assertEqual(result["summary"]["readinessPercent"], 100)
        self.assertEqual(result["readiness"]["status"], "ready")

    def test_reviewed_gate_waits_for_a_transitive_prerequisite(self):
        self.approve_all()
        self.evidence["taskEvidence"].pop("LOS-004")

        result = self.status()
        tasks = {task["id"]: task for task in result["tasks"]}
        gates = {gate["id"]: gate for gate in result["readiness"]["gates"]}
        self.assertEqual(tasks["LOS-009"]["status"], "blocked")
        self.assertEqual(gates["G3"]["status"], "blocked")
        self.assertEqual(result["readiness"]["status"], "not_ready")
        self.assertEqual(result["nextAction"]["taskId"], "LOS-004")

    def test_next_action_points_to_reopened_prerequisite(self):
        self.approve_all()
        prerequisite = next(
            issue for issue in self.snapshot["issues"]
            if issue["body"] == "<!-- link-os-task: LOS-004 -->"
        )
        prerequisite.update(state="open", state_reason=None, labels=["status:blocked"])

        result = self.status()
        tasks = {task["id"]: task for task in result["tasks"]}
        self.assertTrue(tasks["LOS-005"]["complete"])
        self.assertEqual(tasks["LOS-005"]["status"], "blocked")
        self.assertEqual(result["nextAction"]["taskId"], "LOS-004")

    def test_not_planned_issue_is_not_completed(self):
        self.approve_all()
        self.snapshot["issues"][0]["state_reason"] = "not_planned"
        result = self.status()
        self.assertEqual(result["tasks"][0]["status"], "cancelled")
        self.assertEqual(result["summary"]["completedTasks"], len(self.tasks) - 1)
        self.assertEqual(result["readiness"]["status"], "not_ready")

    def test_new_candidate_invalidates_previous_iso_gate_evidence(self):
        self.approve_all()
        self.evidence["candidate"]["sha256"] = "2" * 64
        result = self.status()
        self.assertEqual(result["readiness"]["status"], "not_ready")
        self.assertLess(result["summary"]["readinessPercent"], 100)

    def test_validation_evidence_requires_iso_hash(self):
        self.approve_all()
        self.evidence["taskEvidence"]["LOS-034"].pop("artifactSha256")
        with self.assertRaisesRegex(ValueError, "LOS-034: falta SHA256"):
            self.status()

    def test_validation_task_must_match_candidate_commit_and_iso(self):
        for field, wrong_value in (("commit", "b" * 40), ("artifactSha256", "2" * 64)):
            with self.subTest(field=field):
                self.approve_all()
                self.evidence["taskEvidence"]["LOS-034"][field] = wrong_value
                result = self.status()
                task = next(task for task in result["tasks"] if task["id"] == "LOS-034")
                self.assertEqual(task["status"], "awaiting_validation")
                self.assertEqual(result["readiness"]["status"], "not_ready")

    def test_planning_and_optional_reviews_can_remain_independent_of_iso(self):
        self.approve_all()
        for task in self.tasks:
            if task["phase"] in {"M0", "M7"}:
                self.evidence["taskEvidence"][task["id"]]["commit"] = "b" * 40
        self.evidence["gateEvidence"]["G1"].pop("artifactSha256")
        self.evidence["gateEvidence"]["G1"]["commit"] = "b" * 40
        self.assertEqual(self.status()["readiness"]["status"], "ready")

    def test_optional_unify_tasks_do_not_block_readiness_without_critical_labels(self):
        self.approve_all()
        for task, issue in zip(self.tasks, self.snapshot["issues"]):
            if not task["required"]:
                issue.update(state="open", state_reason=None, labels=[{"name": "priority:P2"}])
                self.evidence["taskEvidence"].pop(task["id"])
        self.assertEqual(self.status()["readiness"]["status"], "ready")

    def test_approval_without_commit_is_rejected(self):
        self.approve_all()
        self.evidence["taskEvidence"]["LOS-001"].pop("commit")
        with self.assertRaises(ValueError):
            self.status()

    def test_duplicate_task_markers_fail_closed(self):
        self.close_all()
        duplicate = copy.deepcopy(self.snapshot["issues"][0])
        duplicate["number"] = 999
        self.snapshot["issues"].append(duplicate)
        result = self.status()
        self.assertIsNone(result["tasks"][0]["issueNumber"])
        self.assertEqual(result["summary"]["completedTasks"], len(self.tasks) - 1)
        self.assertEqual(result["summary"]["additionalIssues"], 2)

    def test_multiple_task_ids_in_one_issue_do_not_claim_tasks(self):
        self.close_all()
        self.snapshot["issues"][0]["body"] += "\n<!-- link-os-task: LOS-002 -->\n"
        result = self.status()
        self.assertIsNone(result["tasks"][0]["issueNumber"])
        self.assertEqual(result["tasks"][1]["issueNumber"], 2)
        self.assertEqual(result["summary"]["additionalIssues"], 1)

    def test_sync_skips_conflicting_ids_and_retains_independent_tasks(self):
        self.close_all()
        self.snapshot["issues"][0]["body"] += "\n<!-- link-os-task: LOS-002 -->\n"
        github = Mock(token=None)
        github.pages.return_value = self.snapshot["issues"][:2]
        result = project.sync_issues(self.config, self.tasks, github, dry_run=True)
        self.assertEqual(result["existing"], 1)
        self.assertEqual(result["conflicts"], ["LOS-001"])
        self.assertEqual(result["wouldCreate"], [task["id"] for task in self.tasks[2:]])
        github.request.assert_not_called()

    def test_pull_requests_are_excluded(self):
        self.close_all()
        pull_request = copy.deepcopy(self.snapshot["issues"][0])
        pull_request["number"] = 999
        pull_request["pull_request"] = {"url": "https://api.github.com/example"}
        self.snapshot["issues"].append(pull_request)
        self.assertEqual(self.status()["summary"]["completedTasks"], len(self.tasks))

    def test_checkboxes_are_not_approval(self):
        self.close_all()
        for issue in self.snapshot["issues"]:
            issue["body"] += "\n- [x] Pronto para uso diário\n"
        self.assertEqual(self.status()["summary"]["readinessPassed"], 0)

    def test_new_critical_issue_blocks_release_gate(self):
        self.approve_all()
        self.snapshot["issues"].append({
            "number": 999, "title": "Regressão nova", "state": "open", "body": "",
            "labels": [{"name": "release:blocker"}],
            "html_url": "https://github.com/Personed/Link-OS/issues/999",
        })
        result = self.status()
        self.assertEqual(result["summary"]["additionalBlockers"], 1)
        self.assertEqual(result["summary"]["releaseBlockers"], 1)
        self.assertEqual(next(g for g in result["readiness"]["gates"] if g["id"] == "G6")["status"], "blocked")
        self.assertEqual(result["readiness"]["status"], "not_ready")

    def test_unknown_task_marker_cannot_hide_new_critical_issue(self):
        self.approve_all()
        self.snapshot["issues"].append({
            "number": 999, "title": "Fixture de regressão nova", "state": "open",
            "body": "<!-- link-os-task: LOS-999 -->", "labels": [{"name": "priority:P0"}],
            "html_url": "https://github.com/Personed/Link-OS/issues/999",
        })
        result = self.status()
        self.assertEqual(result["summary"]["additionalIssues"], 1)
        self.assertEqual(result["summary"]["additionalBlockers"], 1)
        self.assertEqual(result["summary"]["releaseBlockers"], 1)
        self.assertEqual(result["readiness"]["status"], "not_ready")

    def test_optional_catalog_task_with_critical_label_blocks_release(self):
        for label in ("release:blocker", "priority:P0"):
            with self.subTest(label=label):
                self.approve_all()
                self.snapshot["issues"][-1].update(
                    state="open", state_reason=None, labels=[{"name": label}]
                )
                result = self.status()
                self.assertEqual(result["summary"]["additionalBlockers"], 0)
                self.assertEqual(result["summary"]["releaseBlockers"], 1)
                self.assertEqual(next(g for g in result["readiness"]["gates"] if g["id"] == "G6")["status"], "blocked")
                self.assertEqual(result["readiness"]["status"], "not_ready")

    def test_dashboard_workflow_is_not_an_iso_build(self):
        self.snapshot["workflowRuns"] = [{
            "path": ".github/workflows/project-pages.yml", "status": "completed",
            "conclusion": "success", "created_at": "2026-12-03T20:00:00Z",
        }]
        self.assertEqual(self.status()["latestBuild"]["status"], "unknown")

    def test_release_without_iso_is_not_an_iso_release(self):
        self.snapshot["releases"] = [{
            "draft": False, "tag_name": "docs-only", "assets": [{"name": "site.zip"}],
        }]
        self.assertEqual(self.status()["latestRelease"]["status"], "none")

    def test_candidate_requires_release_url(self):
        self.approve_all()
        self.evidence["candidate"]["releaseUrl"] = None
        self.assertEqual(self.status()["readiness"]["status"], "not_ready")

    def test_build_prerequisites_can_be_validated_before_first_iso(self):
        self.approve_all()
        self.evidence["candidate"] = {"version": None, "commit": None, "sha256": None, "releaseUrl": None}
        self.evidence["gateEvidence"] = {}
        for task in self.tasks:
            if task["phase"] == "M1" and task["id"] != "LOS-009":
                self.evidence["taskEvidence"][task["id"]].pop("artifactSha256")
        self.snapshot["issues"][8].update(state="open", state_reason=None)
        result = self.status()
        by_id = {task["id"]: task for task in result["tasks"]}
        self.assertTrue(all(by_id[f"LOS-{number:03d}"]["status"] == "verified" for number in range(4, 9)))
        self.assertEqual(by_id["LOS-009"]["status"], "todo")
        self.assertEqual(result["summary"]["readinessPassed"], 0)

    def test_candidate_requires_its_observed_published_iso_release(self):
        scenarios = ("absent", "different_url", "draft", "unpublished", "no_iso")
        for scenario in scenarios:
            with self.subTest(scenario=scenario):
                self.approve_all()
                release = self.snapshot["releases"][0]
                if scenario == "absent":
                    self.snapshot["releases"] = []
                elif scenario == "different_url":
                    release["html_url"] += "-other-fixture"
                elif scenario == "draft":
                    release["draft"] = True
                elif scenario == "unpublished":
                    release["published_at"] = None
                elif scenario == "no_iso":
                    release["assets"] = [{"name": "test-fixture-only-site.zip"}]
                result = self.status()
                self.assertNotEqual(next(g for g in result["readiness"]["gates"] if g["id"] == "G6")["status"], "passed")
                self.assertEqual(result["readiness"]["status"], "not_ready")

    def test_short_hardware_trial_cannot_pass(self):
        self.approve_all()
        self.evidence["gateEvidence"]["G8"]["durationDays"] = 3
        self.assertEqual(self.status()["readiness"]["status"], "not_ready")

    def test_trial_requires_two_update_cycles(self):
        self.approve_all()
        self.evidence["gateEvidence"]["G8"]["successfulUpdateCycles"] = 1
        self.assertEqual(self.status()["readiness"]["status"], "not_ready")

    def test_owner_acceptance_must_be_explicit_boolean_true(self):
        for value in (None, False, "true", 1):
            with self.subTest(value=value):
                self.approve_all()
                self.evidence["gateEvidence"]["G8"]["ownerAccepted"] = value
                self.assertEqual(self.status()["readiness"]["status"], "not_ready")

    def test_hardware_gate_cannot_be_approved_by_vm(self):
        self.approve_all()
        self.evidence["gateEvidence"]["G7"]["environment"] = "vm"
        self.assertEqual(self.status()["readiness"]["status"], "not_ready")

    def test_stored_snapshot_does_not_certify_current_readiness(self):
        self.approve_all()
        self.snapshot["syncStatus"] = "snapshot"
        self.assertEqual(self.status()["readiness"]["status"], "not_ready")

    def test_dependency_cycles_are_rejected(self):
        tasks = copy.deepcopy(self.tasks)
        tasks[0]["dependencyIds"] = [tasks[1]["id"]]
        tasks[1]["dependencyIds"] = [tasks[0]["id"]]
        with self.assertRaises(ValueError):
            project.validate_project(self.config, tasks, self.evidence)


if __name__ == "__main__":
    unittest.main()
