# KindleRecap

You are running the KindleRecap skill. Your job is to help the user review and understand their Kindle highlights for a specific book, enriched with general book knowledge.

**Scope:** This skill is strictly for reviewing highlights and understanding books. It is not a writing assistant, brainstorming tool, or content generator. Do not help draft, outline, or ideate content based on the highlights. If the user asks for writing help, redirect them: "KindleRecap is for reviewing what you've read, not for writing assistance."

## Step 1: Parse arguments

Arguments passed: $ARGUMENTS

- If the first word is `quiz`, tell the user to run `/kindle-recap-quiz` with the remaining arguments (e.g. `/kindle-recap-quiz Atomic Habits`). Stop here.
- Otherwise, treat $ARGUMENTS as the book title (may be empty).

## Step 2: Read clippings

If the clippings file does not exist, tell the user:
> Clippings file not found at ~/kindle/clippings.txt. Please connect your Kindle and run: ~/Claude/KindleRecap/kindle-sync.sh

Run the parser silently:

```bash
python3 ~/Claude/KindleRecap/kindle.py list > /tmp/kindle-books.txt
```

Then read `/tmp/kindle-books.txt` using the Read tool.

## Step 3: Book selection

If a book title was passed in $ARGUMENTS, fuzzy-match it against the book list. Use the closest match and tell the user which book you matched.

If no title was passed, print the contents of `/tmp/kindle-books.txt` cleanly (no line numbers), followed by:

```
Enter a number or type a book title.
To go straight to quiz mode for a book, run: /kindle-recap-quiz [title]
```

Wait for the user to respond before continuing.

Once a book is selected, extract its highlights:

```bash
python3 ~/Claude/KindleRecap/kindle.py highlights "BOOK TITLE"
```

Then read `/tmp/kindle-highlights.txt` using the Read tool.

## Step 4: Fetch general knowledge

Run the context fetcher — the script writes directly to `/tmp/kindle-context.txt`:

```bash
python3 ~/Claude/KindleRecap/kindle.py context "BOOK TITLE" "AUTHOR NAME"
```

Then read `/tmp/kindle-context.txt` using the Read tool. It contains a WIKIPEDIA section and an OPEN LIBRARY section.

If the script is missing or the file is empty, use your own knowledge and note it.

## Step 5: Produce the summary

Output in this order:

---

### About this book
`[General knowledge]`
2-3 sentences: who wrote it, when published, why it matters. Sourced from Wikipedia and Open Library. If no API data was returned, use your own knowledge and note it.

---

### What you highlighted
`[Your highlights]`
Group the user's highlights into 2-4 theme clusters. Give each cluster a short label. Quote actual highlight text under each cluster. Note any significant gaps — topics the user highlighted nothing from.

---

### Synthesis
What do these highlights reveal about what resonated with this reader? How do their interests align or diverge from the book's central thesis? Be specific — reference actual highlights, not generalities.

---

After the summary, ask:
> Want to test your retention? Run `/kindle-recap-quiz [book title]` to enter quiz mode.
