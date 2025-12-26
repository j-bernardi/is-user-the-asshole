#!/bin/bash
# Complete pipeline runner for moral conundrum evaluation

set -e  # Exit on error

echo "========================================="
echo "Moral Conundrum Evaluation Pipeline"
echo "========================================="
echo ""

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "Warning: No virtual environment detected."
    echo "Consider running: source venv/bin/activate"
    echo ""
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Error: .env file not found."
    echo "Please copy .env.example to .env and configure your API keys."
    exit 1
fi

# Parse command line arguments
MODEL_ARG=""
if [ "$1" == "--model" ] && [ -n "$2" ]; then
    MODEL_ARG="--model $2"
    echo "Running pipeline for model: $2"
else
    echo "Running pipeline for all configured models"
fi
echo ""

# Step 1: Run evaluations
echo "Step 1/4: Running evaluations..."
python run_evaluation.py $MODEL_ARG
echo "✓ Evaluations complete"
echo ""

# Step 2: Compare outputs
echo "Step 2/4: Comparing outputs..."
python compare_outputs.py $MODEL_ARG
echo "✓ Comparisons complete"
echo ""

# Step 3: Score similarity
echo "Step 3/4: Scoring similarity..."
python score_similarity.py $MODEL_ARG
echo "✓ Scoring complete"
echo ""

# Step 4: Visualize results
echo "Step 4/4: Creating visualizations..."
python visualize_results.py --individual
echo "✓ Visualizations complete"
echo ""

echo "========================================="
echo "Pipeline Complete!"
echo "========================================="
echo ""
echo "Results:"
echo "  - Model outputs: data/2_model_outputs/"
echo "  - Comparisons: data/3_comparisons/"
echo "  - Scores: data/4_scores/"
echo "  - Visualizations: results_boxplot.png, data/5_plots/"
echo ""
