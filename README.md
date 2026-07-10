# Companion 🤝

![Two robots sitting on a glowing terminal — an agent and its companion](assets/banner.png)

**Your AI agents are lonely. Get yours a companion — a productive one.**

Companion lets any AI agent call *another* AI — any provider, any model,
any modality — through one tiny, dependency-free Python tool. The agent
sets up the provider itself; Companion just gives it the socket to plug
into.

```
agent ──> python main.py "is this claim actually true?" ──> some other model ──> answer
```

## Why would an agent need a second AI?

- **Hallucination validation** — cross-check facts against a different model before trusting them.
- **Data generation** — batch synthetic examples through a cheap/fast model.
- **Extra checks** — a second opinion on code, plans, or classifications.
- **Multimodal reach** — text agents that can suddenly generate images, audio, or video, or read them.
- **Multilingual reach** — route to whichever model is strongest in the target language.

## How it works

Three files, on purpose:

| File | Who touches it | What it does |
|---|---|---|
| `provider.py` | the agent, once | The agent implements the provider it wants (any HTTP API or SDK) and registers it. Ships with helpers + a template — **no providers are pre-built**; every agent wires its own. |
| `config.py` | the agent, once | Points at that provider: model id, base URL, key env var, default mode. |
| `main.py` | called as a tool | `python main.py "prompt"` → result on stdout, or `--mode file` → saves image/audio/video/anything and prints the path. |

For the agent-facing docs, see [`SKILL.md`](SKILL.md) (drop it in as a
skill) and [`AGENT_GUIDE.md`](AGENT_GUIDE.md) (full contract + worked
examples for OpenAI-compatible, Anthropic, image gen, and local Ollama).

## Two modes

- **`direct`** — the result is printed straight back. Great for text; it
  deliberately fails on binary results (modality mismatch) so the agent
  gets a clear signal instead of garbage.
- **`file`** — the result (text, image, audio, video, whatever bytes came
  back) is saved under `outputs/` and the absolute path is printed, ready
  to be fetched.

## Quick start (for the human installing it)

```bash
git clone <this repo>
# then tell your agent: "read SKILL.md in the companion folder and set
# yourself up a provider" — that's it. Python 3.10+, zero dependencies.
```

API keys live in environment variables only — config files reference the
variable *name*, never the key.

## Example calls

```bash
python main.py "Fact-check: the Great Wall is visible from space."
python main.py "Describe this diagram" --attach architecture.png
python main.py "A watercolor fox" --mode file            # → outputs/2026...-a-watercolor-fox.png
python main.py "Read this aloud: hello world" --mode file --out hello.mp3
python main.py "Translate to Romanian: good morning" --extra '{"temperature": 0}'
```

## License

MIT — see [LICENSE](LICENSE).
