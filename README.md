# The Rational Fan

A football site that sets what people say next to what the numbers say. It opens on Arsenal and works for every Premier League club.

- **Season timeline:** drag to any game and compare three seasons at the same point.
- **Match reports:** what happened, and where it sits in the season.
- **Player deep-dives:** a question such as "is he fading?" tested against several explanations.
- **Race:** the rest of the season played out 10,000 times from opponent-adjusted xG.
- **Transfers:** who the club needs, next to who is being linked.
- **The Claim:** one thing fans or the media keep saying, tested.

Plain HTML, CSS and JavaScript. There is nothing to install or build.

## Run it

```
python3 -m http.server 8000
```

Then open http://localhost:8000. Opening `index.html` directly won't work, because browsers block local data files.

## Refresh the numbers

Needs Python 3 and nothing else. It takes about a minute.

```
python3 engine/pipeline.py work data
```

Delete the `work` folder first to download everything again. On GitHub, the "Refresh data" action does the same. Full match statistics usually reach the source 8 to 21 hours after full time.

## Make it about your club

All 20 clubs already have numbers, projections and player pages. Written pieces exist for Arsenal only.

1. In `app.js`, change `'Arsenal'` in the last block to the club that should open first.
2. Add your club's stories to `stories.json`, using the `arsenal` entry as the pattern.
3. Change or empty `transfers.json`.
4. Read `WRITING.md`. It explains the formats and the rules for keeping the writing honest. It also works as instructions for an AI assistant.

The seasons are set near the top of `engine/pipeline.py` and need changing each August.

## How far to trust it

The projection's error this season was 1.005, against 1.086 for always guessing the average (log loss, 180 matches, lower is better). It knows nothing about injuries or transfers. The site's "How this works" page has the detail. Articles were written with AI help from the data and the sources listed on each one, so check anything important before you repeat it.

## Credits and licence

- Match and player statistics: [FPL Core Insights](https://github.com/olbauday/FPL-Core-Insights)
- Results: [openfootball](https://github.com/openfootball/football.json) and [football-datasets](https://github.com/datasets/football-datasets)
- Older player minutes: [vaastav/Fantasy-Premier-League](https://github.com/vaastav/Fantasy-Premier-League)
- Fonts: Anybody and Archivo, under the SIL Open Font License (see `fonts/`)

The code is under the MIT licence. The statistics belong to their sources. This is an unofficial fan project with no link to any club or league.
