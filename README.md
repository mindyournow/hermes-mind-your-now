# Hermes Mind Your Now

`hermes-mind-your-now` gives [Hermes](https://github.com/NousResearch/hermes-agent) agents access to Mind Your Now (MYN): tasks, debriefs, calendars, habits, lists, search, timers, Kaia memories, household data, projects, planning, YNAB, and A2A pairing.

It targets Hermes 0.18+ on Python 3.11–3.13 and uses the existing MYN REST API with an `AGENT_FULL` API key. No MYN backend changes are required.

## Hermes vs. OpenClaw

| | Hermes plugin | OpenClaw plugin |
|---|---|---|
| Package | `hermes-mind-your-now` | `@mind-your-now/myn` |
| Runtime | Python 3.11–3.13 | Node.js 20+ / TypeScript |
| Plugin registration | `hermes_agent.plugins` entry point or directory drop | OpenClaw extension manifest |
| Memory injection | `pre_llm_call`, inserted into the user message | `before_prompt_build`, inserted into prompt context |
| Tool names | The same 14 `myn_*` names | The same 14 `myn_*` names |

The matching names and action vocabulary let prompts and examples move between Hermes and OpenClaw without translation.

## Install

### From PyPI

```bash
python -m pip install hermes-mind-your-now
hermes plugins enable mind-your-now
hermes plugins list --json
```

### Directory drop

Copy `plugin.yaml` and the **contents** of `src/mind_your_now/` into one directory:

```bash
mkdir -p ~/.hermes/plugins/mind-your-now
cp -r src/mind_your_now/. plugin.yaml ~/.hermes/plugins/mind-your-now/
```

Hermes imports that directory as a package, which works because the plugin uses relative imports (0.3.2+). Then enable `mind-your-now` in Hermes. Directory-drop installs do **not** install dependencies: the general Hermes plugin loader ignores a `pip_dependencies` manifest key. `httpx` must already be importable in the Hermes environment. A stock Hermes installation already includes it; custom environments must install it separately.

## Configuration

Create an MYN API key in **Settings → API Keys** with scope `AGENT_FULL`, then set it as an environment variable:

```bash
export MYN_API_KEY='myn_...'
export MYN_BASE_URL='https://api.mindyournow.com' # optional
export MYN_AGENT_NAME='Hermes/hermes-eltmon'       # optional
export MYN_CHANNEL='telegram:eltmon'               # optional
```

You can also use `~/.hermes/mind-your-now.json`:

```json
{
  "api_key": "myn_...",
  "base_url": "https://api.mindyournow.com",
  "agent_name": "Hermes/hermes-eltmon",
  "channel": "telegram:eltmon"
}
```

Precedence, from lowest to highest, is built-in defaults → `~/.hermes/mind-your-now.json` → environment variables. Secrets do not belong in Hermes's global `config.yaml`.

Defaults:

- `base_url`: `https://api.mindyournow.com`
- `agent_name`: `Hermes`
- `channel`: `hermes`

Without `MYN_API_KEY`, the plugin still loads, but all 14 tools are hidden from the model and independently reject direct dispatch.

## Sign in without an API key (MCP)

The plugin's 14 `myn_*` tools always use an API key. Hermes can also connect to the Mind Your Now MCP server, `https://api.mindyournow.com/mcp`, with no API key. That is a separate connection with its own tools, and Hermes signs in to it with a device code. It needs Hermes 0.22 or later, which has `hermes mcp login`.

The quickest way is **Settings → Connect a bot** in Mind Your Now: choose Hermes, then paste the prompt it makes into Hermes. The prompt carries a one-time connect code, so Hermes does every step itself. The Bots Together recipe [Hermes to Mind Your Now](https://botstogether.overdeck.ai/recipes/hermes-to-mind-your-now/) gives the same steps without a connect code.

What you see:

1. Hermes runs `hermes mcp login mind-your-now --flow device` and shows you a code, such as `ABCD-EFGH`, and a link. The code works for 30 minutes.
2. If Hermes names your account, with an email of your account or a connect code, Mind Your Now sends a push to each of your devices and puts an approval card in your notifications: "Hermes Agent wants to connect to your tasks", with the code. Approve on the card only if Hermes shows the same code. `hermes mcp login` cannot name the account in its own request, so Hermes names it right after it gets the code, with `POST /api/mcp/oauth/device/hint`.
3. If Hermes names no account, the link is the only step: open it, check that the code matches, and approve.
4. If you deny, the sign-in stops and the Hermes log says `Device authorization failed: access_denied`.
5. When Hermes collects its tokens, you get a card and a push: "Hermes Agent is now connected". This happens for every device sign-in, with or without a named account. If it was not you, remove the bot in **Settings → Integrations**.

The card and the confirmation show the name Hermes registers with: `Hermes Agent`, unless `mcp_servers.mind-your-now.oauth.client_name` in the Hermes config sets another. Hermes keeps the MCP tokens in its own token store and refreshes them itself.

## Tool reference

All tools use the Hermes toolset `mind-your-now`.

| Tool | Actions |
|---|---|
| `myn_tasks` | `list`, `get`, `create`, `update`, `complete`, `archive`, `search`, `share`, `list_shares`, `revoke_share`, `respond_share`, `shared_with_me`, `create_plan`, `plan`, `add_steps`, `reorder_steps` |
| `myn_debrief` | `status`, `generate`, `get`, `apply_correction`, `complete_session` |
| `myn_calendar` | `list_calendars`, `list_events`, `get_event`, `create_event`, `update_event`, `delete_event`, `move_event`, `meetings` (use `startTime`/`endTime` for create/update, not `startDateTime`) |
| `myn_habits` | `streaks`, `skip`, `chains`, `schedule`, `reminders` |
| `myn_lists` | `get`, `add`, `toggle`, `bulk_add`, `update`, `delete`, `delete_checked`, `convert_to_tasks` (supports `dryRun`) |
| `myn_search` | `search` |
| `myn_timers` | `create_countdown`, `create_alarm`, `list`, `cancel`, `snooze`, `pomodoro` |
| `myn_memory` | `remember`, `recall`, `forget`, `search` |
| `myn_profile` | `get_info`, `get_goals`, `update_goals`, `preferences` |
| `myn_household` | `members`, `invite`, `chores`, `chore_schedule`, `chore_complete` |
| `myn_projects` | `list`, `get`, `move_task` |
| `myn_planning` | `plan`, `schedule_all`, `reschedule` (live actions are user-wide mutations; `schedule_all` and `reschedule` support read-only `dryRun` candidate previews) |
| `myn_a2a_pairing` | `pair`, `status`, `unpair`, `redeem_invite`, `ping`, `send_message`, `get_agent_card` |
| `myn_ynab` | Read-only YNAB actions matching `@mind-your-now/myn`: budget, categories, accounts, transactions list, scheduled transactions, subscriptions, analytics, and connection status. MYN accepts YNAB changes only from the signed-in app, so the tool cannot change YNAB. |

**Collections, not projects:** MYN has twelve fixed collections that cannot be created or deleted. Use `myn_projects.move_task` to re-file a task; real user-named projects are planned separately.

**Household membership is not task sharing.** Members of the same household see household chores and lists, but they do not see each other's tasks. To give someone access to one task, use `myn_tasks` `share`:

- `memberIds` are household member IDs: the `id` field from `myn_household` `members`, not `customerId`.
- `shareType` is `EDIT` by default, as in the MYN app. `VIEW` is read-only. `DELEGATE` transfers ownership of the task to the recipient.
- Each recipient gets a notification (push and in-app inbox) and must accept the share. Confirm recipients with the user before sharing, and call `list_shares` first to avoid sharing twice.
- Only the task owner can `share`, `list_shares`, or `revoke_share`. Chores, habits, recurring tasks, and completed or archived tasks cannot be shared.
- `shared_with_me` lists pending and accepted shares sent to the user; `respond_share` accepts or declines a pending one.

**Plans: one task with ordered steps.** A multi-step effort (a move, a trip, a launch) is one plan task whose steps are done in order, not a pile of separate tasks. MYN shows a plan as one item, in the zone and on the date of its current step (the first step not done), and never lists its steps on their own.

- `create_plan` takes a `title` and `steps` in order (each a `title` with optional `startDate` and `priority`, defaulting to the plan's). Pass `stepIds` to group tasks the user already has.
- `plan` (with `taskId` set to the plan or any of its steps) returns every step in order and `currentStep`, the answer to "what's next".
- `add_steps` appends `steps` and/or moves `stepIds` into the plan; `reorder_steps` takes `stepIds` in the new order.
- `update` with `parentTaskId` and `position` moves one task into a plan; `parentTaskId: ""` takes it out. Every write to an existing task goes through the read-before-write state hash (`X-MYN-State-Hash`).

Timers created through `myn_timers` include `sourceAgentName` and `sourceChannel`, so MYN can attribute reminders to the Hermes agent that created them.

## Client-side truncation and result transparency

Tools that return lists (`list_tasks`, `list_events`, `list_habits`, `list_projects`, `recall`, etc.) apply client-side limits and mark truncated results so the model knows it's looking at a slice. Task and habit reads stop after enough matching rows and never scan more than 50 API pages or 10,000 source tasks; `_collectionComplete: false` identifies a result stopped early or by that ceiling. `myn_ynab.list_transactions` requires `sinceDate` (or the `date` alias) so the upstream financial-data read is bounded.

Bulk list actions and the `schedule_all`/`reschedule` planning actions support `dryRun`; planning dry-runs use the side-effect-free `/api/v1/customers/planning-context` endpoint for customer identity and timezone, exclude assigned tasks that live planning does not own, and return up to `previewLimit` slimmed tasks (default 50, maximum 200) without invoking a scheduling endpoint. A complete scan reports the full candidate count; a safety-capped scan sets `collectionComplete: false` and `countIsLowerBound: true`. The engine's resulting dates and placements remain unavailable. These markers and capability boundaries prevent the model from mistaking a bounded candidate preview for complete engine decisions.

## Kaia memory injection

On each Hermes turn, the plugin queries:

```text
GET /api/v1/agent/memories/context?query=<user-message>&limit=10
```

Relevant memories are added through Hermes's `pre_llm_call` hook under:

```markdown
## What you know about this user (from Kaia Memory)
```

Hermes inserts this context into the user message, not the system prompt, which preserves Hermes's prompt-cache prefix. API failures log a warning and never block the turn.

## `/myn` command

```text
/myn status
/myn pair ABC-12345
/myn unpair
```

- `status` reports `api_key_present`, `base_url`, and `paired_a2a`.
- `pair` redeems the invite through `POST /api/v1/agent/redeem-invite` and stores the returned credential at `~/.hermes/mind-your-now/a2a.json` with mode `0600`.
- `unpair` removes that local credential.

Create the invite in the MYN UI first. Invite codes use three uppercase letters, a dash, and five digits, such as `ABC-12345`.

## Security posture

The Python port carries the OpenClaw plugin's security fixes forward and adds the Hermes-specific dispatch guard:

- **S1 — TLS enforcement:** API URLs must use HTTPS; plain HTTP is accepted only for `localhost` and `127.0.0.1`. Config loading and the HTTP client both enforce this.
- **S2 — No mass assignment:** task updates pass through an explicit field allowlist, and rejected fields are named in the result.
- **S3 — Safe query parameters:** all query strings use `httpx` `params=` rather than string concatenation.
- **S4 — A2A scheme guard:** configured, outbound, and returned A2A endpoints receive the same HTTPS check.
- **S5 — Data minimization:** memory search uses the server-side context endpoint instead of downloading every memory.
- **S6 — Visible degradation:** recoverable failures log warnings; no degraded path silently disappears.
- **S7 — Handler self-guarding:** each tool checks configuration inside its handler because Hermes's `check_fn` controls visibility but does not gate dispatch.
- **S8 — Credential permissions:** MYN config and A2A credential writers enforce mode `0600`.

## Tool result redaction

Each tool returns its result through `tool_result()` in `src/mind_your_now/tools/__init__.py`. This function recursively walks the payload and redacts any value whose key matches a secret pattern:

```regex
(?i)(?:^token$|^authorization$|^cookie$|(?:access|refresh|id|session)_?token|secret|api_?key|password|credential|myn_?inbound_?key|agent_?key)
```

Redacted values are replaced with the string `[REDACTED]`. This is a backstop against future server regressions: if a future MYN API update accidentally includes a credential in a tool response, this redaction layer prevents it from reaching the agent's context window or Hermes logs.

The redaction is auth-agnostic — it applies to all tool results regardless of the operation. It is not a replacement for the server-side data-minimization gates (see `docs/AGENT-DATA-EXPOSURE.md` in the MYN main repo for server-side rules), but a second line of defense.

## Deploy to Fly.io

`hermes-eltmon` runs the Docker image, where only `/opt/data` (`HERMES_HOME`) persists across deploys. Install the plugin as a directory plugin on that volume:

```bash
mkdir -p /tmp/myn-plugin/mind-your-now
cp -r src/mind_your_now/. plugin.yaml /tmp/myn-plugin/mind-your-now/
find /tmp/myn-plugin -name __pycache__ -prune -exec rm -rf {} +
tar czf /tmp/myn-plugin.tgz -C /tmp/myn-plugin mind-your-now
fly sftp put -a hermes-eltmon /tmp/myn-plugin.tgz /tmp/myn-plugin.tgz
fly ssh console -a hermes-eltmon -C "sh -c 'chown hermes:hermes /tmp/myn-plugin.tgz; su hermes -s /bin/sh -c \"rm -rf /opt/data/plugins/mind-your-now; tar xzf /tmp/myn-plugin.tgz -C /opt/data/plugins\"'"
fly secrets set -a hermes-eltmon MYN_API_KEY='myn_...'
fly machine restart <machine-id> -a hermes-eltmon
```

Do not install the wheel into a `PYTHONPATH` directory on the volume. Hermes v0.21.6+ starts through a launcher that resets `PYTHONPATH`, so an entry-point install outside the image's venv is not discovered. A wheel installed into the image's venv is lost on the next deploy.

Enable `mind-your-now` in `plugins.enabled`, restart the machine, and verify with:

```bash
hermes plugins list --json
```

Confirm the output contains `mind-your-now` with `status` set to `enabled` and `source` set to `user`.

End-to-end verification should cover a real schedule query, a Kaia memory hit, a reminder whose MYN provenance begins with `Hermes/`, and `/myn status`.

## Development

```bash
python -m venv .venv
.venv/bin/pip install -e . pytest build
.venv/bin/pytest -q
```

The tests use `httpx.MockTransport`; they make no real network requests and contain no sleeps.

## Releasing

Bump `version` in `pyproject.toml` and `plugin.yaml`, merge to `main`, then tag that `main` commit
`v<version>` and push the tag. `.github/workflows/release.yml` runs the tests and publishes to PyPI through
trusted publishing, in the GitHub environment `pypi`. The publish job refuses a tag that does not match both
`pyproject.toml` and `plugin.yaml`, or is not on `main`.

## License

MIT
