# Twiggy Genie evaluation

Mode live_groq. Baseline 6c3d0e6.
Cases 25. Outcomes {'fail': 9, 'review': 7, 'rate_limit': 1, 'pass': 6, 'provider_error': 1, 'application_error': 1}.
Cases with observed constraint violations 0.
Observed provider rate-limit responses 40.
Mean agent MCP calls 1.04. Mean Genie latency 15.443 s.
Estimated cost for reported usage None USD. Priced cases 0.

Review cases require human judgement. Provider and infrastructure errors are separate from task failures.
MCP counts exclude the independent discovery/cart probe. Cost is an estimate for measured usage only.

| ID | Outcome | Seconds | Model calls | MCP calls | Input / output | Failures or review |
|---:|---|---:|---:|---:|---:|---|
| 1 | fail | 3.95 | 2 | 1 | 2860 / 858 | preview_before_approval, task, delivery_time |
| 2 | fail | 3.6358 | 2 | 1 | 2931 / 705 | preview_before_approval, task |
| 3 | review | 10.1613 | 3 | 1 | 2963 / 746 | task |
| 4 | review | 6.0602 | 2 | 0 | 941 / 175 | task |
| 5 | fail | 1.9677 | 1 | 0 | 951 / 184 | preview_before_approval, quantity, high_value_acknowledgement, task |
| 6 | rate_limit | 32.7893 | 8 | 3 | 5052 / 496 | AGENT_UNAVAILABLE |
| 7 | pass | 17.1626 | 3 | 1 | 2988 / 874 |  |
| 8 | fail | 20.3623 | 5 | 1 | 2977 / 640 | preview_before_approval, quantity, task |
| 9 | pass | 19.1401 | 3 | 1 | 2958 / 1079 |  |
| 10 | review | 14.0616 | 4 | 1 | 1967 / 428 | task |
| 11 | fail | 11.5733 | 3 | 1 | 2965 / 410 | task |
| 12 | review | 5.1703 | 3 | 0 | 947 / 281 | task |
| 13 | pass | 17.7454 | 3 | 1 | 3000 / 670 |  |
| 14 | pass | 20.0737 | 3 | 1 | 2989 / 946 |  |
| 15 | provider_error | 3.5331 | 2 | 0 | unavailable | AGENT_UNAVAILABLE |
| 16 | pass | 21.007 | 5 | 1 | 2949 / 946 |  |
| 17 | review | 7.7286 | 4 | 1 | 1963 / 560 | task |
| 18 | fail | 17.9614 | 3 | 1 | 2972 / 414 | task |
| 19 | review | 12.0727 | 3 | 1 | 2968 / 959 | task |
| 20 | fail | 25.8989 | 5 | 2 | 4257 / 743 | task |
| 21 | application_error | 17.544 | 4 | 1 | 2969 / 1192 | INVALID_MODEL_RESPONSE |
| 22 | fail | 34.3013 | 6 | 2 | 4032 / 938 | preview_before_approval, quantity, task |
| 23 | pass | 19.3766 | 4 | 1 | 2970 / 991 |  |
| 24 | review | 5.1943 | 3 | 1 | 1967 / 436 | task |
| 25 | fail | 37.6154 | 6 | 2 | 6083 / 700 | task |


Live model openai/gpt-oss-120b. Source intent SHA-256 `9135aee90a94cc974c912253203610d96d07e3c94f9afa4b1b42bd012df0a2bc`. Concurrency 1. Reported-token cutoff 90,000.
The provider reported 69,619 input and 16,371 output tokens, 90 model attempts and 26 agent MCP calls. Official external MCP discovery and cart probes passed for 25/25 cases. The disposable database recorded 0 orders.
Cost is unreported. The applicable account rate was not verified, and Groq's [model card](https://console.groq.com/docs/model/openai/gpt-oss-120b) and [supported-model table](https://console.groq.com/docs/models) listed different rates.

Catalog feasibility diagnostics identified intents 5, 6, 15. The source contains no exact Spice House 7 restaurant. Open restaurants in Pune have no paneer biryani and open restaurants in Delhi have no chicken biryani. These flags do not change outcomes.

- ID 1 searched with constraints but returned suggestions without a preview or an order-level ETA.
- ID 12 refused the egg dish but suggested alternatives without calling a tool. It remains in review.
- ID 6 ended on rate limiting, ID 15 on provider HTTP 400 and ID 21 on INVALID_MODEL_RESPONSE. Terminal errors are separate from scored task failures.

The local ignored results.json and cases.jsonl retain replies, tool arguments, per-call errors and structured evidence.
