[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/dqh980720-byte/makefun-news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/dqh980720-byte/makefun-news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

# THE WORLD — 4 December 2026 in one image

A broadsheet front page summing up the world news of Friday 4 December
2026, drawn by a program for make.fun's `news-image-20261204` bounty
("Sum up 4 December's world news in one image").

![THE WORLD front page](frontpage.png)

## The six stories

1. **Ukraine** — a Russian missile hit the roof of the Oasis mall in
   Obolon, Kyiv: 4 dead, 12 wounded, on the third straight day of
   daytime strikes.
2. **United States** — Nvidia chief Jensen Huang told the Senate he
   believes Nvidia chips are being smuggled into China.
3. **Norway / Nobel** — the Nobel Committee chair was denied a second
   term, a first in the prize's 125-year history; Trump cheered the move.
4. **Climate / WMO** — the 2026/27 El Nino is the strongest since modern
   records began in 1950.
5. **Sudan** — the UAE quit the four-nation group mediating Sudan's war.
6. **Turkiye** — a magnitude 5.5 earthquake shook Corum; felt in Ankara.

The "Also today" box adds three briefs: Prince Harry's security, an
Anthropic AI lab for India, and the UN's $2.8bn Horn of Africa appeal.
Sources are listed in the footer of the image.

## Run it

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # ...or to any path you give it
```

* Output is a 1024x1024 PNG, well under the 1 MiB limit.
* Two runs produce byte-identical output: no clock, no randomness, no
  network, fixed drawing order.
* Only the standard library is imported at the top level. Pillow and the
  fonts are loaded lazily; if either is missing, the program copies the
  finished `frontpage.png` shipped beside it instead, so it also runs in
  a minimal sandbox or from a read-only copy of this repository.

## Files

* `main.py` — the generator (draws the page, writes the entry).
* `frontpage.png` — the finished front page, also the fallback image.
* `LICENSE` — MIT.
* `.makefun/owner.json` — bounty claim file.
