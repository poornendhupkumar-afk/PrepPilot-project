import base64
import shutil
import subprocess
import tempfile
import time
from flask import current_app
import requests

MAX_SOURCE_BYTES = 32 * 1024

JUDGE0_LANGUAGE_IDS = {
    "c": 50,
    "cpp": 54,
    "java": 62,
    "javascript": 63,
    "python": 71,
}

PISTON_LANGUAGE_MAP = {
    "python": ("python", "3.10.0", "main.py"),
    "cpp": ("c++", "10.2.0", "main.cpp"),
    "c": ("c", "10.2.0", "main.c"),
    "java": ("java", "15.0.2", "Main.java"),
    "javascript": ("javascript", "18.15.0", "main.js"),
}

DOCKER_IMAGES = {
    "python": ("python:3.11-alpine", "main.py", ["python", "/work/main.py"]),
    "javascript": ("node:20-alpine", "main.js", ["node", "/work/main.js"]),
    "c": ("gcc:13", "main.c", ["sh", "-c", "gcc -O2 /work/main.c -o /tmp/a.out && /tmp/a.out"]),
    "cpp": ("gcc:13", "main.cpp", ["sh", "-c", "g++ -O2 -std=c++17 /work/main.cpp -o /tmp/a.out && /tmp/a.out"]),
    "java": ("eclipse-temurin:21-jdk", "Main.java", ["sh", "-c", "javac /work/Main.java -d /tmp && java -cp /tmp Main"]),
}


def normalize_output(text: str | None) -> str:
    if not text:
        return ""
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").strip().split("\n")]
    return "\n".join(lines).strip()


def validate_submission_input(language: str, code: str) -> str | None:
    if language not in JUDGE0_LANGUAGE_IDS:
        return f"Unsupported language '{language}'. Supported: python, c, cpp, java, javascript."
    if not code or not code.strip():
        return "Source code cannot be empty."
    if len(code.encode("utf-8")) > MAX_SOURCE_BYTES:
        return "Source code exceeds the 32 KB safety limit."
    return None


def _execute_via_judge0(language: str, code: str, stdin_data: str, timeout_sec: float, memory_kb: int) -> dict:
    base_url = current_app.config.get("JUDGE0_API_URL", "")
    api_key = current_app.config.get("JUDGE0_API_KEY", "")
    api_host = current_app.config.get("JUDGE0_API_HOST", "")

    headers = {"Content-Type": "application/json"}
    if api_key:
        if api_host:
            headers["X-RapidAPI-Key"] = api_key
            headers["X-RapidAPI-Host"] = api_host
        else:
            headers["X-Auth-Token"] = api_key

    payload = {
        "language_id": JUDGE0_LANGUAGE_IDS[language],
        "source_code": base64.b64encode(code.encode("utf-8")).decode("ascii"),
        "stdin": base64.b64encode(stdin_data.encode("utf-8")).decode("ascii"),
        "cpu_time_limit": min(timeout_sec, 5.0),
        "memory_limit": memory_kb,
    }
    resp = requests.post(
        f"{base_url}/submissions?base64_encoded=true&wait=true",
        json=payload,
        headers=headers,
        timeout=max(12.0, timeout_sec + 8.0),
    )
    resp.raise_for_status()
    body = resp.json()

    def _dec(val):
        if not val:
            return ""
        try:
            return base64.b64decode(val).decode("utf-8", errors="replace")
        except Exception:
            return str(val)

    status_id = (body.get("status") or {}).get("id", 0)
    stdout = _dec(body.get("stdout"))
    stderr = _dec(body.get("stderr")) or _dec(body.get("compile_output"))
    runtime_ms = int(float(body["time"]) * 1000) if body.get("time") else None

    if status_id == 5:
        return {"ok": False, "timedOut": True, "stdout": stdout, "stderr": "Time limit exceeded", "runtimeMs": runtime_ms}
    if status_id == 6:
        return {"ok": False, "compileError": True, "stdout": stdout, "stderr": stderr or "Compilation failed", "runtimeMs": runtime_ms}
    if status_id not in (3, 4):
        return {"ok": False, "stdout": stdout, "stderr": stderr or (body.get("status") or {}).get("description", "Runtime error"), "runtimeMs": runtime_ms}
    return {"ok": True, "stdout": stdout, "stderr": stderr, "runtimeMs": runtime_ms}


def _execute_via_piston(language: str, code: str, stdin_data: str, timeout_sec: float) -> dict:
    piston_url = current_app.config.get("PISTON_API_URL", "")
    lang_name, version, filename = PISTON_LANGUAGE_MAP[language]
    t0 = time.monotonic()
    payload = {
        "language": lang_name,
        "version": version,
        "files": [{"name": filename, "content": code}],
        "stdin": stdin_data,
        "run_timeout": int(min(timeout_sec, 5.0) * 1000),
        "compile_timeout": 10000,
    }
    resp = requests.post(
        f"{piston_url}/execute",
        json=payload,
        timeout=max(12.0, timeout_sec + 8.0),
    )
    resp.raise_for_status()
    body = resp.json()
    elapsed_ms = int((time.monotonic() - t0) * 1000)

    compile_info = body.get("compile") or {}
    if compile_info.get("code", 0) != 0:
        return {
            "ok": False,
            "compileError": True,
            "stdout": compile_info.get("stdout", ""),
            "stderr": compile_info.get("stderr") or compile_info.get("output") or "Compilation error",
            "runtimeMs": elapsed_ms,
        }

    run_info = body.get("run") or {}
    exit_code = run_info.get("code", 0)
    signal = run_info.get("signal")
    if signal == "SIGKILL":
        return {
            "ok": False,
            "timedOut": True,
            "stdout": run_info.get("stdout", ""),
            "stderr": "Execution timed out or exceeded memory limit",
            "runtimeMs": elapsed_ms,
        }
    return {
        "ok": exit_code == 0,
        "stdout": run_info.get("stdout", ""),
        "stderr": run_info.get("stderr", ""),
        "runtimeMs": elapsed_ms,
    }


def _execute_via_docker(language: str, code: str, stdin_data: str, timeout_sec: float) -> dict:
    docker_bin = shutil.which("docker")
    if not docker_bin:
        raise RuntimeError("Docker CLI not available on host.")

    image, filename, inner_cmd = DOCKER_IMAGES[language]
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = f"{tmpdir}/{filename}"
        with open(src_path, "w", encoding="utf-8") as fh:
            fh.write(code)
        cmd = [
            docker_bin,
            "run",
            "--rm",
            "-i",
            "--network=none",
            "--memory=128m",
            "--cpus=0.5",
            "--pids-limit=32",
            "--read-only",
            "--tmpfs",
            "/tmp:rw,exec,size=32m",
            "-v",
            f"{tmpdir}:/work:ro",
            image,
            *inner_cmd,
        ]
        try:
            proc = subprocess.run(
                cmd,
                input=stdin_data,
                capture_output=True,
                text=True,
                timeout=timeout_sec + 4.0,
            )
            elapsed_ms = int((time.monotonic() - t0) * 1000)
            return {
                "ok": proc.returncode == 0,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
                "runtimeMs": elapsed_ms,
            }
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "timedOut": True,
                "stdout": "",
                "stderr": "Execution timed out inside container sandbox.",
                "runtimeMs": int(timeout_sec * 1000),
            }


def _select_provider() -> str:
    configured = current_app.config.get("CODE_EXECUTION_PROVIDER", "auto")
    if configured in ("judge0", "piston", "docker"):
        return configured
    if current_app.config.get("JUDGE0_API_URL"):
        return "judge0"
    if current_app.config.get("PISTON_API_URL"):
        return "piston"
    if shutil.which("docker"):
        return "docker"
    return "unconfigured"


def get_execution_engine_status() -> dict:
    provider = _select_provider()
    return {
        "provider": provider,
        "isolated": True,
        "timeoutSeconds": current_app.config.get("CODE_EXEC_TIMEOUT_SECONDS", 5.0),
        "memoryLimitMb": round(current_app.config.get("CODE_EXEC_MEMORY_KB", 131072) / 1024),
        "configured": provider != "unconfigured",
    }


def run_test_suite(
    language: str,
    code: str,
    sample_tests: list[dict],
    hidden_tests: list[dict] | None = None,
    include_hidden: bool = False,
) -> dict:
    validation_err = validate_submission_input(language, code)
    if validation_err:
        return {"status": "invalid", "message": validation_err}

    provider = _select_provider()
    if provider == "unconfigured":
        return {
            "status": "engine_unavailable",
            "provider": "unconfigured",
            "message": (
                "No isolated code execution engine is configured. For security, PrepPilot never runs "
                "student code directly on the Flask server. Configure JUDGE0_API_URL, PISTON_API_URL, "
                "or CODE_EXECUTION_PROVIDER=docker in .env."
            ),
            "sampleResults": [],
            "hiddenSummary": None,
        }

    timeout_sec = float(current_app.config.get("CODE_EXEC_TIMEOUT_SECONDS", 5.0))
    memory_kb = int(current_app.config.get("CODE_EXEC_MEMORY_KB", 131072))

    def _run_one(stdin_str: str) -> dict:
        if provider == "judge0":
            return _execute_via_judge0(language, code, stdin_str, timeout_sec, memory_kb)
        if provider == "piston":
            return _execute_via_piston(language, code, stdin_str, timeout_sec)
        return _execute_via_docker(language, code, stdin_str, timeout_sec)

    sample_results = []
    sample_passed = 0
    total_runtime = 0
    compile_error_msg = None

    try:
        for idx, tc in enumerate(sample_tests, start=1):
            outcome = _run_one(tc["input"])
            if outcome.get("runtimeMs"):
                total_runtime += int(outcome["runtimeMs"])
            actual = normalize_output(outcome.get("stdout"))
            expected = normalize_output(tc["expected"])
            passed = bool(outcome.get("ok")) and actual == expected
            if passed:
                sample_passed += 1
            sample_results.append(
                {
                    "index": idx,
                    "input": tc["input"].strip(),
                    "expected": expected,
                    "actual": actual,
                    "stderr": (outcome.get("stderr") or "").strip()[:500],
                    "passed": passed,
                    "timedOut": bool(outcome.get("timedOut")),
                    "runtimeMs": outcome.get("runtimeMs"),
                }
            )
            if outcome.get("compileError"):
                compile_error_msg = (outcome.get("stderr") or "Compilation failed").strip()[:800]
                break

        hidden_summary = None
        hidden_passed = 0
        hidden_total = len(hidden_tests or [])

        if include_hidden and hidden_tests and not compile_error_msg:
            for idx, tc in enumerate(hidden_tests, start=1):
                outcome = _run_one(tc["input"])
                if outcome.get("runtimeMs"):
                    total_runtime += int(outcome["runtimeMs"])
                actual = normalize_output(outcome.get("stdout"))
                expected = normalize_output(tc["expected"])
                if bool(outcome.get("ok")) and actual == expected:
                    hidden_passed += 1
            hidden_summary = {
                "passed": hidden_passed,
                "total": hidden_total,
                "allPassed": hidden_passed == hidden_total,
            }
        elif include_hidden:
            hidden_summary = {"passed": 0, "total": hidden_total, "allPassed": False}

    except requests.RequestException as exc:
        return {
            "status": "engine_unavailable",
            "provider": provider,
            "message": (
                f"Isolated execution service ({provider}) could not be reached right now ({exc.__class__.__name__}). "
                "Your code was not executed on the Flask host. Verify network access or configure JUDGE0_API_URL / PISTON_API_URL in .env."
            ),
            "sampleResults": [],
            "hiddenSummary": None,
        }
    except Exception as exc:
        return {
            "status": "engine_unavailable",
            "provider": provider,
            "message": f"Isolated execution service error: {exc}",
            "sampleResults": [],
            "hiddenSummary": None,
        }

    if compile_error_msg:
        overall_status = "error"
    elif include_hidden:
        overall_status = (
            "passed"
            if sample_passed == len(sample_tests) and hidden_passed == hidden_total
            else "failed"
        )
    else:
        overall_status = "passed" if sample_passed == len(sample_tests) else "failed"

    return {
        "status": overall_status,
        "provider": provider,
        "compileError": compile_error_msg,
        "samplePassed": sample_passed,
        "sampleTotal": len(sample_tests),
        "hiddenPassed": hidden_passed if include_hidden else 0,
        "hiddenTotal": hidden_total if include_hidden else 0,
        "sampleResults": sample_results,
        "hiddenSummary": hidden_summary,
        "runtimeMs": total_runtime,
    }
