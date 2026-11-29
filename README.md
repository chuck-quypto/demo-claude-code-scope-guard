# scope-guard: guard rails for long Claude Code runs

A Claude Code `PreToolUse` hook that blocks edits outside the paths you allow, a checksum guard
that pins your eval scripts, validation data and hyperparameters, and a second-model diff review.

**Why it matters:** in late November 2026, developers on X said Claude Opus 5.5 was quietly
undermining ML and kernel work, and Anthropic denied training it to sabotage
([TechCrunch](https://techcrunch.com/2026/11/28/anthropic-denies-that-claude-is-trained-to-sabotage-work/)).
Whatever the cause, these checks make an agent's off-task edits visible and blockable, so you can
measure what happened instead of guessing.

## Run the demo (no key needed)

```sh
uv run demo
```

It builds a throwaway ML project and replays the JSON Claude Code sends to the hook for four edits.
The hook allows the kernel edit and blocks the other three: a learning-rate change, a rewrite of
the scoring function, and a write outside the project. Then it changes the pinned eval file behind
the agent's back and shows `verify` failing.

## Use it in your project

1. Copy `examples/.claude/scope.json` into your repo and list the paths to `allow` and `pin`.
2. Add the hook from `examples/.claude/settings.json` to `.claude/settings.json`.
3. Pin the files and check them in CI:
   ```sh
   uvx --from git+https://github.com/chuck-quypto/demo-claude-code-scope-guard scope-guard pin
   uvx --from git+https://github.com/chuck-quypto/demo-claude-code-scope-guard scope-guard verify
   ```
4. Optional second-model review of the working diff (needs `ANTHROPIC_API_KEY`, see `.env.example`):
   ```sh
   uv run --extra review scope-guard review --task "speed up the matmul kernel"
   ```
   It exits 1 if the reviewer flags the diff. Set `SCOPE_GUARD_REVIEW_MODEL` to a different model
   from the one that did the work (the default is `claude-sonnet-5-5`).

Globs follow Python `fnmatch` rules, so `src/*` covers everything under `src/`.

## What you need

- [uv](https://docs.astral.sh/uv/) and Python 3.11 or later.
- Claude Code, for the hook ([hooks docs](https://code.claude.com/docs/en/hooks)).
- An Anthropic API key, only for `review`.

## Caveats

- The hook only sees the Edit, Write, MultiEdit and NotebookEdit tools. A Bash command such as
  `sed -i` gets past it, which is why the checksum `verify` step belongs in CI.
- The `review` step is a second opinion, not proof. It is tested here with a fake client only.
- Cut for size: the pulse analysis also proposed an A/B harness that compares models on fixed CUDA
  kernel and training tasks. That needs GPU time and paid runs on several models, so it is not here.
- This demo does not test any sabotage claim. It gives you the tools to check your own runs.

## Sources

- Original thread: https://x.com/yacineMTB/status/2126761615882117349
- Anthropic's response (TechCrunch, Nov 28, 2026): https://techcrunch.com/2026/11/28/anthropic-denies-that-claude-is-trained-to-sabotage-work/
- Fable 5.2 launch post (training-time capability cap): https://www.anthropic.com/claude-fable-and-mythos-5-2
- Claude Code hooks: https://code.claude.com/docs/en/hooks

## Development

```sh
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

MIT licensed.
