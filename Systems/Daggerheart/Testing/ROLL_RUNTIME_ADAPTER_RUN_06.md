# Daggerheart Roll Runtime Adapter — Automated Run 06

- Date: 2026-12-02
- Branch: main
- Help / Disadvantage correction: d8602206fcdbd8e0308257dd864167a7656ce959
- Rule regression tests: 69036a2695d1227001861f6ad2dd1c43d6beb2be
- Documentation correction: 896a79e69092811af83f82fdc3695af8d00ef400
- GitHub Actions: [Run 46798333512](https://github.com/zzhhaannggddii22-hash/Trpg-gm-workbench/actions/runs/46798333512)

## Results

| Suite | Result | Scope |
|---|---:|---|
| Daggerheart Roll Adapter | 63 / 63 PASS | Full roll, damage, projection, host event, snapshot and Help cancellation suite |
| Daggerheart Core reference executor | 109 / 109 PASS | Independent Core rules regression oracle |
| Repository-wide validation | Separate check | RT-16 still reports three broken relative links in the archived Blades legacy README snapshot; not related to Daggerheart |

## Help / Advantage correction

The official SRD treats Help an Ally as an Advantage source. It participates in one-for-one cancellation against Disadvantage. If net Advantage remains, the acting player adds only the highest applicable Advantage die, including Help dice. The previous Run 04 description that Help simply stacked with the acting PC's Disadvantage was incorrect and has been corrected in the implementation, tests and documentation.

New edge tests cover:
- One Help source cancelling one Disadvantage source.
- Two Help sources overcoming one Disadvantage source, with only the highest applicable die added.
- Remaining Disadvantage suppressing the Help bonus and subtracting the disadvantage die.

## Boundary

This is automated conformance for the Python adapter and its host event / player projection contracts. It is not live Campaign or interactive UI validation. Production host persistence, read-back, renderer connection and short-scene playtest remain NOT TESTED.
