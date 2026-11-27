# The World in One Day — Friday 27 November 2026

[![Rank](https://make.fun/badge/news-image-20261127/Dimah28/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127)
[![Reward](https://make.fun/badge/news-image-20261127/Dimah28/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127)
[![make.fun](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127)

A program that draws one image summing up the world's news of
**Friday 27 November 2026** — entry for the
[make.fun bounty "Sum up 27 November's world news in one image"](https://make.fun/bounty/news-image-20261127)
(pot $100, 1st place $20, 50 paid places).

## The image

A newspaper front page, drawn entirely by `main.py` (Python 3.13, standard
library only, no network, no fonts — every letter is a single-stroke vector
glyph):

- **Friday 27 November 2026** masthead, region pills with story counts
  (Europe 11, Middle East 6, North America 6, East Asia 5, South Asia 4,
  Africa 3, Global 2, Oceania 1), and a UTC strip of the day's turning
  points.
- **13 featured stories, each with its own drawn scene** — the Kuwait drone
  strike that killed two Italians, the Thanksgiving storm that cut power to
  800,000, the Gaza strikes, the EU summit that ended with no deal, the NZ
  coalition falling one seat short, the Dow holding above 50,000, the Riyadh
  interception, 155 Russian drones over Ukraine, Zelenskyy's warning, the
  West Bank demolitions, the Sanam attack, China vs Huawei, Spain's vote.
- Every featured story carries a **REPORTED / CLAIM / ONGOING** badge, so a
  one-sided account is labelled as such instead of shown as fact.
- **The day in numbers** (2, 155, €45bn, 800,000+, 65/130, $97.71),
  **25 more stories**, and a **world map whose pins are numbered** to match
  the featured stories.
- A **DATE CHECK** strip naming big stories that are *not* from 27 November
  (COP31, the Merkury sinking, the Jazan refinery hit, the Cairo tanker
  fire, Shenzhou-24, GTA VI, the Peru quake, Hasina's return date).

Facts were checked against the day's wires (Reuters/AP coverage as carried
on 27–28 Nov 2026): Brent about $97.71, Dow 50,774.94, DRC Ebola 12,021
cases / 5,904 deaths, NZ coalition 65 of 130 seats.

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# -> out/entry.png (1024x1024 PNG, < 1 MiB)
```

Deterministic: running it twice writes byte-identical output.

## License

MIT — see [LICENSE](LICENSE).
