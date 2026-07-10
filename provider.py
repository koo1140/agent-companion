"""Provider implementations — YOU (the agent) write yours here.

Companion ships with no working provider on purpose. Every agent wires up
the provider it actually needs: any HTTP API, any SDK, any local server,
any modality (text, image, audio, video, embeddings, ...).

The contract is small:

1. Write a function that takes (prompt, cfg, attachments) and returns a
   Result. `cfg` is the merged dict from config.py (plus CLI overrides);
   `attachments` is a list of local file paths the caller passed with
   --attach (encode/upload them however your API wants).

2. Register it with @register("your-name") and set "provider" in
   config.py to that name.

Return values:
    Result(text="...")                          -> a text result
    Result(data=b"...", ext=".png")             -> a binary result
    Result(data=b"...", mime="audio/mpeg")      -> ext inferred from mime

Raise ProviderError("clear message") for anything the caller should fix
(bad key, unsupported modality, quota). Stdlib helpers below cover plain
HTTP JSON APIs; feel free to import an SDK instead if one is installed.
"""

import base64
import json
import mimetypes
import os
import urllib.error
import urllib.request
from dataclasses import dataclass, field


class ProviderError(Exception):
    """Raise with a human/agent-readable message. main.py prints it and exits 1."""


@dataclass
class Result:
    text: str | None = None
    data: bytes | None = None
    mime: str | None = None
    ext: str | None = None
    meta: dict = field(default_factory=dict)  # anything extra worth logging

    def extension(self) -> str:
        if self.ext:
            return self.ext if self.ext.startswith(".") else "." + self.ext
        if self.mime:
            guessed = mimetypes.guess_extension(self.mime.split(";")[0].strip())
            if guessed:
                return guessed
        return ".txt" if self.text is not None else ".bin"


PROVIDERS: dict[str, callable] = {}


def register(name: str):
    def wrap(fn):
        PROVIDERS[name] = fn
        return fn
    return wrap


def get(name: str):
    if name not in PROVIDERS:
        known = ", ".join(sorted(PROVIDERS)) or "(none registered)"
        raise ProviderError(
            f"No provider named '{name}'. Registered: {known}. "
            f"Implement one in provider.py and set config.py accordingly."
        )
    return PROVIDERS[name]


# --------------------------------------------------------------------------
# Helpers (stdlib-only, so Companion runs with zero dependencies)
# --------------------------------------------------------------------------

def api_key(cfg: dict, required: bool = True) -> str:
    """Read the API key from the env var named in cfg['api_key_env']."""
    env = cfg.get("api_key_env") or ""
    key = os.environ.get(env, "") if env else ""
    if required and not key:
        raise ProviderError(
            f"API key missing: set the environment variable "
            f"'{env or '(api_key_env not configured)'}' or set api_key_env in config.py."
        )
    return key


def http_json(url: str, payload: dict, headers: dict | None = None,
              timeout: int = 120, method: str = "POST") -> dict:
    """POST (or other method) JSON, return parsed JSON response."""
    body = http_bytes(url, payload, headers, timeout, method)
    try:
        return json.loads(body)
    except json.JSONDecodeError as e:
        raise ProviderError(f"Non-JSON response from {url}: {body[:300]!r}") from e


def http_bytes(url: str, payload: dict | None = None, headers: dict | None = None,
               timeout: int = 120, method: str = "POST") -> bytes:
    """HTTP request returning raw bytes (for image/audio/video endpoints)."""
    data = None
    hdrs = {"Content-Type": "application/json", **(headers or {})}
    if payload is not None:
        data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        detail = e.read()[:1000].decode(errors="replace")
        raise ProviderError(f"HTTP {e.code} from {url}: {detail}") from e
    except urllib.error.URLError as e:
        raise ProviderError(f"Cannot reach {url}: {e.reason}") from e


def encode_file_b64(path: str) -> tuple[str, str]:
    """Return (base64_string, mime_type) for an attachment path."""
    mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode(), mime


# --------------------------------------------------------------------------
# TEMPLATE — replace this with your real provider, keep the shape.
# --------------------------------------------------------------------------

@register("template")
def template_provider(prompt: str, cfg: dict, attachments: list[str]) -> Result:
    """Skeleton showing the shape of a provider. It intentionally fails.

    A typical text-chat implementation looks like:

        resp = http_json(
            cfg["base_url"].rstrip("/") + "/v1/chat/completions",
            {
                "model": cfg["model"],
                "messages": [{"role": "user", "content": prompt}],
                **cfg.get("extra", {}),
            },
            headers={"Authorization": f"Bearer {api_key(cfg)}"},
            timeout=cfg["timeout"],
        )
        return Result(text=resp["choices"][0]["message"]["content"])

    An image-generation implementation returns bytes instead:

        return Result(data=png_bytes, mime="image/png")

    Attachments (vision, audio-in, ...): use encode_file_b64(path) and place
    the result wherever your API expects it.
    """
    raise ProviderError(
        "The 'template' provider is a stub. Open provider.py, implement a "
        "provider for the API you want (see the docstring for the shape), "
        "register it with @register('name'), and set 'provider' in config.py."
    )
