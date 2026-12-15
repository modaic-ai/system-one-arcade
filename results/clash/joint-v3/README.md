# How much of a Fireball hit comes from the model?

Fourteen models played 182 games per protocol. Each pair played twice with seats swapped and a different mirror deck. The unaided joint run used 51,836 decisions. Decider v1.3 went 22–4, GPT-6 Luna went 20–4–2 and Mo 2.1 went 19–7.

| Decision protocol | Empty impacts | Total Fireballs | Empty share |
| --- | ---: | ---: | ---: |
| Independent card and tile | 521 | 842 | 61.9% |
| Joint with predicted target suggestions | 133 | 1,433 | 9.3% |
| Joint with a fixed grid | 270 | 998 | 27.1% |

An empty impact means there was no living enemy unit or tower in the estimated radius at the impact tick, including hitbox radii. This measures proximity. It cannot confirm damage or intent. Different prompts, candidate menus and decisions changed play frequency, so the comparison cannot isolate a single causal effect.

- [Leaderboard and routing](results-all.csv)
- [All unassisted match outcomes, seeds and seats](matches-all.json)
- [Per-model comparison](comparison.csv)
- [Fireball counts](fireballs.csv)
- [Protocol and limitations](../../../docs/clash.md)

These outcomes came from the earlier tournament runner with crforge tables 17.456.261210. Clef was scheduled separately. Use the saved match list for exact historical pairings. The default schedule for a new 14-model run can assign different seeds and seats. The offline rating test recomputes all 14 Elo values directly from the match list. The historical latency measurements include the provider transport and may differ from new runs.
