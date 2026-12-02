# Daggerheart Runtime Bridge (Vercel)

Experimental transport adapter for the existing Daggerheart Runtime. The canonical rule code remains in `Systems/Daggerheart/Runtime/`; this service fetches both modules from the same pinned Workbench `main` commit, verifies each Git blob SHA, imports them, and calls the canonical `process_request()`.

## User workflow

1. Deploy this directory as a Vercel project with **Root Directory = `bridge`**.
2. Add environment variables:
   - `GITHUB_TOKEN`: a fine-grained GitHub token restricted to `zzhhaannggddii22-hash/Trpg-gm-workbench`, with **Contents: Read and write**.
   - `BRIDGE_ACCESS_TOKEN`: a long random secret of your choice.
3. Open the deployed URL with the access token in the URL fragment: `https://YOUR-DEPLOYMENT.vercel.app/#YOUR_BRIDGE_ACCESS_TOKEN`. Bookmark that URL. The fragment is moved into this tab's session storage and is not sent to the server as part of the URL.
4. Keep that tab open during the ChatGPT game session. It checks the pending queue every three seconds. At the beginning of each new ChatGPT conversation, open the bookmark once.

No GitHub Actions, GPT Actions, MCP, or per-roll button click is used.

## Queue contract

ChatGPT creates this file on `main` for one committed operation:

`Campaigns/Daggerheart_The_Unfinished_Journey/Runtime/bridge/pending_request.json`

```json
{
  "schema": "daggerheart-chat-runtime-request",
  "schema_version": 1,
  "campaign_id": "daggerheart-the-unfinished-journey",
  "request_id": "unique-id",
  "expected_revision": 13,
  "operation": "quick_roll",
  "input": {
    "flow": "attack",
    "actor_id": "cangfa",
    "target_id": "scene-adversary-id",
    "description": "...",
    "difficulty": 12
  }
}
```

The bridge injects the authoritative state itself. The queue payload must not include `state`, `binding`, `test_mode`, or injected dice. Only one pending request may exist at a time.

The first bridge release enables `prepare_roll`, `quick_roll`, `confirm_roll`, and `cancel_roll`. It resolves Trait values, Attack weapon profile, and Experience values from the bound character sheet rather than trusting caller-supplied numbers. Damage application and other Runtime operations remain disabled until their target/state adapters are implemented and verified. For enabled operations, the bridge updates campaign state and receipt in one Git commit, deletes the pending request in that same commit, advances `main` fast-forward-only, and verifies the committed receipt. It retains revision and request-id idempotency checks. Any error pauses the browser poller; it never silently retries or rerolls.

## Security and scope

- Secrets are environment variables, never committed to Git.
- The browser page authenticates to the bridge with `BRIDGE_ACCESS_TOKEN`; the GitHub token stays server-side.
- The GitHub token should be fine-grained and restricted to this single repository.
- This is a single-user, single-campaign bridge. Do not open multiple active bridge tabs for the same campaign.
- The page must remain open while playing. Browser tab suspension can delay polling; it does not change or lose queued requests.
- This directory is an experimental host adapter. It does not change the Daggerheart rules, the canonical Runtime source, or the existing campaign state until a queued request is processed.
