import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from app.main import AgentSettings, create_app


class OllamaAgentApiTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.settings = AgentSettings(
            token="unit-test-agent-token-with-more-than-32-characters",
            allowed_models=frozenset({"qwen3:8b-8k"}),
            dashboard_origins=("https://merolhack.github.io",),
        )

    async def make_client(self, handler):
        app = create_app(
            settings=self.settings,
            transport=httpx.MockTransport(handler),
        )
        client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        )
        return client

    async def test_models_requires_agent_token(self):
        def handler(request):
            return httpx.Response(200, json={"models": []})

        client = await self.make_client(handler)
        async with client:
            response = await client.get("/api/models")

        self.assertEqual(response.status_code, 401)

    async def test_models_only_returns_allowlisted_installed_models(self):
        def handler(request):
            return httpx.Response(
                200,
                json={"models": [{"name": "qwen3:8b-8k"}, {"name": "unapproved:latest"}]},
            )

        client = await self.make_client(handler)
        async with client:
            response = await client.get(
                "/api/models",
                headers={"Authorization": "Bearer " + self.settings.token},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"models": ["qwen3:8b-8k"]})

    async def test_chat_streams_text_and_done_event(self):
        def handler(request):
            self.assertEqual(request.url.host, "127.0.0.1")
            self.assertEqual(request.url.path, "/api/chat")
            body = json.loads(request.content)
            self.assertEqual(body["model"], "qwen3:8b-8k")
            self.assertTrue(body["stream"])
            self.assertEqual(body["options"]["num_predict"], 256)
            content = (
                b'{"message":{"content":"Hola "},"done":false}\n'
                b'{"message":{"content":"mundo"},"done":false}\n'
                b'{"message":{"content":""},"done":true}\n'
            )
            return httpx.Response(200, content=content)

        client = await self.make_client(handler)
        async with client:
            response = await client.post(
                "/api/chat",
                headers={"Authorization": "Bearer " + self.settings.token},
                json={"model": "qwen3:8b-8k", "prompt": "Saluda"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn('"type": "token", "content": "Hola "', response.text)
        self.assertIn('"type": "done"', response.text)

    async def test_chat_rejects_model_outside_allowlist(self):
        def handler(request):
            self.fail("Ollama must not be called for a disallowed model.")

        client = await self.make_client(handler)
        async with client:
            response = await client.post(
                "/api/chat",
                headers={"Authorization": "Bearer " + self.settings.token},
                json={"model": "unapproved:latest", "prompt": "Saluda"},
            )

        self.assertEqual(response.status_code, 403)

    async def test_chat_rejects_shell_command_fields(self):
        def handler(request):
            self.fail("The agent must not accept or execute command fields.")

        client = await self.make_client(handler)
        async with client:
            response = await client.post(
                "/api/chat",
                headers={"Authorization": "Bearer " + self.settings.token},
                json={
                    "model": "qwen3:8b-8k",
                    "prompt": "Describe this server.",
                    "command": "whoami",
                },
            )

        self.assertEqual(response.status_code, 422)

    async def test_settings_reject_non_loopback_ollama_url(self):
        environment = {
            "OLLAMA_AGENT_TOKEN": "unit-test-agent-token-with-more-than-32-characters",
            "OLLAMA_ALLOWED_MODELS": "qwen3:8b-8k",
            "DASHBOARD_ORIGINS": "https://merolhack.github.io",
            "OLLAMA_BASE_URL": "http://192.0.2.1:11434",
        }
        with patch.dict(os.environ, environment):
            with self.assertRaises(RuntimeError):
                AgentSettings.from_environment()

    async def test_chat_reports_upstream_timeout_as_stream_error(self):
        def handler(request):
            raise httpx.ReadTimeout("mock timeout", request=request)

        client = await self.make_client(handler)
        async with client:
            response = await client.post(
                "/api/chat",
                headers={"Authorization": "Bearer " + self.settings.token},
                json={"model": "qwen3:8b-8k", "prompt": "Saluda"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn('"type": "error"', response.text)
        self.assertIn("30 segundos", response.text)

    async def test_cors_allows_configured_origin_without_credentials(self):
        def handler(request):
            return httpx.Response(200, json={"models": []})

        client = await self.make_client(handler)
        async with client:
            response = await client.options(
                "/api/chat",
                headers={
                    "Origin": "https://merolhack.github.io",
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "authorization,content-type",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "https://merolhack.github.io",
        )
        self.assertNotIn("access-control-allow-credentials", response.headers)

    async def test_models_includes_orchestration_when_cloud_keys_configured(self):
        cloud_settings = AgentSettings(
            token=self.settings.token,
            allowed_models=frozenset({"qwen3:8b-8k", "qwen3:8b-agent"}),
            dashboard_origins=self.settings.dashboard_origins,
            nvidia_api_key="test-nvidia-key",
            groq_api_key="test-groq-key",
            nvidia_allowed_models=("moonshotai/kimi-k3.1-pro",),
            groq_allowed_models=("openai/gpt-oss-120b",),
        )

        def handler(request):
            return httpx.Response(200, json={"models": [{"name": "qwen3:8b-8k"}]})

        app = create_app(settings=cloud_settings, transport=httpx.MockTransport(handler))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.get(
                "/api/models",
                headers={"Authorization": "Bearer " + cloud_settings.token},
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("auto:orchestrate", data["models"])
        self.assertIn("groq:openai/gpt-oss-120b", data["models"])
        self.assertIn("nvidia:moonshotai/kimi-k3.1-pro", data["models"])

    async def test_orchestration_falls_back_from_groq_429_to_local_ollama(self):
        cloud_settings = AgentSettings(
            token=self.settings.token,
            allowed_models=frozenset({"qwen3:8b-agent"}),
            dashboard_origins=self.settings.dashboard_origins,
            groq_api_key="test-groq-key",
            groq_allowed_models=("openai/gpt-oss-120b",),
        )

        def handler(request):
            if request.url.host == "api.groq.com":
                return httpx.Response(429, json={"error": {"message": "rate limit"}})
            self.assertEqual(request.url.host, "127.0.0.1")
            return httpx.Response(
                200,
                content=(
                    b'{"message":{"content":"Respaldo local"},"done":false}\n'
                    b'{"message":{"content":""},"done":true}\n'
                ),
            )

        app = create_app(settings=cloud_settings, transport=httpx.MockTransport(handler))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.post(
                "/api/chat",
                headers={"Authorization": "Bearer " + cloud_settings.token},
                json={"model": "auto:orchestrate", "prompt": "Resume el estado"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn('"type": "meta"', response.text)
        self.assertIn('"fallback_from": "groq:openai/gpt-oss-120b"', response.text)
        self.assertIn('"type": "token", "content": "Respaldo local"', response.text)
        self.assertIn('"type": "done"', response.text)

    async def test_privacy_gatekeeper_blocks_cloud_when_secret_detected(self):
        cloud_settings = AgentSettings(
            token=self.settings.token,
            allowed_models=frozenset({"qwen3:8b-agent"}),
            dashboard_origins=self.settings.dashboard_origins,
            groq_api_key="test-groq-key",
            groq_allowed_models=("openai/gpt-oss-120b",),
        )

        def handler(request):
            if request.url.host != "127.0.0.1":
                self.fail("Sensitive prompt must never leave local Ollama.")
            return httpx.Response(
                200,
                content=(
                    b'{"message":{"content":"Procesado localmente"},"done":false}\n'
                    b'{"message":{"content":""},"done":true}\n'
                ),
            )

        app = create_app(settings=cloud_settings, transport=httpx.MockTransport(handler))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.post(
                "/api/chat",
                headers={"Authorization": "Bearer " + cloud_settings.token},
                json={
                    "model": "auto:orchestrate",
                    "prompt": "Revisa -----BEGIN " + "RSA PRIVATE KEY----- abc",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn('"provider": "ollama"', response.text)
        self.assertIn("Gatekeeper de privacidad", response.text)

    async def test_projects_and_context_files_block_secrets_and_traversal(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            proj = root / "dqro.mx"
            (proj / ".git").mkdir(parents=True)
            (proj / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
            (proj / "README.md").write_text("# dqro.mx\nDirectorio Querétaro", encoding="utf-8")
            (proj / ".env").write_text("SECRET=123456", encoding="utf-8")
            (proj / "wp-config.php").write_text("<?php define('DB_PASSWORD', 'x');", encoding="utf-8")

            proj_settings = AgentSettings(
                token=self.settings.token,
                allowed_models=frozenset({"qwen3:8b-8k"}),
                dashboard_origins=self.settings.dashboard_origins,
                projects_root=root,
            )

            def handler(request):
                body = json.loads(request.content)
                self.assertEqual(body["options"]["num_predict"], 1536)
                self.assertIn("Directorio Querétaro", body["messages"][-1]["content"])
                return httpx.Response(
                    200,
                    content=(
                        b'{"message":{"content":"Propuesta lista"},"done":false}\n'
                        b'{"message":{"content":""},"done":true}\n'
                    ),
                )

            app = create_app(settings=proj_settings, transport=httpx.MockTransport(handler))
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
                hdrs = {"Authorization": "Bearer " + proj_settings.token}
                list_resp = await client.get("/api/projects", headers=hdrs)
                self.assertEqual(list_resp.status_code, 200)
                self.assertEqual(
                    list_resp.json()["projects"],
                    [{"name": "dqro.mx", "has_git": True, "branch": "main"}],
                )

                files_resp = await client.get("/api/projects/dqro.mx/files", headers=hdrs)
                self.assertEqual(files_resp.status_code, 200)
                self.assertEqual(files_resp.json()["files"], ["README.md"])

                blocked_resp = await client.post(
                    "/api/chat",
                    headers=hdrs,
                    json={
                        "model": "qwen3:8b-8k",
                        "prompt": "Lee wp-config",
                        "project": "dqro.mx",
                        "files": ["wp-config.php"],
                    },
                )
                self.assertEqual(blocked_resp.status_code, 403)

                trav_resp = await client.get("/api/projects/..%2Fetc/files", headers=hdrs)
                self.assertIn(trav_resp.status_code, (400, 404))

                chat_resp = await client.post(
                    "/api/chat",
                    headers=hdrs,
                    json={
                        "model": "qwen3:8b-8k",
                        "prompt": "Propón una mejora al README",
                        "project": "dqro.mx",
                        "files": ["README.md"],
                        "mode": "propose_diff",
                    },
                )
                self.assertEqual(chat_resp.status_code, 200)
                self.assertIn('"type": "token", "content": "Propuesta lista"', chat_resp.text)

    async def test_chat_records_jsonl_telemetry_entry(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "telemetry.jsonl"

            def handler(request):
                return httpx.Response(
                    200,
                    content=(
                        b'{"message":{"content":"Ok"},"done":false}\n'
                        b'{"message":{"content":""},"done":true}\n'
                    ),
                )

            with patch.dict(os.environ, {"AGENT_TELEMETRY_LOG": str(log_path)}):
                client = await self.make_client(handler)
                async with client:
                    response = await client.post(
                        "/api/chat",
                        headers={"Authorization": "Bearer " + self.settings.token},
                        json={"model": "qwen3:8b-8k", "prompt": "Ping"},
                    )

            self.assertEqual(response.status_code, 200)
            self.assertTrue(log_path.is_file())
            record = json.loads(log_path.read_text(encoding="utf-8").strip().splitlines()[-1])
            self.assertEqual(record["provider"], "ollama")
            self.assertEqual(record["model"], "qwen3:8b-8k")
            self.assertEqual(record["status"], "ok")
            self.assertGreaterEqual(record["est_in_tokens"], 1)
            self.assertGreaterEqual(record["est_out_tokens"], 1)

    async def test_task_category_boilerplate_routes_to_groq(self):
        cloud_settings = AgentSettings(
            token=self.settings.token,
            allowed_models=frozenset({"qwen3:8b-agent"}),
            dashboard_origins=self.settings.dashboard_origins,
            nvidia_api_key="test-nvidia-key",
            groq_api_key="test-groq-key",
            nvidia_allowed_models=("nvidia/nemotron-3.5-lightning-30b-a3b",),
            groq_allowed_models=("openai/gpt-oss-120b",),
        )

        def handler(request):
            self.assertEqual(request.url.host, "api.groq.com")
            body = json.loads(request.content)
            self.assertEqual(body["model"], "openai/gpt-oss-120b")
            return httpx.Response(
                200,
                content=(
                    b'data: {"choices":[{"delta":{"content":"Boilerplate OK"}}]}\n\n'
                    b"data: [DONE]\n\n"
                ),
            )

        app = create_app(settings=cloud_settings, transport=httpx.MockTransport(handler))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.post(
                "/api/chat",
                headers={"Authorization": "Bearer " + cloud_settings.token},
                json={
                    "model": "auto:orchestrate",
                    "prompt": "Genera docstring",
                    "task_category": "boilerplate",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn('"model": "groq:openai/gpt-oss-120b"', response.text)
        self.assertIn('"type": "done"', response.text)

    async def test_task_category_secretos_offline_stays_local(self):
        cloud_settings = AgentSettings(
            token=self.settings.token,
            allowed_models=frozenset({"qwen3:8b-agent"}),
            dashboard_origins=self.settings.dashboard_origins,
            groq_api_key="test-groq-key",
            groq_allowed_models=("openai/gpt-oss-120b",),
        )

        def handler(request):
            self.assertEqual(request.url.host, "127.0.0.1")
            return httpx.Response(
                200,
                content=(
                    b'{"message":{"content":"Solo local"},"done":false}\n'
                    b'{"message":{"content":""},"done":true}\n'
                ),
            )

        app = create_app(settings=cloud_settings, transport=httpx.MockTransport(handler))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.post(
                "/api/chat",
                headers={"Authorization": "Bearer " + cloud_settings.token},
                json={
                    "model": "auto:orchestrate",
                    "prompt": "Revisa configuracion local",
                    "task_category": "secretos_offline",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn('"provider": "ollama"', response.text)
        self.assertIn("secretos_offline", response.text)

    async def test_rate_limit_429_stops_after_single_fallback_hop(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "telemetry.jsonl"
            cloud_settings = AgentSettings(
                token=self.settings.token,
                allowed_models=frozenset({"qwen3:8b-agent"}),
                dashboard_origins=self.settings.dashboard_origins,
                nvidia_api_key="test-nvidia-key",
                groq_api_key="test-groq-key",
                nvidia_allowed_models=("nvidia/nemotron-3.5-lightning-30b-a3b",),
                groq_allowed_models=("openai/gpt-oss-120b",),
            )
            called_hosts = []

            def handler(request):
                called_hosts.append(request.url.host)
                if request.url.host in ("api.groq.com", "integrate.api.nvidia.com"):
                    return httpx.Response(429, json={"error": {"message": "rate limit"}})
                self.fail("Must stop after 1 fallback hop without hitting local Ollama.")

            with patch.dict(os.environ, {"AGENT_TELEMETRY_LOG": str(log_path)}):
                app = create_app(settings=cloud_settings, transport=httpx.MockTransport(handler))
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
                    response = await client.post(
                        "/api/chat",
                        headers={"Authorization": "Bearer " + cloud_settings.token},
                        json={
                            "model": "auto:orchestrate",
                            "prompt": "Hola",
                        },
                    )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(called_hosts, ["api.groq.com", "integrate.api.nvidia.com"])
            self.assertIn('"type": "error"', response.text)
            record = json.loads(log_path.read_text(encoding="utf-8").strip().splitlines()[-1])
            self.assertEqual(record["calls"], 2)
            self.assertEqual(record["retries"], 1)
            self.assertEqual(record["status"], "fail")

    async def test_stack_profile_injects_minimal_context_block(self):
        def handler(request):
            body = json.loads(request.content)
            self.assertEqual(body["messages"][0]["role"], "system")
            sys_prompt = body["messages"][0]["content"]
            self.assertIn("Sin secretos hardcodeados", sys_prompt)
            self.assertIn("Python 3.11+", sys_prompt)
            return httpx.Response(
                200,
                content=(
                    b'{"message":{"content":"Listo"},"done":false}\n'
                    b'{"message":{"content":""},"done":true}\n'
                ),
            )

        client = await self.make_client(handler)
        async with client:
            response = await client.post(
                "/api/chat",
                headers={"Authorization": "Bearer " + self.settings.token},
                json={
                    "model": "qwen3:8b-8k",
                    "prompt": "Crea helper",
                    "stack": "python",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn('"type": "done"', response.text)

    async def test_project_context_line_range_reduces_payload(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            proj = root / "demo"
            proj.mkdir(parents=True)
            (proj / "notes.md").write_text(
                "LINE1\nLINE2\nLINE3\nLINE4\nLINE5\nLINE6\n",
                encoding="utf-8",
            )
            proj_settings = AgentSettings(
                token=self.settings.token,
                allowed_models=frozenset({"qwen3:8b-8k"}),
                dashboard_origins=self.settings.dashboard_origins,
                projects_root=root,
            )

            def handler(request):
                body = json.loads(request.content)
                user_msg = body["messages"][-1]["content"]
                self.assertIn("LINE2", user_msg)
                self.assertIn("LINE3", user_msg)
                self.assertNotIn("LINE1", user_msg)
                self.assertNotIn("LINE6", user_msg)
                return httpx.Response(
                    200,
                    content=(
                        b'{"message":{"content":"Rango OK"},"done":false}\n'
                        b'{"message":{"content":""},"done":true}\n'
                    ),
                )

            app = create_app(settings=proj_settings, transport=httpx.MockTransport(handler))
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
                response = await client.post(
                    "/api/chat",
                    headers={"Authorization": "Bearer " + proj_settings.token},
                    json={
                        "model": "qwen3:8b-8k",
                        "prompt": "Resume lineas",
                        "project": "demo",
                        "files": ["notes.md#L2-L3"],
                    },
                )

            self.assertEqual(response.status_code, 200)
            self.assertIn('"type": "done"', response.text)

    async def test_task_category_navegacion_and_telemetry_dimensions(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            proj = root / "web"
            proj.mkdir(parents=True)
            (proj / "page.ts").write_text("line1\nline2\nline3\n", encoding="utf-8")
            log_path = root / "telemetry.jsonl"

            cloud_settings = AgentSettings(
                token=self.settings.token,
                allowed_models=frozenset({"qwen3:8b-8k"}),
                dashboard_origins=self.settings.dashboard_origins,
                nvidia_api_key="test-nvidia-key",
                nvidia_allowed_models=("nvidia/nemotron-3.5-lightning-30b-a3b",),
                projects_root=root,
            )

            def handler(request):
                return httpx.Response(
                    200,
                    content=(
                        b'data: {"choices":[{"delta":{"content":"Nav OK"}}]}\n\n'
                        b"data: [DONE]\n\n"
                    ),
                )

            with patch.dict(os.environ, {"AGENT_TELEMETRY_LOG": str(log_path)}):
                app = create_app(settings=cloud_settings, transport=httpx.MockTransport(handler))
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
                    response = await client.post(
                        "/api/chat",
                        headers={"Authorization": "Bearer " + cloud_settings.token},
                        json={
                            "model": "auto:orchestrate",
                            "prompt": "Revisa selector",
                            "project": "web",
                            "files": ["page.ts#L1-L2"],
                            "task_category": "navegacion",
                            "stack": "nodejs",
                        },
                    )

            self.assertEqual(response.status_code, 200)
            record = json.loads(log_path.read_text(encoding="utf-8").strip().splitlines()[-1])
            self.assertEqual(record["category"], "navegacion")
            self.assertEqual(record["stack"], "nodejs")
            self.assertTrue(record["has_line_range"])

    async def test_telemetry_summary_endpoint_exposes_quota_alert(self):
        from app.telemetry import record_telemetry

        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "telemetry.jsonl"
            with patch.dict(os.environ, {"AGENT_TELEMETRY_LOG": str(log_path)}):
                record_telemetry(
                    category="boilerplate",
                    provider="groq",
                    model="groq:openai/gpt-oss-120b",
                    est_in_tokens=12,
                    est_out_tokens=20,
                    duration_ms=120,
                    status="ok",
                    quota_remaining_pct=15.0,
                    stack="python",
                    has_line_range=True,
                )
                saved = json.loads(log_path.read_text(encoding="utf-8").strip().splitlines()[-1])
                self.assertTrue(saved["quota_alert"])
                self.assertEqual(saved["stack"], "python")
                self.assertTrue(saved["has_line_range"])

                app = create_app(settings=self.settings)
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
                    unauth = await client.get("/api/telemetry/summary")
                    self.assertEqual(unauth.status_code, 401)
                    resp = await client.get(
                        "/api/telemetry/summary",
                        headers={"Authorization": "Bearer " + self.settings.token},
                    )
            self.assertEqual(resp.status_code, 200)
            payload = resp.json()
            self.assertTrue(payload["quota_alert_active"])
            self.assertTrue(payload["quota_alert"])
            self.assertEqual(payload["lowest_quota_remaining_pct"], 15.0)
            self.assertEqual(payload["quota_remaining_pct"], 15.0)
            self.assertEqual(payload["quota_alerts"], 1)
            self.assertIn("groq", payload["by_provider"])
            self.assertIn("boilerplate", payload["by_category"])


if __name__ == "__main__":
    unittest.main()
