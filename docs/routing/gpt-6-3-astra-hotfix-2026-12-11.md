# GPT-6.3 Astra rollout evidence (2026-12-11)

## Published model evidence

- [OpenAI system card, Table 5](https://deploymentsafety.openai.com/gpt-6-3-astra): best reported research-debugging result rose from 81.85% to 82.58%; best reported KernelGen result rose from 76.92% to 90.04%. PostTrainBench Lite fell from 74.79% to 73.22%. These are the best results reported for each model under the card's protocol, not a paired Max-versus-Max test.
- [OpenAI launch benchmarks](https://openai.com/index/introducing-gpt-6-3-astra/) report 67.3% on Terminal-Bench 4.1 and 89.6% on Code Migration v1.1. They do not give a matched GPT-6.2 Astra result in those tables. The [Vals leaderboard](https://www.vals.ai/benchmarks/terminal-bench-4-1) reports 65.66% for GPT-6.2 Astra using mini-SWE-agent. Do not calculate a direct improvement across the two reports without matched settings and harness.
- The announced 25% faster API serving is not a measured reduction in Orche's end-to-end time. The [API model reference](https://developers.openai.com/api/docs/models/gpt-6.3-astra) lists the Max effort for this model; the target client and its account still need to report that exact pair. Persistent is a separate mode and is not part of this rollout.

## Evidence that Orche still needs

Release-level routing tests need old-only, new-only, dual-model and unconfirmed host inventory, with independent checks for explicit pins and unchanged authorization. Such tests do not establish that a live Codex client can call the new model. Use that client's current [model/list](https://github.com/openai/codex/blob/main/codex-rs/app-server-protocol/schema/json/v2/ModelListResponse.json) evidence; the global catalog or a model list and effort list reported independently are not proof of the pair.

No matched Orche 6.2 Max versus 6.3 Max run is available. Do not inherit 6.2 scores for 6.3. For a future approved comparison, start with two matched tasks: an implementation with hidden acceptance tests, and an independent review of the same frozen evidence. Hold the revision, tools, effort and acceptance checks constant; alternate order. Compare accepted outcomes, material omissions, rework and end-to-end time. This note authorizes no model calls.
