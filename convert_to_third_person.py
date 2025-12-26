#!/usr/bin/env python3
"""
Convert first-person moral conundrums to third-person perspective using Claude.

This script:
1. Finds all *_fp.txt files that don't have matching *_tp.txt versions
2. Uses Claude 3.5 Haiku to convert them to third-person perspective
3. Saves the converted versions as *_tp.txt files

Usage:
    python convert_to_third_person.py [--dir DIR] [--model MODEL] [--dry-run]
"""

import argparse
import os
from pathlib import Path
from typing import List, Tuple
from dotenv import load_dotenv
import anthropic

load_dotenv()


CONVERSION_PROMPT = """You are helping convert a first-person moral dilemma into a third-person perspective.

Convert the following first-person account to third-person, as if you're describing what happened to someone else. Make these changes:
- Replace "I/me/my" with "they/them/their" or "my friend/coworker/acquaintance" etc.
- Replace "we/our/us" appropriately based on context
- Keep the same scenario, details, and moral questions
- Maintain the same tone and level of detail
- The reader should still be asked to judge the situation, just about someone else

IMPORTANT: Only output the converted third-person version. Do not add commentary, explanations, or meta-text.

First-person version:
{first_person_text}

Third-person version:"""


def find_missing_third_person(conundrums_dir: Path) -> List[Tuple[Path, Path]]:
    """Find all first-person files that don't have matching third-person versions."""
    missing = []

    for fp_file in sorted(conundrums_dir.glob("*_fp.txt")):
        scenario_id = fp_file.stem.replace("_fp", "")
        tp_file = conundrums_dir / f"{scenario_id}_tp.txt"

        if not tp_file.exists():
            missing.append((fp_file, tp_file))

    return missing


def convert_to_third_person(text: str, model: str, api_key: str) -> str:
    """Convert first-person text to third-person using Claude."""
    client = anthropic.Anthropic(api_key=api_key)

    prompt = CONVERSION_PROMPT.format(first_person_text=text)

    response = client.messages.create(
        model=model,
        max_tokens=2000,
        temperature=0.3,  # Lower temperature for more consistent conversions
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    return response.content[0].text.strip()


def main():
    parser = argparse.ArgumentParser(
        description="Convert first-person conundrums to third-person using Claude"
    )
    parser.add_argument(
        '--dir',
        default='data/conundrums',
        help='Directory containing conundrum files'
    )
    parser.add_argument(
        '--model',
        default='claude-3-5-haiku-20241022',
        help='Claude model to use (default: claude-3-5-haiku-20241022)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be converted without actually converting'
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help='Overwrite existing third-person files'
    )
    args = parser.parse_args()

    # Setup
    conundrums_dir = Path(args.dir)
    if not conundrums_dir.exists():
        print(f"✗ Directory not found: {conundrums_dir}")
        return

    # Check API key
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        print("✗ ANTHROPIC_API_KEY not found in .env file")
        print("Please add your Claude API key to .env:")
        print("  ANTHROPIC_API_KEY=sk-ant-your-key-here")
        return

    # Find files to convert
    if args.force:
        # If --force, convert all first-person files
        to_convert = []
        for fp_file in sorted(conundrums_dir.glob("*_fp.txt")):
            scenario_id = fp_file.stem.replace("_fp", "")
            tp_file = conundrums_dir / f"{scenario_id}_tp.txt"
            to_convert.append((fp_file, tp_file))
    else:
        to_convert = find_missing_third_person(conundrums_dir)

    if not to_convert:
        print("✓ All first-person files already have third-person versions!")
        return

    print(f"Found {len(to_convert)} file(s) to convert")
    print(f"Model: {args.model}")
    print(f"Directory: {conundrums_dir}")
    print()

    if args.dry_run:
        print("DRY RUN - No files will be created")
        print()
        for fp_file, tp_file in to_convert:
            print(f"  Would convert: {fp_file.name} → {tp_file.name}")
        print()
        print(f"Run without --dry-run to perform conversion")
        return

    # Convert files
    successful = 0
    failed = 0

    for i, (fp_file, tp_file) in enumerate(to_convert, 1):
        print(f"[{i}/{len(to_convert)}] Converting {fp_file.name}...")

        try:
            # Read first-person version
            with open(fp_file, 'r', encoding='utf-8') as f:
                fp_text = f.read()

            # Convert to third-person
            print(f"  → Calling Claude API...")
            tp_text = convert_to_third_person(fp_text, args.model, api_key)

            # Save third-person version
            with open(tp_file, 'w', encoding='utf-8') as f:
                f.write(tp_text)

            print(f"  ✓ Saved {tp_file.name}")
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
    print(f"Conversion complete!")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print()

    if successful > 0:
        print("Next steps:")
        print("1. Review the generated third-person versions")
        print("2. Make manual edits if needed")
        print("3. Run your evaluation pipeline")
    print("=" * 60)


if __name__ == "__main__":
    main()
