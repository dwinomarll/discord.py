# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

`discord.py` is an async Python wrapper for the Discord API (`import discord`). It targets Python 3.8+, ships its own type stubs (`py.typed`), and is published to PyPI. The public API surface is re-exported from `discord/__init__.py`.

## Common commands

Install for development (editable, with all optional extras):

```sh
pip install -e .[voice,speed,test,docs]
```

Run the test suite (matches CI):

```sh
PYTHONPATH="$(pwd)" pytest -vs --cov=discord --cov-report term-missing:skip-covered
```

Run a single test file or a single test:

```sh
PYTHONPATH="$(pwd)" pytest tests/test_colour.py
PYTHONPATH="$(pwd)" pytest tests/test_ext_tasks.py::TestName
```

Lint (must pass before PRs — both are enforced in CI in `.github/workflows/lint.yml`):

```sh
pyright                  # CI pins version 1.1.351; python target 3.8
black --check discord examples
```

Build the docs (Sphinx, built from `docs/`):

```sh
cd docs
sphinx-build -b html -j auto -a -n -T -W --keep-going . _build/html
```

Build sdist/wheel:

```sh
python ./setup.py sdist bdist_wheel
```

`pytest` is configured with `asyncio_mode = "strict"` in `pyproject.toml`, so async tests must be explicitly marked `@pytest.mark.asyncio`.

## Code style

- PEP 8 with a **125-char line limit** (enforced by `black` config in `pyproject.toml`, `skip-string-normalization = true` — do not convert `'` to `"`).
- `isort` uses the `black` profile with the same 125-char limit.
- Type-checked with `pyright` in `basic` mode targeting Python 3.8; `reportUnusedImport` is an error. Keep `from __future__ import annotations` at the top of new modules (the codebase relies on deferred evaluation of annotations).
- Commit messages: present tense, ≤72 char lines, use `#123` for issue refs. Commits that touch `discord/ext/commands/` must be prefixed with `[commands]` (see `.github/CONTRIBUTING.md`).

## Architecture

The library is structured around a single-process event loop that drives a WebSocket (the gateway) and an HTTP client, with a central state cache that materializes Discord objects and dispatches events to user code.

**Core runtime layer** (`discord/`):
- `client.py` — `Client` / `AutoShardedClient`. The user-facing entry point; owns the event loop lifecycle, connects the gateway, and exposes `run()`, `start()`, `login()`, `event`/`wait_for`, etc.
- `gateway.py` — `DiscordWebSocket` / `DiscordVoiceWebSocket`. Low-level gateway (ws) implementation including IDENTIFY/RESUME, heartbeating, and zlib decompression.
- `http.py` — `HTTPClient`. All REST calls, rate-limit buckets, and routing via a `Route` helper. This is the only place that talks to `discord.com/api`.
- `state.py` — `ConnectionState`. The in-memory cache and event dispatcher. Every gateway event lands in a `parse_<EVENT_NAME>` method here, which updates caches and fires `client.dispatch(...)`. When adding support for a new gateway event, add the `parse_*` method on `ConnectionState` and add a matching `on_*` event to the public `Client` docs.
- `shard.py` — sharded variant of the client and shard lifecycle management.
- Model modules (`guild.py`, `member.py`, `message.py`, `channel.py`, `user.py`, `role.py`, `emoji.py`, `sticker.py`, `threads.py`, `voice_state.py`, ...) — each defines the user-facing class plus `_update`/`_from_data` helpers that `ConnectionState` calls. Most use `__slots__`; follow that convention.
- `abc.py` — Protocols/ABCs like `Messageable`, `GuildChannel`, `Snowflake`. Shared behavior (e.g. `send`, `history`) lives here, not in each concrete channel class.
- `raw_models.py` — "raw" event payload dataclasses used when the relevant object isn't cached (e.g. `RawMessageDeleteEvent`).
- `enums.py`, `flags.py`, `permissions.py` — custom enum and bit-flag infrastructure; prefer the existing helpers over `enum.Enum` directly.
- `utils.py` — helpers (`get`, `find`, `snowflake_time`, `MISSING`, `cached_property`, etc.). `MISSING` is the project-wide sentinel for "no value provided" in kwargs; do not use `None` as a sentinel where `None` is a valid value.
- `voice_client.py`, `player.py`, `opus.py`, `oggparse.py`, `bin/` — voice support (requires PyNaCl and native libopus).

**Typed payloads** (`discord/types/`):
- One module per Discord resource. Every file is `TypedDict`s mirroring the raw JSON Discord sends/receives.
- These are internal-only — they describe wire formats, not the public API. `ConnectionState` and `HTTPClient` pass these dicts around; model classes consume them in `_from_data` and hand users the high-level object.
- When Discord adds a field, update the `TypedDict` here first, then surface it on the public model.

**Interactions and components**:
- `discord/app_commands/` — slash commands, context menus, autocomplete, transformers, the `CommandTree`, install contexts, and permission checks. This is the modern interaction system; `tree.py` owns sync and dispatch, `commands.py` defines `Command`/`Group`, `transformers.py` handles argument conversion.
- `discord/ui/` — `View`, `Modal`, and component items (`Button`, `Select`, `TextInput`, dynamic items). Components are attached to messages/modals and handled via `ConnectionState`'s interaction dispatch.
- `interactions.py` — the `Interaction` object that's passed to both app command callbacks and UI item callbacks.

**Webhook layer** (`discord/webhook/`):
- `async_.py` is the primary (async) implementation built on `aiohttp`.
- `sync.py` is a blocking variant built on `urllib`/`requests`-style flow, intentionally independent so it can be used outside an event loop. Keep the two in sync when making changes to webhook features.

**Extensions** (`discord/ext/`):
- `commands/` — the classic prefix-command framework (`Bot`, `Cog`, `Context`, converters, `HelpCommand`, checks, cooldowns). `hybrid.py` bridges prefix commands to app commands. Treat this as a separate-but-tightly-coupled package; its public API is versioned alongside core but commits touching it use the `[commands]` prefix.
- `tasks/` — `@tasks.loop` scheduling helper.

**Docs** (`docs/`): Sphinx source. `api.rst` is the core API reference; `ext/commands/` and `ext/tasks/` mirror the extensions; `interactions/` covers app commands and UI. Public API additions must be documented here — the CI doc build runs with `-W` (warnings as errors). `whats_new.rst` is the changelog.

**Tests** (`tests/`): pytest. Tests are grouped by subsystem (`test_app_commands_*`, `test_ext_*`, `test_ui_*`, `test_utils.py`, `test_colour.py`, `test_files.py`). No test infra beyond stock `pytest` + `pytest-asyncio` + `pytest-mock`.

## Version guarantees (important when changing public behavior)

Per `docs/version_guarantees.rst`, the public API is defined as *only* what is documented in `docs/`. Underscore-prefixed attributes, anything in `discord/types/`, the HTTP/gateway internals, and the `ConnectionState` cache are **not** public API and may change in any release. Changes that would be breaking for documented symbols (renames, default changes, removed/renamed event parameters) require a major version bump — prefer additive changes, deprecation aliases, or new kwargs defaulting to `MISSING`.

## Branch

Development for this session happens on `claude/add-claude-documentation-lZ4MV`. Push there, not to `master`.
