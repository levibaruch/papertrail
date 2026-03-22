# papertrail

This project converts a folder of academic PDFs into plain text and then uses Claude to verify the factual claims made in a target paper against its cited references.

## What this project does

1. **`pdf_to_text.py`** — Converts a folder of PDFs to `.txt` files using PyMuPDF
2. **`factcheck.py`** — Reads a main paper and a folder of reference `.txt` files, sends everything to Claude with prompt caching on the reference corpus, and streams a structured fact-check report

## Typical workflow

```
my_papers/
├── main_paper.pdf       ← paper whose claims you want to verify
├── reference_a.pdf
├── reference_b.pdf
└── ...

# Step 1: convert to text
python pdf_to_text.py my_papers/

# Step 2: fact-check
python factcheck.py my_papers/plaintext/main_paper.txt my_papers/plaintext/ report.md
```

## What to check when fact-checking

When verifying claims you should:

- Find the **exact passage** in the reference that the claim is based on
- Check **all numbers** (sample sizes, percentages, counts) against the source
- Watch for **denominator confusion** — e.g. "26% of acquired datasets" vs "26% estimated across the full sample"
- Watch for **cross-paper contamination** — figures from a comparison study accidentally attributed to the focal paper
- Check that **quoted text** matches the source verbatim (or note paraphrase vs direct quote)
- Note if a cited paper is **not in the reference folder** and mark CANNOT VERIFY
- Flag **likely typos** in the source paper (e.g. "did respond" that should be "did not respond")
- Check whether an example cited as illustrating X actually illustrates X, not Y

## Output format

The report uses this structure per claim:

```
**[Author(s) (Year)] — [brief claim summary]**
- Verdict: ACCURATE / SLIGHTLY INACCURATE / INACCURATE / CANNOT VERIFY
- Details: [what the source actually says; quote where relevant]
```

Followed by a `## Missing Papers` section listing all papers cited in the main paper but not found in the reference folder.

## Notes

- The reference corpus is prompt-cached to reduce cost on repeated runs against the same corpus
- Adaptive thinking is enabled — Claude will reason carefully before giving verdicts
- If the total input exceeds ~180K tokens, the script warns you; consider splitting into batches
- `ANTHROPIC_API_KEY` must be set in the environment
