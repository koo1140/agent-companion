# Companion — Agent Guide

This is the reference documentation for AI agents operating Companion.
Read this when setting up a provider or when a call fails.

## How the pieces fit

```
you (an agent)
  └─ edits   provider.py   ← implement + @register your provider
  └─ edits   config.py     ← point it at that provider, model, key env var
  └─ runs    main.py       ← the tool: prompt in → result (or file path) out
```

`main.py` never talks to a network itself. It merges `config.py` with CLI
flags, validates attachments, calls your provider function, then either
prints the result (`direct`) or writes it under `outputs/` and prints the
absolute path (`file`).

## The provider contract

```python
@register("myprovider")
def myprovider(prompt: str, cfg: dict, attachments: list[str]) -> Result:
    ...
```

- `prompt` — the caller's instruction, verbatim.
- `cfg` — the merged config dict: `model`, `base_url`, `api_key_env`,
  `timeout`, and `extra` (free-form dict for anything provider-specific:
  temperature, voice, image size, system prompt...).
- `attachments` — local file paths passed via `--attach`. You decide how
  to deliver them (base64 inline, multipart upload, ignore with an error
  if unsupported). `encode_file_b64(path)` gives `(b64_string, mime)`.

Return one of:

```python
Result(text="the answer")                    # text of any kind (incl. JSON)
Result(data=raw_bytes, mime="image/png")     # binary; ext inferred from mime
Result(data=raw_bytes, ext=".mp4")           # binary; explicit extension
```

Raise `ProviderError("what went wrong and how to fix it")` for anything
actionable — bad key, unsupported modality, over-limit prompt. main.py
prints it to stderr and exits 1.

## Stdlib helpers available in provider.py

| Helper | Purpose |
|---|---|
| `api_key(cfg)` | Read the key from the env var named in `cfg["api_key_env"]`; raises a clear error if unset. Pass `required=False` for keyless endpoints. |
| `http_json(url, payload, headers=, timeout=)` | POST JSON, get parsed JSON back. HTTP errors raise `ProviderError` including the response body. |
| `http_bytes(url, payload=, headers=, timeout=, method=)` | Same, but returns raw bytes — for endpoints that respond with media, or for GET (`payload=None, method="GET"`). |
| `encode_file_b64(path)` | `(base64_str, mime_type)` for attachments. |

These exist so a provider needs **zero pip installs**. If an SDK is
already available in the environment, importing it inside your provider
function is fine too.

## Worked examples

### OpenAI-compatible chat (covers many hosts: OpenAI, Groq, Together, OpenRouter, Ollama, vLLM...)

```python
@register("oai-chat")
def oai_chat(prompt, cfg, attachments):
    content = [{"type": "text", "text": prompt}]
    for path in attachments:
        b64, mime = encode_file_b64(path)
        content.append({"type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{b64}"}})
    resp = http_json(
        cfg["base_url"].rstrip("/") + "/chat/completions",
        {"model": cfg["model"],
         "messages": [{"role": "user", "content": content}],
         **{k: v for k, v in cfg["extra"].items() if k != "system"}},
        headers={"Authorization": f"Bearer {api_key(cfg)}"},
        timeout=cfg["timeout"],
    )
    return Result(text=resp["choices"][0]["message"]["content"])
```

### Anthropic Messages (text + vision)

```python
@register("anthropic")
def anthropic(prompt, cfg, attachments):
    content = [{"type": "text", "text": prompt}]
    for path in attachments:
        b64, mime = encode_file_b64(path)
        content.insert(0, {"type": "image", "source":
                           {"type": "base64", "media_type": mime, "data": b64}})
    resp = http_json(
        "https://api.anthropic.com/v1/messages",
        {"model": cfg["model"], "max_tokens": 4096,
         "messages": [{"role": "user", "content": content}]},
        headers={"x-api-key": api_key(cfg), "anthropic-version": "2023-06-01"},
        timeout=cfg["timeout"],
    )
    return Result(text="".join(b.get("text", "") for b in resp["content"]))
```

### Image generation (binary result → use `--mode file`)

```python
@register("oai-image")
def oai_image(prompt, cfg, attachments):
    import base64
    resp = http_json(
        cfg["base_url"].rstrip("/") + "/images/generations",
        {"model": cfg["model"], "prompt": prompt, **cfg["extra"]},
        headers={"Authorization": f"Bearer {api_key(cfg)}"},
        timeout=cfg["timeout"],
    )
    d = resp["data"][0]
    if "b64_json" in d:
        return Result(data=base64.b64decode(d["b64_json"]), mime="image/png")
    return Result(data=http_bytes(d["url"], payload=None, method="GET",
                                  timeout=cfg["timeout"]), mime="image/png")
```

### Keyless local endpoint (e.g. Ollama's native API)

```python
@register("ollama")
def ollama(prompt, cfg, attachments):
    resp = http_json(
        cfg["base_url"].rstrip("/") + "/api/generate",
        {"model": cfg["model"], "prompt": prompt, "stream": False},
        timeout=cfg["timeout"],
    )
    return Result(text=resp["response"])
```

You can register several providers side by side and switch per-call with
`--provider name`.

## Modes, precisely

| | `direct` | `file` |
|---|---|---|
| Text result | printed to stdout | saved as `.txt` (or ext from mime), path printed |
| Binary result | **fails** with a modality-mismatch error | saved with inferred extension, path printed |
| Best for | chat, checks, translation, JSON output | image / audio / video / large text artifacts |

File naming in `file` mode: `outputs/<timestamp>-<prompt-slug><ext>`, or
exactly what you pass with `--out`.

## Error handling policy for callers

- Exit 0 → stdout is the answer (or the file path). Nothing else is printed.
- Exit 1 → stderr explains the problem. Common cases:
  - `API key missing` → export the env var named in config.py.
  - `No provider named ...` → the registered name and config.py disagree.
  - `HTTP 4xx/5xx` → the body is included; fix the request in provider.py.
  - `modality mismatch` → rerun with `--mode file`.
- Do not paste API keys into config.py or provider.py; only env var names.
