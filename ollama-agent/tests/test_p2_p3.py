import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.cbm import run_cbm_tool, validate_name_pattern, validate_project_name
from app.dsh_runner import DshSequentialRunner, read_orchestrator_reports
from app.providers import build_orchestration_catalog, parse_model_route, plan_execution_candidates


class TestLiteLLMRouting(unittest.TestCase):
    def test_parse_litellm_route(self):
        route = parse_model_route("litellm:nemotron-lightning-nvidia")
        self.assertEqual(route.provider, "litellm")
        self.assertEqual(route.model_id, "nemotron-lightning-nvidia")

    def test_catalog_includes_litellm_when_configured(self):
        cat = build_orchestration_catalog(
            local_ollama_models=["qwen3:8b-agent"],
            nvidia_models=(),
            groq_models=(),
            litellm_models=("nemotron-lightning-nvidia", "cohere-command-a-plus"),
        )
        self.assertTrue(cat["orchestration"]["litellm_enabled"])
        self.assertIn("litellm:cohere-command-a-plus", cat["models"])

    def test_sensitive_still_forces_local_ollama(self):
        candidates, reason = plan_execution_candidates(
            requested_model="litellm:nemotron-lightning-nvidia",
            local_ollama_models=["qwen3:8b-agent"],
            nvidia_models=(),
            groq_models=(),
            sensitive_detected=True,
            has_project_context=False,
            mode="chat",
        )
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].provider, "ollama")
        self.assertIsNotNone(reason)

    def test_litellm_fallback_to_local_ollama(self):
        candidates, reason = plan_execution_candidates(
            requested_model="litellm:cohere-command-a-plus",
            local_ollama_models=["qwen3:8b-agent"],
            nvidia_models=(),
            groq_models=(),
            sensitive_detected=False,
            has_project_context=False,
            mode="chat",
        )
        self.assertIsNone(reason)
        self.assertEqual([c.provider for c in candidates], ["litellm", "ollama"])


class TestCbmBridge(unittest.TestCase):
    def test_project_name_validation(self):
        self.assertEqual(
            validate_project_name("home-merolhack-fl-xeon-nexus-sentinel"),
            "home-merolhack-fl-xeon-nexus-sentinel",
        )
        for bad in ["../etc", "a/b", "a\\b", "foo bar", ""]:
            with self.assertRaises(ValueError):
                validate_project_name(bad)

    def test_pattern_validation(self):
        self.assertEqual(validate_name_pattern(".*Handler.*"), ".*Handler.*")
        for bad in ["", "bad\nline", "bad\x00nul"]:
            with self.assertRaises(ValueError):
                validate_name_pattern(bad)

    def test_disallowed_tool_rejected(self):
        with self.assertRaises(ValueError):
            asyncio.run(run_cbm_tool("delete_project", {"project": "x"}))


class TestDshRunner(unittest.TestCase):
    def test_read_orchestrator_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            rp = Path(tmp) / "20261219-100000.jsonl"
            rp.write_text(
                json.dumps(
                    {
                        "ts": "2026-12-19T10:00:00",
                        "task": "t1",
                        "status": "ok",
                        "elapsed_s": 12.5,
                        "changed": ["README.md"],
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            rows = read_orchestrator_reports(Path(tmp), limit=10)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["run_id"], "20261219-100000-t1")
            self.assertEqual(rows[0]["status"], "ok")

    def test_allowlist_denies_unlisted_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner = DshSequentialRunner(allowed_repos=("allowed-repo",), projects_root=Path(tmp))
            with self.assertRaises(PermissionError):
                asyncio.run(runner.start_job("forbidden-repo", "do something"))


if __name__ == "__main__":
    unittest.main()
