import asyncio
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from app.dsh_runner import DshSequentialRunner
from app.main import AgentSettings, create_app
from app.services_ctl import run_service_action


class TestPhase1bAndPhase2(unittest.TestCase):
    def _make_app(self):
        settings = AgentSettings(
            token="unit-test-token-123456",
            allowed_models=frozenset({"qwen3:8b-agent"}),
            dashboard_origins=frozenset({"http://127.0.0.1:3000"}),
            ollama_base_url="http://127.0.0.1:11434",
            nvidia_api_key="",
            groq_api_key="",
            nvidia_allowed_models=(),
            groq_allowed_models=(),
            litellm_base_url="",
            litellm_master_key="",
            litellm_allowed_models=(),
            cbm_bin=None,
            dsh_allowed_repos=("demo-repo",),
            projects_root=None,
        )
        return create_app(settings=settings), {"Authorization": "Bearer unit-test-token-123456"}

    def test_cancel_unknown_job_returns_404(self):
        app, headers = self._make_app()
        client = TestClient(app)
        resp = client.delete("/api/agents/jobs/nonexistent", headers=headers)
        self.assertEqual(resp.status_code, 404)

    def test_cancel_requires_auth(self):
        app, _ = self._make_app()
        client = TestClient(app)
        resp = client.delete("/api/agents/jobs/abc123")
        self.assertEqual(resp.status_code, 401)

    def test_cancel_active_job_sets_cancelled_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "demo-repo"
            repo.mkdir()
            script = root / "slow_orch.py"
            script.write_text("import time\ntime.sleep(30)\n", encoding="utf-8")

            async def _exercise():
                runner = DshSequentialRunner(
                    allowed_repos=("demo-repo",),
                    projects_root=root,
                    script_path=script,
                )
                job = await runner.start_job("demo-repo", "test cancel", max_tasks=1)
                await asyncio.sleep(0.15)
                cancelled = await runner.cancel_job(job["job_id"])
                self.assertEqual(cancelled["status"], "cancelling")
                await asyncio.sleep(0.35)
                state = runner.list_jobs()
                self.assertIsNone(state["active_job_id"])
                self.assertEqual(state["jobs"][0]["status"], "cancelled")

            asyncio.run(_exercise())

    def test_start_job_uses_valid_orchestrator_cli_args(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "demo-repo"
            repo.mkdir()
            captured = root / "captured_args.txt"
            script = root / "fake_orch.py"
            script.write_text(
                "import pathlib, sys\n"
                "args = sys.argv[1:]\n"
                "assert '--max-tasks' not in args, args\n"
                "assert '--auto-approve-plan' in args, args\n"
                "cfg_idx = args.index('--config') + 1\n"
                "cfg_path = pathlib.Path(args[cfg_idx])\n"
                "cfg_text = cfg_path.read_text(encoding='utf-8')\n"
                f"pathlib.Path({str(captured)!r}).write_text(repr((args, cfg_text)), encoding='utf-8')\n",
                encoding="utf-8",
            )

            async def _exercise():
                runner = DshSequentialRunner(
                    allowed_repos=("demo-repo",),
                    projects_root=root,
                    script_path=script,
                )
                await runner.start_job("demo-repo", "check cli contract", max_tasks=2)
                for _ in range(30):
                    state = runner.list_jobs()
                    if state["active_job_id"] is None:
                        break
                    await asyncio.sleep(0.05)
                self.assertEqual(state["jobs"][0]["status"], "ok")
                self.assertEqual(state["jobs"][0]["returncode"], 0)
                recorded = captured.read_text(encoding="utf-8")
                self.assertIn("max_tasks: 2", recorded)
                self.assertIn("--auto-approve-plan", recorded)
                self.assertNotIn("--max-tasks", recorded)

            asyncio.run(_exercise())

    def test_services_allowlist_blocks_critical_services(self):
        async def _exercise():
            for forbidden in ("ollama-agent", "tailscale", "sshd", "cron"):
                with self.assertRaises(PermissionError):
                    await run_service_action(forbidden, "stop")
            with self.assertRaises(ValueError):
                await run_service_action("ai-sync", "stop")

        asyncio.run(_exercise())

    def test_services_endpoints_enforce_allowlist(self):
        app, headers = self._make_app()
        client = TestClient(app)

        unauth = client.get("/api/services")
        self.assertEqual(unauth.status_code, 401)

        forbidden = client.post("/api/services/ollama-agent/stop", headers=headers)
        self.assertEqual(forbidden.status_code, 403)

        bad_action = client.post("/api/services/ai-sync/stop", headers=headers)
        self.assertEqual(bad_action.status_code, 400)


if __name__ == "__main__":
    unittest.main()
