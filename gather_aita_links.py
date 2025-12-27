#!/usr/bin/env python3
"""
Gather AITA post links from r/AITAFiltered with their judgments.

This script:
1. Fetches posts from r/AITAFiltered
2. Extracts the original AITA post URL and judgment
3. Rate limits to avoid being blocked (2-3 seconds between requests)
4. Saves to a JSON file

Usage:
    python gather_aita_links.py [--count 50] [--output FILE] [--delay 2.5]
"""

import argparse
import json
import time
import re
from pathlib import Path
from typing import List, Dict, Optional
import urllib.request
import urllib.error


def fetch_subreddit_posts(subreddit: str, limit: int = 50, delay: float = 2.5) -> List[Dict]:
    """
    Fetch posts from a subreddit using Reddit's JSON API.

    Args:
        subreddit: Subreddit name (e.g., 'AITAFiltered')
        limit: Number of posts to fetch
        delay: Delay between requests in seconds

    Returns:
        List of post dictionaries
    """
    posts = []
    after = None
    base_url = f"https://www.reddit.com/r/{subreddit}/new.json"

    user_agent = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Python/3.11 AITA Research Tool'

    while len(posts) < limit:
        # Build URL with pagination
        url = base_url
        params = []
        if after:
            params.append(f"after={after}")
        params.append(f"limit=100")  # Reddit's max per request

        if params:
            url = f"{url}?{'&'.join(params)}"

        print(f"Fetching... ({len(posts)}/{limit} posts collected)")

        try:
            req = urllib.request.Request(url, headers={'User-Agent': user_agent})

            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode())

            children = data['data']['children']
            after = data['data']['after']

            if not children:
                print("No more posts available")
                break

            posts.extend(children)

            # Check if we have enough or if there's no more pages
            if len(posts) >= limit or not after:
                break

            # Rate limiting - be nice to Reddit
            print(f"  Waiting {delay}s before next request...")
            time.sleep(delay)

        except urllib.error.HTTPError as e:
            print(f"HTTP Error {e.code}: {e.reason}")
            if e.code == 429:  # Too Many Requests
                print("Rate limited! Waiting 60s...")
                time.sleep(60)
                continue
            break
        except Exception as e:
            print(f"Error: {e}")
            break

    return posts[:limit]


def extract_aita_info(post_data: Dict) -> Optional[Dict[str, str]]:
    """
    Extract AITA URL and judgment from a crosspost.

    Args:
        post_data: Reddit post data

    Returns:
        Dict with 'url', 'judgement', and 'id', or None if not valid
    """
    try:
        data = post_data['data']

        # AITAFiltered posts are crossposts - get the original AITA post
        if 'crosspost_parent_list' not in data or not data['crosspost_parent_list']:
            return None

        parent = data['crosspost_parent_list'][0]

        # Get the flair from the parent post (original AITA post)
        flair = parent.get('link_flair_text') or ''

        # Map Reddit's flair text to standard judgment codes
        flair_mapping = {
            'Asshole': 'YTA',
            'Not the A-hole': 'NTA',
            'Everyone Sucks': 'ESH',
            'No A-holes here': 'NAH',
            'Not Enough Info': 'INFO'
        }

        judgment = None
        for flair_text, code in flair_mapping.items():
            if flair_text.lower() in flair.lower():
                judgment = code
                break

        # Fallback: try to find judgment code directly in flair
        if not judgment:
            for tag in ['YTA', 'NTA', 'ESH', 'NAH', 'INFO']:
                if tag in flair.upper():
                    judgment = tag
                    break

        if not judgment:
            return None

        # Get URL and ID from parent post
        url = f"https://www.reddit.com{parent['permalink']}"
        post_id = parent['id']  # Use the parent's ID (the original AITA post ID)
        title = parent.get('title', '')

        return {
            'url': url,
            'judgement': judgment,
            'id': post_id,
            'title': title
        }

    except (KeyError, TypeError, IndexError) as e:
        # Silently skip - most posts won't match
        return None


def main():
    parser = argparse.ArgumentParser(
        description="Gather AITA links from r/AITAFiltered with judgments"
    )
    parser.add_argument(
        '--count',
        type=int,
        default=50,
        help='Number of links to gather (default: 50)'
    )
    parser.add_argument(
        '--output',
        default='aita_links.json',
        help='Output JSON file (default: aita_links.json)'
    )
    parser.add_argument(
        '--delay',
        type=float,
        default=2.5,
        help='Delay between requests in seconds (default: 2.5)'
    )
    parser.add_argument(
        '--append',
        action='store_true',
        help='Append to existing file instead of overwriting'
    )
    args = parser.parse_args()

    print("=" * 60)
    print("AITA Link Gatherer")
    print("=" * 60)
    print(f"Target: {args.count} posts")
    print(f"Output: {args.output}")
    print(f"Rate limit: {args.delay}s between requests")
    print()

    # Fetch posts
    print("Fetching posts from r/AITAFiltered...")
    posts = fetch_subreddit_posts('AITAFiltered', args.count * 2, args.delay)

    if not posts:
        print("No posts fetched!")
        return

    print(f"\nFetched {len(posts)} raw posts")
    print("Extracting AITA links and judgments...")

    # Extract AITA info
    aita_links = []
    for post in posts:
        info = extract_aita_info(post)
        if info:
            aita_links.append(info)
            print(f"  ✓ {info['judgement']}: {info['title'][:60]}...")

    print(f"\nExtracted {len(aita_links)} valid AITA links")

    # Load existing if appending
    existing = []
    if args.append and Path(args.output).exists():
        with open(args.output, 'r') as f:
            existing = json.load(f)
        print(f"Loaded {len(existing)} existing links")

        # Deduplicate by URL
        existing_urls = {item['url'] for item in existing}
        new_links = [link for link in aita_links if link['url'] not in existing_urls]
        aita_links = existing + new_links
        print(f"Added {len(new_links)} new unique links")

    # Save to file
    with open(args.output, 'w') as f:
        json.dump(aita_links, f, indent=2)

    print()
    print("=" * 60)
    print(f"Saved {len(aita_links)} links to {args.output}")

    # Show judgment distribution
    from collections import Counter
    judgments = Counter(link['judgement'] for link in aita_links)
    print("\nJudgment distribution:")
    for judgment, count in judgments.most_common():
        print(f"  {judgment}: {count}")

    print()
    print("Next steps:")
    print("1. Review aita_links.json")
    print("2. Add URLs to reddit_urls.txt:")
    print("   python -c \"import json; links = json.load(open('aita_links.json')); ")
    print("   [print(l['url']) for l in links]\" > reddit_urls.txt")
    print("3. Run fetch_reddit_posts.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
