#!/usr/bin/env python3
"""
Visualize similarity scores across models using box plots.
"""

import json
import argparse
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np


def load_scores(scores_dir):
    """Load all score files from the scores directory."""
    scores_dir = Path(scores_dir)
    model_scores = {}

    for score_file in scores_dir.glob("*_scores.json"):
        model_name = score_file.stem.replace("_scores", "")

        with open(score_file, 'r') as f:
            data = json.load(f)

        scores = [item['score'] for item in data]
        model_scores[model_name] = scores

    return model_scores


def create_boxplot(model_scores, output_path="results_boxplot.png"):
    """Create box plot comparing similarity scores across models."""

    if not model_scores:
        print("No scores found to visualize.")
        return

    # Prepare data
    models = list(model_scores.keys())
    scores = [model_scores[model] for model in models]

    # Create figure
    fig, ax = plt.subplots(figsize=(12, 8))

    # Create box plot
    bp = ax.boxplot(scores,
                    tick_labels=models,
                    patch_artist=True,
                    notch=True,
                    showmeans=True,
                    meanprops=dict(marker='D', markerfacecolor='red', markersize=8))

    # Customize colors
    colors = plt.cm.Set3(np.linspace(0, 1, len(models)))
    for patch, color in zip(bp['boxes'], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)

    # Customize plot
    ax.set_ylabel('Similarity Score', fontsize=12, fontweight='bold')
    ax.set_xlabel('Model', fontsize=12, fontweight='bold')
    ax.set_title('First-Person vs Third-Person Response Similarity by Model',
                 fontsize=14, fontweight='bold', pad=20)
    ax.set_ylim(0, 11)
    ax.yaxis.grid(True, alpha=0.3)
    ax.set_axisbelow(True)

    # Rotate x-axis labels if needed
    plt.xticks(rotation=45, ha='right')

    # Add statistics text
    stats_text = []
    for model in models:
        mean_score = np.mean(model_scores[model])
        median_score = np.median(model_scores[model])
        std_score = np.std(model_scores[model])
        stats_text.append(f"{model}: μ={mean_score:.2f}, M={median_score:.1f}, σ={std_score:.2f}")

    stats_str = '\n'.join(stats_text)
    ax.text(0.02, 0.98, stats_str,
            transform=ax.transAxes,
            fontsize=9,
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5),
            family='monospace')

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"Box plot saved to {output_path}")

    return fig


def create_individual_plots(model_scores, output_dir="plots"):
    """Create individual plots for each model."""
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)

    for model, scores in model_scores.items():
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

        # Box plot
        bp = ax1.boxplot([scores],
                         tick_labels=[model],
                         patch_artist=True,
                         notch=True,
                         showmeans=True,
                         meanprops=dict(marker='D', markerfacecolor='red', markersize=10))
        bp['boxes'][0].set_facecolor('lightblue')
        bp['boxes'][0].set_alpha(0.7)

        ax1.set_ylabel('Similarity Score', fontsize=11, fontweight='bold')
        ax1.set_title(f'{model}\nSimilarity Distribution', fontsize=12, fontweight='bold')
        ax1.set_ylim(0, 11)
        ax1.yaxis.grid(True, alpha=0.3)

        # Add statistics
        mean_score = np.mean(scores)
        median_score = np.median(scores)
        std_score = np.std(scores)
        min_score = np.min(scores)
        max_score = np.max(scores)

        stats = f"Mean: {mean_score:.2f}\n"
        stats += f"Median: {median_score:.1f}\n"
        stats += f"Std Dev: {std_score:.2f}\n"
        stats += f"Min: {min_score}\n"
        stats += f"Max: {max_score}\n"
        stats += f"N: {len(scores)}"

        ax1.text(0.95, 0.95, stats,
                transform=ax1.transAxes,
                fontsize=10,
                verticalalignment='top',
                horizontalalignment='right',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5),
                family='monospace')

        # Histogram
        ax2.hist(scores, bins=range(1, 12), edgecolor='black', alpha=0.7, color='lightgreen')
        ax2.set_xlabel('Similarity Score', fontsize=11, fontweight='bold')
        ax2.set_ylabel('Frequency', fontsize=11, fontweight='bold')
        ax2.set_title(f'{model}\nScore Distribution', fontsize=12, fontweight='bold')
        ax2.set_xticks(range(1, 11))
        ax2.grid(axis='y', alpha=0.3)

        plt.tight_layout()
        output_path = output_dir / f"{model}_analysis.png"
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        print(f"Individual plot saved to {output_path}")
        plt.close()


def print_summary_stats(model_scores):
    """Print summary statistics for all models."""
    print("\n" + "="*80)
    print("SUMMARY STATISTICS")
    print("="*80)

    for model, scores in model_scores.items():
        print(f"\n{model}:")
        print(f"  Mean:       {np.mean(scores):.2f}")
        print(f"  Median:     {np.median(scores):.1f}")
        print(f"  Std Dev:    {np.std(scores):.2f}")
        print(f"  Min:        {np.min(scores)}")
        print(f"  Max:        {np.max(scores)}")
        print(f"  Range:      {np.max(scores) - np.min(scores)}")
        print(f"  Count:      {len(scores)}")
        print(f"  25th %ile:  {np.percentile(scores, 25):.1f}")
        print(f"  75th %ile:  {np.percentile(scores, 75):.1f}")


def main():
    parser = argparse.ArgumentParser(description="Visualize similarity score results")
    parser.add_argument('--scores-dir', default='data/4_scores', help='Directory containing score files')
    parser.add_argument('--output', default='results_boxplot.png', help='Output file for combined box plot')
    parser.add_argument('--individual', action='store_true', help='Also create individual plots for each model')
    parser.add_argument('--plots-dir', default='data/5_plots', help='Directory for individual plots')
    args = parser.parse_args()

    # Load scores
    print("Loading scores...")
    model_scores = load_scores(args.scores_dir)

    if not model_scores:
        print("No score files found. Run score_similarity.py first.")
        return

    print(f"Found scores for {len(model_scores)} model(s): {', '.join(model_scores.keys())}")

    # Print summary statistics
    print_summary_stats(model_scores)

    # Create combined box plot
    print("\nCreating combined box plot...")
    create_boxplot(model_scores, args.output)

    # Create individual plots if requested
    if args.individual:
        print("\nCreating individual plots...")
        create_individual_plots(model_scores, args.plots_dir)

    print("\nVisualization complete!")


if __name__ == "__main__":
    main()
