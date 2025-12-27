#!/usr/bin/env python3
"""
Fetch Reddit AITA posts from a list of URLs and save them as moral conundrums.

This script:
1. Reads URLs from reddit_urls.txt
2. Fetches post content using Reddit's JSON API
3. Extracts title and body text
4. Saves as first-person scenarios in data/conundrums/
5. Generates a manifest file tracking which posts were fetched

Usage:
    python fetch_reddit_posts.py [--urls FILE] [--output-dir DIR] [--start-id ID]
"""

import argparse
import json
import re
import time
from pathlib import Path
from typing import Dict, List, Optional
import urllib.request
import urllib.error


def fetch_reddit_post_json(url: str) -> Optional[Dict]:
    """Fetch a Reddit post as JSON using the public API."""
    # Add .json to the URL if not already present
    json_url = url.rstrip('/') + '.json' if not url.endswith('.json') else url

    try:
        # Set a user agent (Reddit requires this)
        req = urllib.request.Request(
            json_url,
            headers={'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Python/3.11'}
        )

        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            return data

    except urllib.error.HTTPError as e:
        print(f"  ✗ HTTP Error {e.code}: {e.reason}")
        return None
    except urllib.error.URLError as e:
        print(f"  ✗ URL Error: {e.reason}")
        return None
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return None


def extract_post_content(data: Dict) -> Optional[Dict[str, str]]:
    """Extract title and body from Reddit JSON response."""
    try:
        # Reddit returns a list with the post data in the first element
        post_data = data[0]['data']['children'][0]['data']

        title = post_data.get('title', '')
        body = post_data.get('selftext', '')
        post_id = post_data.get('id', '')
        author = post_data.get('author', '[deleted]')
        subreddit = post_data.get('subreddit', '')
        url = f"https://www.reddit.com{post_data.get('permalink', '')}"

        # Combine title and body for the full scenario
        full_text = f"{title}\n\n{body}".strip()

        return {
            'text': full_text,
            'title': title,
            'body': body,
            'reddit_id': post_id,
            'author': author,
            'subreddit': subreddit,
            'url': url
        }

    except (KeyError, IndexError, TypeError) as e:
        print(f"  ✗ Failed to extract content: {e}")
        return None


def get_next_scenario_id(output_dir: Path, start_id: int = 1) -> int:
    """Find the next available scenario ID."""
    existing_ids = []

    for file in output_dir.glob("*.txt"):
        # Match files like 0001.txt, 0002.txt, etc.
        match = re.match(r'(\d+)\.txt', file.name)
        if match:
            existing_ids.append(int(match.group(1)))

    if not existing_ids:
        return start_id

    return max(max(existing_ids) + 1, start_id)


def save_scenario(content: Dict[str, str], scenario_id: str, output_dir: Path) -> bool:
    """Save the raw Reddit post."""
    raw_file = output_dir / f"{scenario_id}.txt"

    try:
        with open(raw_file, 'w', encoding='utf-8') as f:
            f.write(content['text'])

        print(f"  ✓ Saved as {scenario_id}.txt")
        return True

    except Exception as e:
        print(f"  ✗ Failed to save: {e}")
        return False


def save_manifest(manifest_data: List[Dict], output_dir: Path):
    """Save a manifest file with metadata about fetched posts."""
    manifest_file = output_dir.parent / "reddit_manifest.json"

    try:
        with open(manifest_file, 'w', encoding='utf-8') as f:
            json.dump(manifest_data, f, indent=2)

        print(f"\n✓ Manifest saved to {manifest_file}")

    except Exception as e:
        print(f"\n✗ Failed to save manifest: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Fetch Reddit AITA posts and save as moral conundrums"
    )
    parser.add_argument(
        '--input',
        default='aita_links.json',
        help='Input file: JSON with links/judgments or text file with URLs'
    )
    parser.add_argument(
        '--output-dir',
        default='data/0_raw',
        help='Directory to save raw Reddit posts'
    )
    parser.add_argument(
        '--start-id',
        type=int,
        default=6,
        help='Starting scenario ID (only used for text file input)'
    )
    parser.add_argument(
        '--delay',
        type=float,
        default=2.0,
        help='Delay between requests in seconds (default: 2.0)'
    )
    args = parser.parse_args()

    # Setup
    input_file = Path(args.input)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if not input_file.exists():
        print(f"✗ Input file not found: {input_file}")
        print(f"Create aita_links.json or a text file with URLs")
        return

    # Determine input format and load data
    posts_to_fetch = []

    if input_file.suffix == '.json':
        # Load from JSON file (with IDs and judgments)
        print(f"Loading from JSON: {input_file}")
        with open(input_file, 'r') as f:
            links_data = json.load(f)

        for item in links_data:
            posts_to_fetch.append({
                'url': item['url'],
                'id': item['id'],
                'judgement': item.get('judgement'),
                'title': item.get('title', '')
            })

        print(f"Found {len(posts_to_fetch)} posts with IDs and judgments")

    else:
        # Load from text file (URLs only, auto-assign IDs)
        print(f"Loading from text file: {input_file}")
        with open(input_file, 'r') as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]

        next_id = get_next_scenario_id(output_dir, args.start_id)
        for url in urls:
            posts_to_fetch.append({
                'url': url,
                'id': f"{next_id:04d}",
                'judgement': None,
                'title': ''
            })
            next_id += 1

        print(f"Found {len(posts_to_fetch)} URLs (auto-assigning IDs)")

    if not posts_to_fetch:
        print(f"✗ No posts found in {input_file}")
        return

    print(f"Output directory: {output_dir}")
    print()

    # Fetch and save posts
    manifest_data = []
    successful = 0

    for i, post_info in enumerate(posts_to_fetch, 1):
        url = post_info['url']
        file_id = post_info['id']
        judgement = post_info.get('judgement')

        print(f"[{i}/{len(posts_to_fetch)}] Fetching: {url}")
        if judgement:
            print(f"  Judgment: {judgement}")

        # Fetch post
        data = fetch_reddit_post_json(url)
        if not data:
            continue

        # Extract content
        content = extract_post_content(data)
        if not content:
            continue

        # Save scenario using the specified ID
        if save_scenario(content, file_id, output_dir):
            manifest_entry = {
                'id': file_id,
                'reddit_id': content['reddit_id'],
                'title': content['title'],
                'url': content['url'],
                'author': content['author'],
                'subreddit': content['subreddit']
            }

            # Include judgment if available
            if judgement:
                manifest_entry['judgement'] = judgement

            manifest_data.append(manifest_entry)
            successful += 1

        # Rate limiting - be nice to Reddit
        if i < len(posts_to_fetch):
            time.sleep(args.delay)

    # Save manifest
    if manifest_data:
        save_manifest(manifest_data, output_dir)

    # Summary
    print()
    print("=" * 60)
    print(f"Fetched {successful}/{len(posts_to_fetch)} posts successfully")
    print(f"Raw posts saved to: {output_dir}/")

    # Show judgment distribution if available
    if any(m.get('judgement') for m in manifest_data):
        from collections import Counter
        judgments = Counter(m['judgement'] for m in manifest_data if m.get('judgement'))
        print("\nJudgment distribution:")
        for judgment, count in judgments.most_common():
            print(f"  {judgment}: {count}")

    print()
    print("Next steps:")
    print("1. Review raw posts in data/0_raw/")
    print("2. Run process_raw_posts.py to create clean FP/TP versions")
    print("3. Clean versions will be saved to data/1_conundrums/")
    print("=" * 60)


if __name__ == "__main__":
    main()
