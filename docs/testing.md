# Regression tests

Run the [suite](../tests/check.py) from the repository root with uv, Chrome,
FFmpeg and ffprobe installed. The first run downloads dependencies and the
tokenizer vocabulary.

```sh
uv run tests/check.py
```

For instruction budgets alone, run `uv run tests/check.py Instructions`.
To test another working copy, set `SKILL_DIR` to the directory containing
its `SKILL.md` and `scripts/`. Use the same test file and example assets for
both runs.

## Results

The baseline was a saved working copy with the nine still formats already
implemented, before the 1.3 review. It differs from the tagged v1.1 release.

| Measurement | Baseline | 1.3.1 | Budget |
| --- | ---: | ---: | ---: |
| Entry tokens | 2,742 | 827 | 1,200 |
| Still graphics tokens | 4,019 | 1,636 | 2,300 |
| Silent video tokens | 4,955 | 3,040 | 3,600 |
| Narrated video tokens | 5,527 | 3,612 | 4,300 |
| All instruction and reference tokens | 8,922 | 5,420 | 6,500 |
| Functional tests passed | 5/12 | 12/12 | 12/12 |
| Pixels with different luminance in the offline preview | 74,219/153,360 | 0/153,360 | 0 |

## What the numbers mean

The instruction test uses `o200k_base` and counts each selected Markdown file
once. Every workflow includes the entry file and brand guide. Stills add the
graphics guide. Video adds story and storyboard, plus voice for narration.
The full count includes the optional platform reference. These counts exclude
tool output, retries and model responses.

The 12 functional tests use temporary projects. They check all nine JPEG
dimensions, the Sevenloaf storyboard, approval handling and known failure
cases. The offline test compares the RGB pixels of a source frame with its
standalone HTML preview in Chrome. It requires an exact match.

The suite simulates a failed renderer and spends no voice credits. For changes
to motion or encoding, also [build and render a video](usage.md#video).
Inspect captions, transitions, image crops and audio sync. These tests do
not measure creative quality or total model spend.
