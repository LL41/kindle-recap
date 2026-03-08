# KindleRecap

Review and quiz yourself on your Kindle highlights.

## Setup

1. Install [Calibre](https://calibre-ebook.com) (used for USB sync)
2. Connect your Kindle via USB and unlock it
3. Close Calibre fully, then run:

```bash
~/Claude/KindleRecap/kindle-sync.sh
```

This copies `My Clippings.txt` from your Kindle to `~/kindle/clippings.txt`.

## Usage

```
/kindle-recap              # browse all books
/kindle-recap Endurance    # recap a specific book
/kindle-recap-quiz Endurance
```

Quiz results are saved to `~/Claude/KindleRecap/quizzes/`.

## Files

| File | Purpose |
|---|---|
| `kindle.py` | CLI — parses clippings, extracts highlights, fetches book context |
| `kindle-sync.sh` | Syncs clippings from a connected Kindle via Calibre |
| `quizzes/` | Saved quiz transcripts |
