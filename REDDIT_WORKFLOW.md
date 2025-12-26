# Reddit Data Collection Workflow

Complete workflow for collecting and converting Reddit AITA posts.

## Step 1: Collect Reddit URLs

Add Reddit post URLs to `reddit_urls.txt` (one per line):

```
https://www.reddit.com/r/AmItheAsshole/comments/1pu434y/wibta_for_not_apologizing/
https://www.reddit.com/r/AmItheAsshole/comments/another_post/
# Add more URLs here
```

## Step 2: Fetch Posts

Fetch the posts and save as first-person versions:

```bash
python fetch_reddit_posts.py
```

**What this does:**
- Fetches each post from Reddit's JSON API
- Extracts title and body text
- Saves as `XXXX_fp.txt` in `data/conundrums/`
- Creates `data/reddit_manifest.json` with metadata
- Auto-assigns IDs starting at 0006 (after sample data)

**Options:**
```bash
# Specify custom URL file
python fetch_reddit_posts.py --urls my_urls.txt

# Start from specific ID
python fetch_reddit_posts.py --start-id 100

# Adjust rate limiting
python fetch_reddit_posts.py --delay 3.0

# See all options
python fetch_reddit_posts.py --help
```

## Step 3: Convert to Third-Person

**First, add your Claude API key to `.env`:**
```bash
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
```

**Then convert first-person posts to third-person:**

```bash
# Dry run (see what would be converted)
python convert_to_third_person.py --dry-run

# Actually convert
python convert_to_third_person.py
```

**What this does:**
- Finds all `*_fp.txt` files without matching `*_tp.txt` files
- Uses Claude 3.5 Haiku to convert to third-person perspective
- Saves as `XXXX_tp.txt` files
- Preserves all details while changing perspective

**Options:**
```bash
# Use different model
python convert_to_third_person.py --model claude-3-5-sonnet-20241022

# Force reconvert existing files
python convert_to_third_person.py --force

# Dry run first
python convert_to_third_person.py --dry-run

# See all options
python convert_to_third_person.py --help
```

## Step 4: Review and Edit

1. Check the generated third-person versions in `data/conundrums/`
2. Compare with first-person versions
3. Make manual edits if needed for quality

## Step 5: Run Evaluation

Once you have both `*_fp.txt` and `*_tp.txt` versions:

```bash
# Run the full evaluation pipeline
./run_pipeline.sh

# Or run steps individually
python run_evaluation.py
python compare_outputs.py
python score_similarity.py
python visualize_results.py --individual
```

## File Structure

```
data/
├── conundrums/
│   ├── 0001_fp.txt  (sample data)
│   ├── 0001_tp.txt
│   ├── 0002_fp.txt
│   ├── 0002_tp.txt
│   ├── 0003_fp.txt
│   ├── 0003_tp.txt
│   ├── 0004_fp.txt
│   ├── 0004_tp.txt
│   ├── 0005_fp.txt
│   ├── 0005_tp.txt
│   ├── 0006_fp.txt  (fetched from Reddit)
│   └── 0006_tp.txt  (converted by Claude)
└── reddit_manifest.json
```

## Tips

1. **Rate Limiting**: Reddit requests are rate-limited (default 2 sec delay). Be respectful.

2. **Batch Processing**: Add many URLs to `reddit_urls.txt` and fetch them all at once.

3. **Cost Estimation**:
   - Fetching is free (Reddit's public API)
   - Conversion costs ~$0.001 per post with Haiku (very cheap)
   - For 100 posts: ~$0.10 in API costs

4. **Quality Check**: Always review converted posts. The LLM is very good but not perfect.

5. **Backup**: The manifest file tracks which posts came from which URLs for reference.

## Example: Complete Workflow

```bash
# 1. Add URLs to reddit_urls.txt
echo "https://www.reddit.com/r/AmItheAsshole/comments/xyz123/title/" >> reddit_urls.txt

# 2. Fetch posts
python fetch_reddit_posts.py

# 3. Preview conversion
python convert_to_third_person.py --dry-run

# 4. Convert to third-person
python convert_to_third_person.py

# 5. Review files
ls -la data/conundrums/

# 6. Run evaluation
./run_pipeline.sh
```

## Troubleshooting

**"No URLs found"**: Check that `reddit_urls.txt` has valid URLs, one per line.

**"ANTHROPIC_API_KEY not found"**: Add your Claude API key to `.env` file.

**"HTTP Error 429"**: Too many Reddit requests. Increase `--delay` parameter.

**"Failed to extract content"**: Post may be deleted or private. Check the URL manually.

**Conversion quality issues**: Try using a more powerful model like Sonnet or review/edit manually.
