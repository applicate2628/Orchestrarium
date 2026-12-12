# GPT-6.3 Astra rollout evidence (2026-12-11)

## Published model evidence

- [OpenAI system card, Table 5](https://deploymentsafety.openai.com/gpt-6-3-astra): best reported research-debugging result rose from 81.85% to 82.58%; best reported KernelGen result rose from 76.92% to 90.04%. PostTrainBench Lite fell from 74.79% to 73.22%. These are the best results reported for each model under the card's protocol, not a paired Max-versus-Max test.
- [OpenAI launch benchmarks](https://openai.com/index/introducing-gpt-6-3-astra/) report 67.3% on Terminal-Bench 4.1 and 89.6% on Code Migration v1.1. They do not give a matched GPT-6.2 Astra result in those tables. The [Vals leaderboard](https://www.vals.ai/benchmarks/terminal-bench-4-1) reports 65.66% for GPT-6.2 Astra using mini-SWE-agent. Do not calculate a direct improvement across the two reports without matched settings and harness.
- The announced 25% faster API serving is not a measured reduction in Orche's end-to-end time. The [API model reference](https://developers.openai.com/api/docs/models/gpt-6.3-astra) lists the Max effort for this model; the target client and its account still need to report that exact pair. Persistent is a separate mode and is not part of this rollout.

## ChatGPT-authenticated rollout and included usage

- For Codex CLI signed in with ChatGPT, [OpenAI's Work and Codex guidance](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex) lists a minimum of `0.177.1` for GPT-6.3 Astra and `0.166.0` for GPT-6.2 Astra and GPT-6.2 Sol. These floors apply to that sign-in route. They are neither exact dependency pins nor requirements for every client or the API.
- Work and Codex can receive the rollout at different times. Once available on the relevant account, seat and workspace, a new Work chat may replace a saved GPT-6 Astra or GPT-6.2 Astra selection with GPT-6.3 Astra and retain the reasoning level if supported. An existing chat does not switch automatically: check its picker and opt in if offered.
- At Standard speed on the same eligible Plus, Pro or qualifying Business plan or seat, OpenAI reports approximately 3× the included GPT-6.3 Astra usage compared with GPT-6.2 Astra. This is not a tripling of the plan's overall quota or a promise of three times as many completed tasks. Purchased credits are charged at the same per-token rate for both models at Standard. Neither fact establishes cost per task or [API-key pricing](https://developers.openai.com/api/docs/pricing). Max and Ultra are separate model and reasoning-level checks: plan, seat, workspace, model and visible-level settings matter; an enabled setting alone is not evidence that the pair is available.

## Evidence that Orche still needs

Release-level routing tests need old-only, new-only, dual-model and unconfirmed host inventory, with independent checks for explicit pins and unchanged authorization. Such tests do not establish readiness for a live run. Record these facts separately:

1. **Client compatibility.** Identify the client and version actually used on the target and the sign-in route; apply only that route's documented minimum.
2. **Current pair availability.** In the same authenticated route, account and workspace, confirm the exact model and reasoning level. Use the Work picker or the target Codex client's [current `model/list` evidence](https://github.com/openai/codex/blob/main/codex-rs/app-server-protocol/schema/json/v2/ModelListResponse.json), as appropriate. A global catalogue, visible setting, preset or separately reported model and effort lists does not prove a pair.
3. **Launch consent.** Check the existing approval for the actual run and scope independently. A compatible client, visible model, saved preference or newer version does not authorize a launch.

No matched Orche 6.2 Max versus 6.3 Max run is available. Do not inherit 6.2 scores for 6.3. For a future approved comparison, start with two matched tasks: an implementation with hidden acceptance tests, and an independent review of the same frozen evidence. Hold the revision, tools, effort and acceptance checks constant; alternate order. Compare accepted outcomes, material omissions, rework and end-to-end time. This note authorizes no model calls.
