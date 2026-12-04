"""Model backends. All take a prompt string and return the model's text.

Backends:
  opencode:<provider/model>   uses the local `opencode` CLI (keys stay in opencode's own store)
  anthropic:<model>           Anthropic Messages API, key from ANTHROPIC_API_KEY
  openai:<model>              any OpenAI-compatible endpoint: OPENAI_API_KEY, OPENAI_BASE_URL

Every call is logged (prompt, response, timing) to the run's llm-log directory, so
the generation is inspectable afterwards.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import threading
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
_LOG_LOCK = threading.Lock()


class LLMError(RuntimeError):
    pass


@dataclass
class LLM:
    spec: str  # e.g. "opencode:anthropic/claude-sonnet-5-5"
    log_dir: Path | None = None
    timeout: int = 900
    retries: int = 2
    _n: int = 0

    @property
    def backend(self) -> str:
        return self.spec.split(":", 1)[0]

    @property
    def model(self) -> str:
        return self.spec.split(":", 1)[1]

    def __call__(self, prompt: str, purpose: str = "call") -> str:
        last = None
        for attempt in range(self.retries + 1):
            t0 = time.time()
            try:
                text = getattr(self, f"_{self.backend}")(prompt)
                if not text.strip():
                    raise LLMError("empty response")
                self._log(purpose, prompt, text, time.time() - t0, None)
                return text
            except (LLMError, subprocess.TimeoutExpired, OSError) as e:  # noqa: PERF203
                last = e
                self._log(purpose, prompt, "", time.time() - t0, repr(e))
                time.sleep(3 * (attempt + 1))
        raise LLMError(f"{self.spec} failed after retries: {last!r}")

    # --- backends ----------------------------------------------------------------

    def _opencode(self, prompt: str) -> str:
        # Own process group: `opencode run` starts helper processes that keep the output pipes
        # open, so killing only the parent (what subprocess.run does on timeout) leaves the call
        # hanging. One such call ran for two hours past its timeout before this change.
        proc = subprocess.Popen(
            ["opencode", "run", "--agent", "factory-writer", "-m", self.model,
             "--format", "json", prompt],
            cwd=REPO_ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            stdin=subprocess.DEVNULL, start_new_session=True)
        try:
            stdout, stderr = proc.communicate(timeout=self.timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            try:
                proc.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            raise
        parts = []
        for line in stdout.splitlines():
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "text":
                parts.append(ev.get("part", {}).get("text", ""))
            if ev.get("type") == "error":
                raise LLMError(str(ev)[:500])
        if proc.returncode != 0 and not parts:
            raise LLMError(stderr[-800:])
        return "".join(parts)

    def _anthropic(self, prompt: str) -> str:
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise LLMError("ANTHROPIC_API_KEY is not set")
        body = {"model": self.model, "max_tokens": 32000,
                "messages": [{"role": "user", "content": prompt}]}
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(),
            headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            data = json.loads(r.read())
        return "".join(b.get("text", "") for b in data.get("content", []))

    def _openai(self, prompt: str) -> str:
        key = os.environ.get("OPENAI_API_KEY")
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        if not key:
            raise LLMError("OPENAI_API_KEY is not set")
        body = {"model": self.model, "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.4}
        req = urllib.request.Request(
            f"{base}/chat/completions", data=json.dumps(body).encode(),
            headers={"authorization": f"Bearer {key}", "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            data = json.loads(r.read())
        return data["choices"][0]["message"]["content"]

    # --- logging -----------------------------------------------------------------

    def _log(self, purpose: str, prompt: str, text: str, secs: float, err: str | None) -> None:
        if not self.log_dir:
            return
        self.log_dir.mkdir(parents=True, exist_ok=True)
        with _LOG_LOCK:
            self._n += 1
            n = self._n
        rec = {"n": n, "purpose": purpose, "model": self.spec, "seconds": round(secs, 1),
               "error": err, "prompt_chars": len(prompt), "response_chars": len(text)}
        stem = f"{n:03d}-{purpose}-{self.model.split('/')[-1]}"
        (self.log_dir / f"{stem}.json").write_text(json.dumps(rec, indent=1))
        (self.log_dir / f"{stem}.prompt.md").write_text(prompt)
        (self.log_dir / f"{stem}.response.md").write_text(text)


def extract_tag(text: str, tag: str) -> str | None:
    """Content of the last <tag>...</tag> block in a response."""
    start = text.rfind(f"<{tag}>")
    end = text.rfind(f"</{tag}>")
    if start == -1 or end == -1 or end < start:
        return None
    return text[start + len(tag) + 2:end].strip("\n")


def extract_json(text: str):
    """Parse JSON from a response, tolerating code fences and surrounding prose."""
    t = text.strip()
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    if "```" in t:
        chunks = t.split("```")
        for c in chunks[1::2]:
            c = c.split("\n", 1)[1] if c.split("\n", 1)[0].strip().isalpha() else c
            try:
                return json.loads(c)
            except json.JSONDecodeError:
                continue
    # Try whichever container opens first, so an object holding a list is not
    # mistaken for that inner list.
    pairs = sorted((("[", "]"), ("{", "}")),
                   key=lambda p: t.find(p[0]) if t.find(p[0]) != -1 else len(t))
    for opener, closer in pairs:
        s, e = t.find(opener), t.rfind(closer)
        if s != -1 and e > s:
            try:
                return json.loads(t[s:e + 1])
            except json.JSONDecodeError:
                continue
    raise LLMError(f"no JSON found in response: {t[:300]!r}")
