# How to update The Rational Fan

These rules keep the numbers and the writing consistent. They assume the site's main club is Arsenal. Match reports are covered first; The Claim, a Monday piece, is at the end.

`data/*.json` is written by `engine/pipeline.py`; every sentence lives in `stories.json`.

1. Work in a copy of the repository (the page needs `look.js`, `app.js`, `app.css` and `fonts/` to run locally). Then work with `engine/pipeline.py` and `stories.json`. Run `python3 pipeline.py work data` (standard library only, a few minutes at most). It downloads match and player data, reconciles scores and writes 20 club files and `league.json`. It must end with "wrote 20 clubs". If it stops or prints WARN for this season, don't publish; report why.
2. Full reports cover Premier League and Champions League matches. In the new `data/arsenal.json`, look for matches with `c` of "PL" or "Champions League" and a player list `p`, dated after `stories.json` → `arsenal.match`. If there are none, publish only the refreshed `data/` files and stop.
   - If the pipeline prints "WARN no date" for a match, find the real date, add it to `FIX` in `engine/pipeline.py` and run again. If it prints a score warning, check the score against UEFA, ESPN or the BBC and add it to `FIX` if it's wrong. "NOTE swapped sides corrected" needs no action.
3. If there is a new match in either competition, edit `stories.json` → `arsenal`:
   - `match`, `headline`, `lede`, and `xi` (the starting eleven on the pitch, front to back, left to right, using names exactly as in `data/arsenal.json`).
   - Add `matches[date]` with `title`, `paras`, `goals`, and `shots` ([minute, "A" Arsenal or "O" opponent, xG, player, 1 if goal]) when a shot list is available from ESPN and its total matches the published xG. Leave `shots` out if not. Keep older entries.
   - Mark the `next.tests` set before the match: say in the match `paras` which passed and failed, with the numbers. Then set tests for the next Premier League or Champions League match, with `next.for` matching the club name in the data (upcoming cup and European games are in `cupfx`).
   - For a Champions League match, set it in the European campaign (`eu` in `data/arsenal.json`: this season against the same number of games last season) and then say what it means for the league, such as minutes, rotation and injuries. Opponents outside the Premier League aren't rated, so give no model win chance and don't compare them with league averages as if they were equal. The timeline, rankings, projections and every deep-dive's tracked number are league only: don't count European games in them.
   - Keep `questions` current: four short questions a fan would ask, each with a one-line answer and a page to open. They are the main way into the site.
   - Every deep-dive has an `art` key that picks its drawing in `look.js`: role, duel, gap, corner, gloves or ball. Add a new simple drawing there if none fits. Never draw a real club badge or a likeness of a player.
   - Deep-dives are a record, so NEVER rewrite, soften or delete the `title`, `sum`, `stat`, `blocks`, `date` or `game` of an existing one. The "then and now" figures and charts on its page update themselves from `track`.
   - For each deep-dive that isn't Settled or Overturned, compare the tracked number now with when it was written and with the undo line in `track[4]`. When the evidence has moved, or at least every fifth league game, append one entry to `checks`: [date such as "6 January", a headline of a few words, one or two plain sentences with the number, the games since and how sure it is]. Then set `status`: New (under three games since), Holding, Weakened, Overturned, Settled, or Open for an unproven question. Don't move a status on one match alone.
   - If a claim turns out wrong, set Overturned and say so plainly in the check. If a new explanation is needed, write a new deep-dive that refers to the old one. Overturned and Settled ones move to "Closed cases" on the Players page by themselves.
   - Every new deep-dive needs `status`: "New" (or "Open"), `game` (league games played when written), `date`, `checks`: [] and a `track`: ["player", player id, atk|box|f3|rec|duel, decimals, sentence naming the number and what value would undo the claim], or ["team", perf|goals|pts|set, "", decimals, sentence], or ["starts", player name as in the data, "", decimals, sentence].
   - Match entries are keyed by date, whatever the competition. Past match entries are also a record: don't edit them, except to fix a factual error, and then add a sentence saying what was corrected.
   - The `questions`, `headline` and `lede` describe the present, so do rewrite those.
   - About every third match, add one new deep-dive on a player whose numbers have moved (`sig` and `lvl` in `data/arsenal.json`), test each plausible explanation, and make it the `feature`.
4. Writing rules: plain sentences, every number taken from the data files or a named source, sample size beside small-sample claims, compare the same fixtures or the same stage of the season and never a hand-picked run. Don't claim a cause the data can't show.
5. Keep the pages light: one main thing in view, with detail inside collapsed sections. Keep the look as it is: the three-season timeline at the top, club-coloured ground, navy ink, white cards. Check the page opens with no script errors at 390px wide, with every collapsed section opened too, then commit only the changed files.

## The Claim (Mondays)

Everything is in `claims.json`. `list` is newest first and `queue` is what comes next as [claim, one-line angle]. The layout is automatic, so a normal week changes only `claims.json`, plus `look.js` if a new drawing is needed.

1. Pick the claim at the front of `queue`, unless the week's football news has a better one. It must be one sentence that could turn out false, and something fans or the media really say. Remove it from `queue`. Keep at least four in the queue, and word them as claims rather than topics.
2. Write one new entry at the front of `list`, with the same keys as the existing ones: `id` ("t-" and a short word), `no`, `date`, `claim`, `verdict`, `title`, `sum`, `stat`, `art`, `blocks`, `undo`, `status`, `checks` ([]), `sources`.
   - `verdict` is one of: Right, Mostly right, Half right, Mostly wrong, Wrong, Can't tell. Decide it after the numbers, never before. "Can't tell" is a fine result.
   - Blocks: ["p", text], ["h", heading], ["hyp", [[explanation, what the data says, short result], ...]], ["table", [headings], [[cells], ...], note], ["pairs", [before label, after label], low, high, decimals, [[name, before, after], ...], note], ["bars", unit, maximum, [[label, value, 1 to highlight], ...], note].
   - Shape: what people say and why it's believable, the best case against it, one or two tests with numbers, a comparison with other leagues or clubs, what it means for Arsenal, the verdict in plain words. 500 to 800 words.
3. Evidence:
   - Results with shots for the big five leagues since the 1990s: https://raw.githubusercontent.com/datasets/football-datasets/main/datasets/<premier-league|la-liga|bundesliga|serie-a|ligue-1>/season-2526.csv. Points deductions aren't included. The 2019/20 French season was cut short, so use points per game.
   - Premier League player minutes and prices by season: vaastav/Fantasy-Premier-League on GitHub. This season and last in detail: `data/` here.
   - Money: Deloitte's Annual Review of Football Finance, published club accounts, UEFA reports, and Premier League or court documents. Use the original document when it can be opened. Say when a figure is an estimate.
   - Player data across leagues hasn't been checked for quality. Check it against a known source before relying on it.
   - Save the calculation and run it. Every number in the piece must come from a calculation or a listed source. Define the seasons being compared before looking at the result, and show the whole period rather than the best part of it.
4. Fairness: separate what was found, what is alleged and what is opinion. Say when a finding is under appeal and give the club's answer. Never call a person or club guilty of something no body has found. Don't claim a cause the data can't show. Paraphrase sources and list them. This is an Arsenal fan's site, so check each piece isn't kinder to Arsenal than the numbers are.
5. Past pieces are a record. Never rewrite their text. When something in `undo` happens, add a dated entry to `checks` ([date, headline, one or two sentences]). Change `verdict` only when the evidence clearly changes it, and say so in the check.
   - t-city: City's appeal ruling is expected in late January 2027, then a separate hearing on punishment. Add a check when either is announced by the Premier League.
6. Test `#claims`, the new piece and `#home` at 390px with every fold open: no script errors, no "undefined", no sideways scroll. Commit only the changed files.

## Transfer watch

`transfers.json` drives `#transfers`, which has its own tab in the bottom menu whenever the club in the file is selected. Update it every morning while a window is open.

- `targets`: at most five, strongest first. `stage` is one of Done, Bid in, Talks, Linked, Unlikely now, Club says no. Use "Talks" only when two established reporters or outlets say so separately, and "Done" only after a club statement. Drop names that nobody credible has repeated for two weeks.
- `news` says who reported it. `data` says whether he would improve the team, using `data/*.json` for Premier League players (`v[1][2]` is this season's xG + xA per 90, `m[2]` minutes). For other leagues name the source and the minutes, and say the comparison is rough. Under 600 minutes is too few to judge. `v` includes penalties, which flattered Saka (0.71 against 0.59), so take them out: work from the source's player match files and subtract 0.79 xG for each `penalties_scored` and `penalties_missed`.
- `need`: recheck every figure after each match (`tr` in `data/league.json` holds the league ranks). Change the verdicts when the numbers change, and keep `headline`, `sum` and `bars` in step.
- `out`: [name, short status, one or two sentences]. `done`: [date, deal, what the numbers say]. `log`: newest first, one line for each real change, and nothing for a repeat of the same rumour.
- A transfer story is a claim until a club confirms it. Never report private or family matters, and don't guess at a player's state of mind.
