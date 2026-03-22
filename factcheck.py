#!/usr/bin/env python3
"""
factcheck.py — Verify claims in a paper against its cited references using Claude.

Usage:
    python factcheck.py <main_paper.txt> <references_dir> [output.md]

Arguments:
    main_paper.txt   Plain-text version of the paper whose claims you want to check
    references_dir   Folder of .txt reference files (produced by pdf_to_text.py)
    output.md        Where to write the report (default: factcheck_report.md)

Requirements:
    pip install anthropic
    export ANTHROPIC_API_KEY=...
"""

import sys
import os
import anthropic
from pathlib import Path

MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """\
You are an expert academic fact-checker. You will be given:
1. A MAIN PAPER whose claims you must verify
2. A set of REFERENCE FILES — the papers cited in the main paper

Your job:
- Read the main paper carefully and identify every factual claim that cites a specific source
- For each claim, find the corresponding reference file and verify whether the claim is accurate
- Classify each claim as: ACCURATE / SLIGHTLY INACCURATE / INACCURATE / CANNOT VERIFY
- If inaccurate, quote what the source actually says
- At the end, list all cited papers that are missing from the provided references

Format your output as markdown with clear sections per cited paper.
Use this structure for each claim:

**[Author(s) (Year)] — [brief claim summary]**
- Verdict: ACCURATE / SLIGHTLY INACCURATE / INACCURATE / CANNOT VERIFY
- Details: [what the source actually says; quote where relevant]

End with a ## Missing Papers section listing everything cited but not available.\
"""


def load_references(references_dir: Path) -> dict[str, str]:
    """Load all .txt files from the references directory."""
    refs = {}
    for txt_file in sorted(references_dir.glob("*.txt")):
        content = txt_file.read_text(encoding="utf-8", errors="replace")
        refs[txt_file.name] = content
    return refs


def build_messages(main_paper: str, references: dict[str, str]) -> list[dict]:
    """Build the messages list with prompt caching on the reference corpus."""
    # Assemble the reference corpus as a single cached block
    ref_corpus = "\n\n".join(
        f"=== FILE: {name} ===\n{content}"
        for name, content in references.items()
    )

    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": "# REFERENCE FILES\n\nThe following are the reference papers available for verification:\n\n"
                            + ref_corpus,
                    "cache_control": {"type": "ephemeral"},  # cache the large reference corpus
                },
                {
                    "type": "text",
                    "text": "# MAIN PAPER\n\nPlease fact-check all claims in this paper against the references above:\n\n"
                            + main_paper,
                },
            ],
        }
    ]


def estimate_tokens(char_count: int) -> int:
    """Rough estimate: ~4 chars per token."""
    return char_count // 4


def factcheck(main_paper_path: Path, references_dir: Path, output_path: Path) -> None:
    main_paper = main_paper_path.read_text(encoding="utf-8", errors="replace")
    references = load_references(references_dir)

    if not references:
        print(f"No .txt files found in: {references_dir}")
        sys.exit(1)

    print(f"Main paper:  {main_paper_path.name}")
    print(f"References:  {len(references)} files from '{references_dir}'")

    # Rough size check
    total_chars = len(main_paper) + sum(len(v) for v in references.values())
    approx_tokens = estimate_tokens(total_chars)
    print(f"Approx tokens: ~{approx_tokens:,} (200K context limit)")
    if approx_tokens > 180_000:
        print("WARNING: input may exceed context window — consider using fewer references.")

    print("\nSending to Claude (streaming)...\n")
    print("=" * 60)

    client = anthropic.Anthropic()
    messages = build_messages(main_paper, references)
    report_parts = []

    with client.messages.stream(
        model=MODEL,
        max_tokens=8192,
        thinking={"type": "adaptive"},
        system=SYSTEM_PROMPT,
        messages=messages,
    ) as stream:
        for event in stream:
            if event.type == "content_block_delta":
                if event.delta.type == "text_delta":
                    print(event.delta.text, end="", flush=True)
                    report_parts.append(event.delta.text)

        final = stream.get_final_message()

    print("\n" + "=" * 60)

    report = "".join(report_parts)
    output_path.write_text(report, encoding="utf-8")
    print(f"\nReport saved to: {output_path}")
    print(f"Input tokens:  {final.usage.input_tokens:,}")
    print(f"Output tokens: {final.usage.output_tokens:,}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    main_paper_path = Path(sys.argv[1])
    references_dir = Path(sys.argv[2])
    output_path = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("factcheck_report.md")

    if not main_paper_path.is_file():
        print(f"Error: '{main_paper_path}' is not a file.")
        sys.exit(1)
    if not references_dir.is_dir():
        print(f"Error: '{references_dir}' is not a directory.")
        sys.exit(1)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY environment variable not set.")
        sys.exit(1)

    factcheck(main_paper_path, references_dir, output_path)
