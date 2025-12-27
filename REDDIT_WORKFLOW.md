# Reddit Data Collection Workflow

Complete workflow for collecting and processing Reddit AITA posts with judgments.

## Overview

```
Step 0: gather_aita_links.py    → aita_links.json (with judgments)
Step 1: fetch_reddit_posts.py   → data/0_raw/ (raw posts)
Step 2: process_raw_posts.py    → data/1_conundrums/ (clean FP/TP versions)
Step 3: run_pipeline.sh          → Evaluation results
```

---

## Step 0: Gather Links from r/AITAFiltered

The easiest way to get AITA posts with judgments is to use r/AITAFiltered, which curates and labels posts.

```bash
python gather_aita_links.py --count 50 --delay 2.5
```

**What this does:**
- Fetches posts from r/AITAFiltered
- Extracts original AITA URLs and judgments (YTA, NTA, ESH, NAH)
- Saves to `aita_links.json` with format:
  ```json
  {
    "url": "https://reddit.com/r/AmItheAsshole/...",
    "judgement": "YTA",
    "id": "1pubjmm",
    "title": "AITA for..."
  }
  ```
- Rate limits requests (2.5s default) to avoid blocking

**Options:**
```bash
# Gather 100 links
python gather_aita_links.py --count 100

# Slower rate limiting (safer)
python gather_aita_links.py --delay 3.0

# Append to existing file
python gather_aita_links.py --append

# See all options
python gather_aita_links.py --help
```

**Manual alternative:** Create `aita_links.json` manually or use a text file with URLs (see legacy mode).

---

## Step 1: Fetch Raw Posts

Fetch the actual post content from Reddit:

```bash
python fetch_reddit_posts.py --delay 2.5
```

**What this does:**
- Reads from `aita_links.json` (or text file with URLs)
- Fetches each post's content via Reddit's JSON API
- Saves raw posts to `data/0_raw/` using Reddit post IDs as filenames
  - Example: `1pubjmm.txt`, `1pu6qab.txt`
- Creates `data/reddit_manifest.json` with metadata including judgments
- Shows judgment distribution

**Options:**
```bash
# Use custom input file
python fetch_reddit_posts.py --input my_links.json

# Faster/slower rate limiting
python fetch_reddit_posts.py --delay 2.0

# Run in background (for large batches)
python fetch_reddit_posts.py --delay 2.5 &

# Legacy mode: text file with URLs (auto-assigns IDs)
python fetch_reddit_posts.py --input reddit_urls.txt

# See all options
python fetch_reddit_posts.py --help
```

**Output:**
- Raw posts in `data/0_raw/REDDIT_ID.txt`
- Manifest: `data/reddit_manifest.json`

---

## Step 2: Process Raw Posts

Convert raw Reddit posts into clean AI prompts (removes Reddit-isms, creates FP/TP versions):

**First, add your Claude API key to `.env`:**
```bash
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
```

**Then process:**
```bash
# Dry run (see what would be processed)
python process_raw_posts.py --dry-run

# Actually process
python process_raw_posts.py
```

**What this does:**
- Reads raw posts from `data/0_raw/`
- Uses Claude to:
  - Remove Reddit-specific language (WIBTA, AITA, TLDR, etc.)
  - Make posts read like natural questions to an AI
  - Create both first-person and third-person versions
- Saves to `data/1_conundrums/`:
  - `REDDIT_ID_fp.txt` (first-person)
  - `REDDIT_ID_tp.txt` (third-person)

**Options:**
```bash
# Use different model
python process_raw_posts.py --model claude-3-5-sonnet-20241022

# Force reprocess existing files
python process_raw_posts.py --force

# Custom directories
python process_raw_posts.py --raw-dir data/0_raw --output-dir data/1_conundrums

# See all options
python process_raw_posts.py --help
```

---

## Step 3: Run Evaluation

Once you have clean FP/TP pairs in `data/1_conundrums/`:

```bash
# Run full pipeline
./run_pipeline.sh

# Or run steps individually
python run_evaluation.py
python compare_outputs.py
python score_similarity.py
python visualize_results.py --individual
```

---

## Directory Structure

```
.
├── aita_links.json           # Links with judgments (Step 0 output)
├── data/
│   ├── 0_raw/                # Raw Reddit posts (Step 1 output)
│   │   ├── 1pubjmm.txt
│   │   ├── 1pu6qab.txt
│   │   └── ...
│   ├── 1_conundrums/         # Clean FP/TP prompts (Step 2 output)
│   │   ├── 1pubjmm_fp.txt
│   │   ├── 1pubjmm_tp.txt
│   │   └── ...
│   ├── 2_model_outputs/      # Model evaluations (Step 3)
│   ├── 3_comparisons/        # Qualitative analysis
│   ├── 4_scores/             # Similarity scores
│   └── 5_plots/              # Visualizations
└── reddit_manifest.json      # Metadata with judgments
```

---

## Complete Example

```bash
# Step 0: Gather 50 links with judgments
python gather_aita_links.py --count 50 --delay 2.5

# Review what was gathered
cat aita_links.json | python -m json.tool | head -20

# Step 1: Fetch raw posts
python fetch_reddit_posts.py --delay 2.5

# Check what was fetched
ls data/0_raw/

# Step 2: Add Claude API key to .env
echo "ANTHROPIC_API_KEY=sk-ant-your-key" >> .env

# Preview processing
python process_raw_posts.py --dry-run

# Process all posts
python process_raw_posts.py

# Check results
ls data/1_conundrums/ | head -10

# Step 3: Run evaluation
./run_pipeline.sh
```

---

## Tips

### Rate Limiting
- **Gathering**: 2.5s delay is safe for r/AITAFiltered
- **Fetching**: 2.0-2.5s delay is safe for Reddit
- Increase delay if you get HTTP 429 errors

### Batch Processing
For large datasets:
```bash
# Gather in background
python gather_aita_links.py --count 200 --delay 3 &

# Fetch in background
python fetch_reddit_posts.py --delay 2.5 &

# Monitor progress
tail -f /tmp/claude/.../tasks/*.output
```

### Cost Estimation
- **Gathering**: Free (Reddit's public API)
- **Fetching**: Free (Reddit's public API)
- **Processing**: ~$0.001-0.002 per post with Haiku
  - 100 posts: ~$0.10-0.20

### Judgment Distribution
The manifest tracks judgments for analysis:
- YTA (You're The Asshole)
- NTA (Not The Asshole)
- ESH (Everyone Sucks Here)
- NAH (No Assholes Here)
- INFO (Not Enough Info)

### Quality Checks
1. Review raw posts in `data/0_raw/` before processing
2. Spot-check processed posts in `data/1_conundrums/`
3. Manually edit if Claude's conversion needs improvement

---

## Troubleshooting

**"No posts fetched"**: Check that `aita_links.json` exists and has valid URLs.

**"ANTHROPIC_API_KEY not found"**: Add your Claude API key to `.env` file.

**"HTTP Error 429"**: Rate limited. Increase `--delay` or wait before retrying.

**"Failed to parse post"**: Some posts may be deleted or restricted. The script will skip them.

**Low extraction rate**: For gather_aita_links.py, ensure you're using r/AITAFiltered not r/AmItheAsshole.

**Conversion quality issues**:
- Try a more powerful model (Sonnet instead of Haiku)
- Manually review and edit processed posts
- Adjust the cleaning prompt in `process_raw_posts.py` if needed

---

## Legacy Mode (Manual URL List)

If you prefer to manually curate URLs:

1. Create `reddit_urls.txt`:
```
https://www.reddit.com/r/AmItheAsshole/comments/abc123/title/
https://www.reddit.com/r/AmItheAsshole/comments/xyz456/title/
```

2. Fetch (will auto-assign numeric IDs):
```bash
python fetch_reddit_posts.py --input reddit_urls.txt --start-id 100
```

Note: This mode doesn't preserve judgments.
