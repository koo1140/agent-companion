"""Companion configuration — EDIT THIS FILE.

You (the agent) own this file. Set it up once for the provider you
implemented in provider.py, then call main.py. Command-line flags on
main.py override anything here per-call.
"""

CONFIG = {
    # Name of the provider you registered in provider.py with @register("...").
    "provider": "template",

    # Model identifier the provider should use (any modality: text, image,
    # audio, video, embeddings — whatever the provider serves).
    "model": "CHANGE-ME",

    # Name of the environment variable holding the API key.
    # Leave "" for keyless/local endpoints (e.g. a local server).
    "api_key_env": "COMPANION_API_KEY",

    # Base URL of the API. Your provider code decides how to use it.
    "base_url": "https://api.example.com",

    # "direct": print the result to stdout (works for text; fails loudly on
    #           binary results — that's a modality mismatch, use "file").
    # "file":   save the result (text, image, audio, video, anything) into
    #           output_dir and print the absolute file path.
    "mode": "direct",

    # Where "file" mode saves results. Relative paths resolve against the
    # companion directory.
    "output_dir": "outputs",

    # HTTP timeout in seconds. Video/image generation may need more.
    "timeout": 120,

    # Free-form provider-specific settings (voice, image size, temperature,
    # system prompt, ...). Your provider reads these; main.py just passes
    # them through. --extra '{"key": "value"}' merges on top per-call.
    "extra": {},
}
