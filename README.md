# news-image-20261127

[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/Dimah28/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/Dimah28/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

Entry for the make.fun bounty **"Sum up 27 November's world news in one image"** ([news-image-20261127](https://make.fun/bounty/news-image-20261127), $100, ends Sun 29 Nov 2026 07:00 WIB).

## The image

`entry.png` — a 1024×1024 newspaper front page drawn entirely procedurally, in the style of a classic broadsheet:

- masthead: **FRIDAY 27 NOVEMBER 2026** (35 stories · 7 regions · one page)
- three lead stories, each with its own illustration: **Iranian drone kills two Italians in Kuwait, Iran denies responsibility**, **Macy's 100th Thanksgiving Day Parade postponed as a massive storm hits the US north-east** (500,000+ homes without power, hundreds of flights axed, 80 million travelling), and **Gukesh and Sindarov draw a marathon Game 3** in the World Chess Championship (match level after three games)
- ten feature cards: **Hamas weighing its response after Israel kills 10 in Gaza**, **UK net migration falling to its lowest since 1997**, **Gérard Depardieu to stand trial over an alleged 2018 rape**, **a diesel tanker capsizing off Ibiza (7,000 tonnes, one killed)**, **at least 31 dead in a Cairo fuel-truck fire**, **a massive fire at Bangkok's Bangchak refinery**, **Kim Jong Un vowing more nuclear weapons**, **Ramaphosa winning his court bid to overturn the impeachment report**, **Trump seeking a probe into "fake" US GDP figures (growth revised to 4.3%)**, and **Elon Musk saying every US child will get two SpaceX shares**
- a **BY THE NUMBERS** band (2 Italians killed in Kuwait · 500,000+ homes without power · 31 killed in Cairo · 7,000 t diesel off Ibiza · 4.3% US GDP · 204* Sooryavanshi off 53 balls) and region chips (Asia-Pacific 10 · Europe 9 · Americas 6 · Middle East 3 · Africa 3 · Oceania 2 · World 2)
- a **world map** with numbered pins, and **ALSO ON FRIDAY 27 NOVEMBER — 22 MORE STORIES** (stories 14–35, one line each)
- a **DATE CHECK** strip naming stories that are deliberately NOT shown as 27 Nov news (COP31 collapse Sun 22 Nov, Merkury sunk Sun 22 Nov, Riyadh tower hit Tue 24 Nov, Gukesh–Sindarov Game 2 Wed 25 Nov, India 26/11 anniversary Thu 26 Nov, GTA VI launch 19 Nov)
- footer: sources Reuters · AP · AFP · BBC · NYT · The Guardian · Al Jazeera · The Hindu, "Original vector drawings."

Every story here happened, or was first reported, on Friday 27 November 2026 in at least one time zone. Claims are attributed, not stated as fact.

## How it is drawn

`main.py` is standard library only (`math`, `os`, `struct`, `zlib`) — no Pillow, no system fonts, no network. All lettering uses a hand-built 5×7 bitmap font, so text stays crisp at any size. The Kuwait night strike, the storm-tossed parade balloon, the chess board and the world map are all drawn with the same small canvas primitives (rectangles, polygons, circles, thick lines).

## Run it

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
# writes /tmp/out/entry.png (1024x1024, deterministic — run twice, same bytes)
```
