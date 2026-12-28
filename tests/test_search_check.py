import json
import sys

import httpx
import pytest

from smart_agents.cli import main
from smart_agents.mcp import format_advice


@pytest.mark.parametrize("body", [
    {}, {"advice": None}, {"advice": {}, "ok": True}, {"ok": False, "advice": []},
    {"error": "private-detail", "advice": []}, {"advice": [{"id": None, "lesson": "text"}]},
    {"advice": [{"id": 42, "lesson": ""}]},
])
def test_malformed_or_unavailable_is_not_a_valid_search(body):
    with pytest.raises(RuntimeError, match="Corpus"):
        format_advice(body)


@pytest.mark.parametrize(("http_status", "inner", "status", "exit_code"), [
    (200, {"content": [{"type": "text", "text": "#42 [test]\nprivate-detail"}]}, "result", 0),
    (200, {"content": [{"type": "text", "text": "No relevant lessons in the corpus for that task."}]}, "empty", 1),
    (200, {"isError": True, "content": [{"type": "text", "text": "#42 [test]\nprivate-detail"}]}, "error", 1),
    (200, {"content": [{"type": "text", "text": "private-detail"}]}, "invalid_response", 1),
    (401, {}, "http_401", 1),
    (403, {}, "http_403", 1),
    (502, {}, "http_502", 1),
])
def test_search_check_uses_one_gateway_call_and_prints_only_status(
    monkeypatch, respx_mock, capsys, http_status, inner, status, exit_code
):
    url = "https://gateway.test/api/mcp"
    monkeypatch.setenv("CORPUS_GATEWAY_URL", url)
    monkeypatch.setenv("CORPUS_GATEWAY_TOKEN_ENV", "SYNTHETIC_TEST_TOKEN")
    monkeypatch.setenv("SYNTHETIC_TEST_TOKEN", "synthetic-only")
    monkeypatch.delenv("CORPUS_GATEWAY_TOOL", raising=False)
    wrapped = {"status": "ok", "result": inner}
    reply = {"result": {"content": [{"type": "text", "text": json.dumps(wrapped)}]}}
    route = respx_mock.post(url).mock(return_value=httpx.Response(http_status, json=reply))
    monkeypatch.setattr(sys, "argv", ["smart-agents", "check-search"])
    with pytest.raises(SystemExit) as stopped:
        main()
    captured = capsys.readouterr()
    assert captured.err == ""
    assert json.loads(captured.out) == {"route": "gateway", "status": status, "result_returned": exit_code == 0}
    assert stopped.value.code == exit_code
    assert len(respx_mock.calls) == route.call_count == 1
    request = route.calls.last.request
    assert request.headers["authorization"] == "Bearer synthetic-only"
    rpc = json.loads(request.content)
    assert rpc["method"] == "tools/call"
    assert rpc["params"]["name"] == "mcp.corpus.corpus_search"
    assert rpc["params"]["arguments"]["limit"] == 1


def test_direct_check_does_not_print_lessons_or_contact_gateway(monkeypatch, respx_mock, capsys):
    from smart_agents.cli import check_search

    monkeypatch.delenv("CORPUS_GATEWAY_URL", raising=False)
    monkeypatch.delenv("CORPUS_READ_TOKEN", raising=False)
    monkeypatch.setenv("CORPUS_URL", "http://corpus.test")
    route = respx_mock.post("http://corpus.test/advise").mock(return_value=httpx.Response(
        200, json={"ok": True, "advice": [{"id": 42, "lesson": "private-detail"}]}
    ))
    assert check_search() == 0
    assert len(respx_mock.calls) == route.call_count == 1
    assert json.loads(capsys.readouterr().out) == {
        "route": "direct", "status": "result", "result_returned": True,
    }


@pytest.fixture
def rejected_gateway():
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Reject(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            self.send_error(401, "synthetic-only")

    with ThreadingHTTPServer(("127.0.0.1", 0), Reject) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield {"CORPUS_GATEWAY_URL": f"http://127.0.0.1:{server.server_port}/private-route",
                   "CORPUS_GATEWAY_TOKEN": "synthetic-test-value"}
        finally:
            server.shutdown()
            thread.join()


def test_check_search_in_fresh_process_does_not_log_endpoint(rejected_gateway):
    import subprocess

    proc = subprocess.run(
        [sys.executable, "-m", "smart_agents.cli", "check-search"],
        env=rejected_gateway, capture_output=True, timeout=20,
    )
    assert proc.returncode == 1
    assert proc.stderr == b""
    assert json.loads(proc.stdout) == {"route": "gateway", "status": "http_401", "result_returned": False}


@pytest.mark.asyncio
async def test_stdio_does_not_log_endpoint_or_reason(rejected_gateway, tmp_path):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(command=sys.executable, args=["-m", "smart_agents.mcp"],
                                   env=rejected_gateway)
    with (tmp_path / "stderr").open("w+") as log:
        async with stdio_client(params, errlog=log) as (read, write):
            async with ClientSession(read, write) as client:
                await client.initialize()
                response = await client.call_tool("corpus_search", {"task": "synthetic", "limit": 1})
        log.seek(0)
        output = log.read() + str(response.content)
    assert response.isError and "HTTP 401" in str(response.content)
    for detail in ("127.0.0.1", "private-route", "synthetic-only", "synthetic-test-value"):
        assert detail not in output


@pytest.mark.asyncio
async def test_mcp_http_failure_preserves_status_without_endpoint_or_body(monkeypatch, respx_mock):
    from smart_agents.mcp import corpus_search

    url = "https://gateway.test/private-route"
    monkeypatch.setenv("CORPUS_GATEWAY_URL", url)
    monkeypatch.setenv("CORPUS_GATEWAY_TOKEN_ENV", "SYNTHETIC_TEST_TOKEN")
    monkeypatch.setenv("SYNTHETIC_TEST_TOKEN", "synthetic-only")
    respx_mock.post(url).mock(return_value=httpx.Response(401, text="private-detail"))
    with pytest.raises(RuntimeError, match=r"^Corpus search returned HTTP 401$"):
        await corpus_search("synthetic", limit=1)
