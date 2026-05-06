import os
import json
import time
import requests
from crewai.tools import tool

LOCAL_API_URL = os.getenv("VERUM_API_LOCAL_URL", "http://localhost:8080")
STAGING_API_URL = os.getenv("VERUM_API_STAGING_URL", "")
API_KEY = os.getenv("VERUM_API_KEY", "")


@tool("http_probe")
def http_probe(path: str, method: str, body_json: str = "", extra_headers_json: str = "") -> str:
    """
    Send an HTTP request to the local VerumApi (http://localhost:8080) for security testing.
    Use this to probe endpoints with normal, malformed, or adversarial inputs.

    path: endpoint path, e.g. '/vouch/challenge' or '/v1/keys'
    method: GET, POST, PUT, or DELETE
    body_json: JSON string request body (optional, pass "" to omit)
    extra_headers_json: JSON string of additional headers, e.g. '{"X-Custom": "val"}' (optional)

    Returns the status code, response headers, and body.
    """
    url = f"{LOCAL_API_URL}{path}"
    headers: dict = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    if extra_headers_json:
        try:
            headers.update(json.loads(extra_headers_json))
        except json.JSONDecodeError:
            return "extra_headers_json is not valid JSON."

    body = None
    if body_json:
        try:
            body = json.loads(body_json)
        except json.JSONDecodeError:
            return "body_json is not valid JSON."

    try:
        resp = requests.request(method, url, json=body, headers=headers, timeout=10)
        return (
            f"→ {method} {url}\n"
            f"Status: {resp.status_code}\n"
            f"Body: {resp.text[:800]}"
        )
    except requests.exceptions.ConnectionError:
        return (
            f"Connection refused at {url}. "
            f"Start VerumApi with: cd /home/quoth/verum/VerumApi && npm run dev"
        )
    except Exception as e:
        return f"Request error: {e}"


@tool("latency_test")
def latency_test(path: str, iterations: int = 20, use_staging: bool = False) -> str:
    """
    Measure endpoint latency by sending N sequential GET requests.

    path: endpoint path, e.g. '/health'
    iterations: number of requests (default 20, max 100)
    use_staging: if True, use VERUM_API_STAGING_URL instead of localhost

    Returns min/avg/max latency in ms and the error count.
    """
    iterations = min(iterations, 100)
    base = STAGING_API_URL if use_staging and STAGING_API_URL else LOCAL_API_URL
    url = f"{base}{path}"
    headers: dict = {}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"

    latencies: list[float] = []
    errors = 0

    for _ in range(iterations):
        try:
            start = time.perf_counter()
            resp = requests.get(url, headers=headers, timeout=5)
            elapsed = (time.perf_counter() - start) * 1000
            latencies.append(elapsed)
            if resp.status_code >= 500:
                errors += 1
        except Exception:
            errors += 1

    if not latencies:
        return f"All {iterations} requests failed. Is the server reachable at {url}?"

    avg = sum(latencies) / len(latencies)
    target = "PASS" if avg < 100 else "FAIL"
    return (
        f"Latency: {url} ({iterations} requests)\n"
        f"  Min: {min(latencies):.1f}ms\n"
        f"  Avg: {avg:.1f}ms  [{target} — target <100ms]\n"
        f"  Max: {max(latencies):.1f}ms\n"
        f"  Errors: {errors}"
    )
