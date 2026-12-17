# Game Polish Eval

[简体中文](README.zh-CN.md) · [Skill](skills/game-polish-eval/SKILL.md) · [Sample review](examples/report.md) · [Scoring rubric](skills/game-polish-eval/references/rubric.md)

**What can a player tell about your game from three screenshots?**

Game Polish Eval is a skill for vision-language models. Give it two or three gameplay screenshots. It identifies details a player can see, explains where the images leave the player guessing, and proposes one change you can test.

Use it before publishing a Steam page, choosing a screenshot for a trailer, or comparing two builds. The model reads the images. The optional Python tools prepare review packets, validate evidence references and flag disagreements. They run locally with the standard library.

## What a review looks like

An illustrative detective game has a distinctive receipt, but the screenshots stop just before the player uses it.

| What the reviewer checks | Score | Evidence |
| --- | ---: | --- |
| A · Art direction | 2 / 3 | The case file and receipt share the same ink and line treatment. |
| B · Purposeful details | 3 / 3 | The torn corner in frame 1 matches the archived copy in frame 2. |
| C · Visual hierarchy | 2 / 3 | A bright frame draws attention to the name in the file. |
| D · Interaction cues | 1.5 / 3 | One reviewer sees a clue selection. The other sees dialogue without a visible action. |

**8.5 / 12 · Review the disagreement.** The two reviewers gave 8 and 9. Swap the dialogue shot for a frame that shows the player presenting the receipt. Show each set to a different group for five seconds and ask what they can do next.

This example is fictional. [See both original observations and the missing-image case.](examples/report.md)

## Try it in your agent

Use a vision-capable agent. Open this repository and point it to [SKILL.md](skills/game-polish-eval/SKILL.md), or copy the complete [game-polish-eval directory](skills/game-polish-eval) into your agent's skills directory. Attach your images and ask:

> Use $game-polish-eval to review these screenshots. Cite the frame behind each score. Pick one change, say whether it affects the game or the screenshot selection, and suggest a way to test it.

For a single review you can stop here. For a comparison, keep the camera, crop, resolution and gameplay moment as close as possible. Reveal which version came first only after both are scored.

## Run a blind pair

From the repository root, with Python 3.10+ and your own PNG, JPEG or WebP files:

```sh
python skills/game-polish-eval/scripts/packet.py runs/set1 scene.png clue.png choice.png
```

1. Give one fresh vision session `runs/set1/R1.md` and the numbered frames. Give a second isolated session `R2.md` and the same frames in the same order. Do not send the folder or the other verdict. Ask each to return one line of JSON.
2. Save the responses as UTF-8 files `runs/a.jsonl` and `runs/b.jsonl`. Keep the assigned IDs. The model must report any prior knowledge of the game.
3. Validate the packet and create the report.

```sh
python skills/game-polish-eval/scripts/score.py runs/a.jsonl runs/b.jsonl --packet runs/set1 --markdown --out runs/review.md
```

The packet ID depends on the ordered image bytes. The tool rejects exact duplicates and mismatched IDs. **Copies retain image metadata and visible titles.** Check for identifying information before sharing. The scripts make no network requests. An external model will receive whatever you attach to it.

## Understand the result

Each reviewer scores four axes from 0 to 3 and cites frame numbers. A pair uses the unrounded mean. A difference of at least two points on any axis or the total, or a split across the 9-point grouping line, triggers review. A missing or informed second opinion cannot become a blind pair. Fewer than two usable frames yields no score.

Scores concern visible presentation. Sound, controls, causal simulation, enjoyment and sales require separate evidence. The code cannot prove reviewer independence, the accuracy of a visual claim or that the reviewer actually saw the assigned files.

## Run the included examples

```sh
python skills/game-polish-eval/scripts/score.py examples/round-a.jsonl examples/round-b.jsonl --markdown
python -m unittest discover -s tests -v
```

Omit the second file for a single review. Omit `--markdown` for JSONL. The output path must be new. The [two sample rounds](examples/) use fictional records and contain no game assets.
