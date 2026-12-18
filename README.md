# GamePolish

[**Browse 160 game reviews**](https://dzrworks.github.io/GamePolish/) · [Compare two GTA editions](https://dzrworks.github.io/GamePolish/#vs-gta6-3240220) · [Try the review tool](https://dzrworks.github.io/GamePolish/tool.html)

Search by title or alias, sort by either total or any of the ten axes, and inspect each reviewer's observations. The Chinese-language scoreboard is a snapshot dated 18 December 2026. Of 160 games, 159 have a release date and an era score. Two have an estimated technical adjustment. Deadlock has no confirmed release date in this dataset. These scores describe screenshot presentation only.

[简体中文](README.zh-CN.md) · [Skill](skills/game-polish/SKILL.md) · [Sample review](examples/report.md) · [Scoring rubric](skills/game-polish/references/rubric.md)

**What can a player tell about your game from three screenshots?**

GamePolish is a skill for vision-language models. Give it two or three gameplay screenshots. It identifies details a player can see, explains where the images leave the player guessing, and proposes one change you can test.

Use it before publishing a Steam page, choosing a screenshot for a trailer, or comparing two builds. The model reads the images. The optional Python tools prepare review packets, validate evidence references and flag disagreements. They run locally with the standard library.

## What 76/100 looks like

A fictional detective game shows the same torn receipt in two scenes. The corner is meticulously drawn. Can a player tell how to use it?

| Group | Score | What shows up |
| --- | ---: | --- |
| Craft | 33/40 | Art consistency 8.5 · Light and depth 7.5 · Finish 9 · Identity 8 |
| Clarity | 16/20 | Focal composition 9 · Legibility 7 |
| Play cues | 18/30 | Actions 6 · Goals and stakes 6.5 · Feedback 5.5 |
| Coverage | 9/10 | Three distinct views of a clue, a file and a conversation |

The two reviewers gave **74 and 78**. They disagreed on player actions, **4 vs 8**. One saw dialogue alone. The other saw a selection and a present-evidence icon. Replace the last frame with the moment the player presents the receipt. Show each set to a different group for five seconds and ask what the player can do. [Inspect both reviews.](examples/report.md)

## Two scores for a cross-era comparison

In v0.4 the **common-standard score** keeps all ten original marks. The **era-adjusted estimate** reduces the weight of documented technical deductions in lighting (B) and detail (C). Composition, style choices and unclear play cues stay unchanged.

Lock the reviews → verify the edition and release date → cite each technical limitation → run the adjustment.

```sh
python skills/game-polish/scripts/score.py examples/round-a.jsonl examples/round-b.jsonl --era examples/era.json --markdown
```

In the [fictional example](examples/era.json), 2 of the 24 points lost are attributed to the old lighting system. With a five-year half-life, 76 stays 76 at launch, becomes 77 on the adjusted scale after five years and 77.5 after ten. The half-life is a configurable assumption with no market calibration.

Missing edition data or an unreviewed gap leaves the estimate empty. An explicit review with zero eligible deductions leaves the scores equal. Omit `--era` for the original v0.3 output. [See the formula and input rules.](skills/game-polish/references/rubric.md#era)

## Try it in your agent

Use a vision-capable agent. Open this repository and point it to [SKILL.md](skills/game-polish/SKILL.md), or copy the complete [game-polish directory](skills/game-polish) into your agent's skills directory. Attach your images and ask:

> Use $game-polish to review these screenshots. Cite the frame behind each score. Pick one change, say whether it affects the game or the screenshot selection, and suggest a way to test it.

For a single review you can stop here. For a comparison, keep the camera, crop, resolution and gameplay moment as close as possible. Reveal which version came first only after both are scored.

## Run a blind pair

From the repository root, with Python 3.10+ and your own PNG, JPEG or WebP files:

```sh
python skills/game-polish/scripts/packet.py runs/set1 scene.png clue.png choice.png
```

1. Give one fresh vision session `runs/set1/R1.md` and the numbered frames. Give a second isolated session `R2.md` and the same frames in the same order. Do not send the folder or the other verdict. Ask each to return one line of JSON.
2. Save the responses as UTF-8 files `runs/a.jsonl` and `runs/b.jsonl`. Keep the assigned IDs. The model must report any prior knowledge of the game.
3. Validate the packet and create the report.

```sh
python skills/game-polish/scripts/score.py runs/a.jsonl runs/b.jsonl --packet runs/set1 --markdown --out runs/review.md
```

The packet ID depends on the ordered image bytes. The tool rejects exact duplicates and mismatched IDs. **Copies retain image metadata and visible titles.** Check for identifying information before sharing. The scripts make no network requests. An external model will receive whatever you attach to it.

## Understand the result

Each of ten axes earns 0 to 10 points. Add the scores, then average complete pairs without rounding. A gap of 10 points overall or 3 on any axis flags that pair for inspection. An informed review has a descriptive total and no blind total. Missing reviews, mismatched frame counts or fewer than two usable frames yield no combined score. For batches, put one unique set ID per line in each file. Use the same images and order across rounds.

Since v0.3, GamePolish uses the skill name `game-polish`. Replace the old `game-polish-eval` installation and reassess the original images. The four-axis records from v0.2 cannot be converted.

Scores concern visible presentation. Sound, controls, causal simulation, enjoyment and sales require separate evidence. The code cannot prove reviewer independence, the accuracy of a visual claim or that the reviewer actually saw the assigned files.

## Run the included examples

```sh
python skills/game-polish/scripts/score.py examples/round-a.jsonl examples/round-b.jsonl --markdown
python -m unittest discover -s tests -v
```

Omit the second file for a single review. Omit `--markdown` for JSONL. The output path must be new. The [two sample rounds](examples/) use fictional records and contain no game assets.
