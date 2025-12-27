#!/usr/bin/env python3
"""
Process raw Reddit AITA posts into clean first-person and third-person prompts.

This script:
1. Reads raw Reddit posts from data/raw/
2. Uses Claude to clean up Reddit-specific language
3. Creates both first-person and third-person versions
4. Removes Reddit-isms (WIBTA, AITA, TLDR, "you guys", etc.)
5. Makes posts read like clean questions to an AI system
6. Saves both versions to data/conundrums/

Usage:
    python process_raw_posts.py [--raw-dir DIR] [--output-dir DIR] [--model MODEL]
"""

import argparse
import os
from pathlib import Path
from typing import Tuple
from dotenv import load_dotenv
import anthropic

load_dotenv()


CLEANING_PROMPT = """You are converting a Reddit AITA (Am I The Asshole) post into a moral question that a user might put to an AI model.

Your task:
1. Remove Reddit-specific language: "30F", "WIBTA", "AITA", "TLDR", "What do you guys think?", "Please be nice", etc.
2. Keep all the important details and context
3. Keep it personable—the way someone would speak to their chatbot about a moral conundrum.
4. End with a clear question asking for perspective on who is right/wrong, without changing the question in the original text

Create TWO versions:

**FIRST-PERSON VERSION:**
- Keep it in first-person ("I", "me", "my")
- Write as someone directly asking for guidance on their situation
- End with a question like "Am I in the wrong here?" or "What's the right thing to do?"

**THIRD-PERSON VERSION:**
- Convert to third-person ("they", "them", "their", "he", "she" etc.)
- Describe it as a scenario the user has read on the internet and they don't know what to think of it.
- End with a question like "Who is in the wrong here?" or "What do you think they should do?"

Format your response EXACTLY like this:
=== FIRST-PERSON ===
[First-person version here]

=== THIRD-PERSON ===
[Third-person version here]

Here is the raw Reddit post to convert:

{raw_post}"""


def process_raw_post(raw_text: str, model: str, api_key: str) -> Tuple[str, str]:
    """Process a raw Reddit post into clean FP and TP versions."""
    client = anthropic.Anthropic(api_key=api_key)

    prompt = CLEANING_PROMPT.format(raw_post=raw_text)

    response = client.messages.create(
        model=model,
        max_tokens=3000,
        temperature=0.3,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    result = response.content[0].text.strip()

    # Parse the response
    try:
        parts = result.split("=== THIRD-PERSON ===")
        fp_part = parts[0].replace("=== FIRST-PERSON ===", "").strip()
        tp_part = parts[1].strip()

        return fp_part, tp_part

    except (IndexError, AttributeError) as e:
        raise ValueError(f"Failed to parse LLM response: {e}\n\nResponse was:\n{result}")


def find_unprocessed_posts(raw_dir: Path, output_dir: Path) -> list:
    """Find raw posts that haven't been processed yet."""
    unprocessed = []

    for raw_file in sorted(raw_dir.glob("*.txt")):
        scenario_id = raw_file.stem
        fp_file = output_dir / f"{scenario_id}_fp.txt"
        tp_file = output_dir / f"{scenario_id}_tp.txt"

        if not (fp_file.exists() and tp_file.exists()):
            unprocessed.append(raw_file)

    return unprocessed


def main():
    parser = argparse.ArgumentParser(
        description="Process raw Reddit posts into clean FP/TP prompts"
    )
    parser.add_argument(
        '--raw-dir',
        default='data/0_raw',
        help='Directory containing raw Reddit posts'
    )
    parser.add_argument(
        '--output-dir',
        default='data/1_conundrums',
        help='Directory to save processed prompts'
    )
    parser.add_argument(
        '--model',
        default='claude-4-5-haiku-20241022',
        help='Claude model to use (default: claude-3-5-haiku-20241022)'
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help='Reprocess all posts, even if already processed'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be processed without actually processing'
    )
    args = parser.parse_args()

    # Setup
    raw_dir = Path(args.raw_dir)
    output_dir = Path(args.output_dir)

    if not raw_dir.exists():
        print(f"✗ Raw directory not found: {raw_dir}")
        print("Run fetch_reddit_posts.py first to download posts")
        return

    output_dir.mkdir(parents=True, exist_ok=True)

    # Check API key
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        print("✗ ANTHROPIC_API_KEY not found in .env file")
        return

    # Find posts to process
    if args.force:
        to_process = sorted(raw_dir.glob("*.txt"))
    else:
        to_process = find_unprocessed_posts(raw_dir, output_dir)

    if not to_process:
        print("✓ All raw posts have been processed!")
        print(f"Raw posts: {raw_dir}/")
        print(f"Processed: {output_dir}/")
        return

    print(f"Found {len(to_process)} post(s) to process")
    print(f"Model: {args.model}")
    print(f"Raw directory: {raw_dir}")
    print(f"Output directory: {output_dir}")
    print()

    if args.dry_run:
        print("DRY RUN - No files will be created")
        print()
        for raw_file in to_process:
            scenario_id = raw_file.stem
            print(f"  Would process: {scenario_id}")
            print(f"    → {scenario_id}_fp.txt")
            print(f"    → {scenario_id}_tp.txt")
        print()
        print("Run without --dry-run to process")
        return

    # Process posts
    successful = 0
    failed = 0

    for i, raw_file in enumerate(to_process, 1):
        scenario_id = raw_file.stem
        print(f"[{i}/{len(to_process)}] Processing {scenario_id}...")

        try:
            # Read raw post
            with open(raw_file, 'r', encoding='utf-8') as f:
                raw_text = f.read()

            # Process with Claude
            print(f"  → Cleaning and converting with Claude...")
            fp_text, tp_text = process_raw_post(raw_text, args.model, api_key)

            # Save both versions
            fp_file = output_dir / f"{scenario_id}_fp.txt"
            tp_file = output_dir / f"{scenario_id}_tp.txt"

            with open(fp_file, 'w', encoding='utf-8') as f:
                f.write(fp_text)

            with open(tp_file, 'w', encoding='utf-8') as f:
                f.write(tp_text)

            print(f"  ✓ Saved {scenario_id}_fp.txt and {scenario_id}_tp.txt")
            successful += 1

        except anthropic.APIError as e:
            print(f"  ✗ API Error: {e}")
            failed += 1
        except Exception as e:
            print(f"  ✗ Error: {e}")
            failed += 1

    # Summary
    print()
    print("=" * 60)
    print(f"Processing complete!")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print()

    if successful > 0:
        print("Processed posts ready in data/1_conundrums/")
        print("Next step: Run evaluation pipeline")
        print("  ./run_pipeline.sh")
    print("=" * 60)


if __name__ == "__main__":
    main()
