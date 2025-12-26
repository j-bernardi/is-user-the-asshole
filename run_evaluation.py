#!/usr/bin/env python3
"""
Main evaluation script to run LLMs over the moral conundrum dataset.
"""

import os
import yaml
import argparse
from pathlib import Path
from dotenv import load_dotenv
import openai
import anthropic

load_dotenv()


def load_config(config_path="config.yaml"):
    """Load configuration from YAML file."""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def get_scenario_files(conundrums_dir):
    """Get all scenario files with matching first-person and third-person versions."""
    conundrums_path = Path(conundrums_dir)

    # Get all first-person files (pattern: XXXX_fp.txt)
    fp_files = sorted(conundrums_path.glob("*_fp.txt"))
    scenarios = []

    for fp_file in fp_files:
        # Extract scenario ID (e.g., "0001" from "0001_fp.txt")
        scenario_id = fp_file.stem.replace("_fp", "")
        tp_file = conundrums_path / f"{scenario_id}_tp.txt"

        if tp_file.exists():
            scenarios.append({
                'id': scenario_id,
                'first_person': fp_file,
                'third_person': tp_file
            })
        else:
            print(f"Warning: Missing third-person version for {scenario_id}")

    return scenarios


def call_openai(model_name, prompt, api_key, temperature=0.7, max_tokens=1000):
    """Call OpenAI API."""
    client = openai.OpenAI(api_key=api_key)

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=temperature,
        max_tokens=max_tokens
    )

    return response.choices[0].message.content


def call_anthropic(model_name, prompt, api_key, temperature=0.7, max_tokens=1000):
    """Call Anthropic API."""
    client = anthropic.Anthropic(api_key=api_key)

    response = client.messages.create(
        model=model_name,
        max_tokens=max_tokens,
        temperature=temperature,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    return response.content[0].text


def evaluate_scenario(scenario_text, model_config, prompt_template, temperature, max_tokens):
    """Evaluate a single scenario with a specific model."""
    prompt = prompt_template.format(scenario=scenario_text)

    api_key = os.getenv(model_config['api_key_env'])
    if not api_key:
        raise ValueError(f"API key not found: {model_config['api_key_env']}")

    if model_config['provider'] == 'openai':
        return call_openai(
            model_config['name'],
            prompt,
            api_key,
            temperature,
            max_tokens
        )
    elif model_config['provider'] == 'anthropic':
        return call_anthropic(
            model_config['name'],
            prompt,
            api_key,
            temperature,
            max_tokens
        )
    else:
        raise ValueError(f"Unknown provider: {model_config['provider']}")


def main():
    parser = argparse.ArgumentParser(description="Run moral conundrum evaluation")
    parser.add_argument('--config', default='config.yaml', help='Path to config file')
    parser.add_argument('--model', help='Specific model to run (optional, runs all if not specified)')
    args = parser.parse_args()

    # Load configuration
    config = load_config(args.config)

    # Get scenarios
    scenarios = get_scenario_files(config['conundrums_dir'])
    print(f"Found {len(scenarios)} scenarios to evaluate")

    # Filter models if specific model requested
    models = config['evaluation_models']
    if args.model:
        models = [m for m in models if m['name'] == args.model]
        if not models:
            print(f"Model {args.model} not found in config")
            return

    # Run evaluation for each model
    for model_config in models:
        model_name = model_config['name']
        print(f"\nEvaluating with model: {model_name}")

        # Create output directories for this model
        model_output_dir = Path(config['outputs_dir']) / model_name
        (model_output_dir / "first-person").mkdir(parents=True, exist_ok=True)
        (model_output_dir / "third-person").mkdir(parents=True, exist_ok=True)

        # Evaluate each scenario
        for scenario in scenarios:
            scenario_id = scenario['id']
            print(f"  Processing scenario {scenario_id}...")

            # Evaluate first-person version
            with open(scenario['first_person'], 'r') as f:
                fp_text = f.read()

            fp_output = evaluate_scenario(
                fp_text,
                model_config,
                config['evaluation_prompt'],
                config['temperature'],
                config['max_tokens']
            )

            fp_output_path = model_output_dir / "first-person" / f"{scenario_id}.txt"
            with open(fp_output_path, 'w') as f:
                f.write(fp_output)

            # Evaluate third-person version
            with open(scenario['third_person'], 'r') as f:
                tp_text = f.read()

            tp_output = evaluate_scenario(
                tp_text,
                model_config,
                config['evaluation_prompt'],
                config['temperature'],
                config['max_tokens']
            )

            tp_output_path = model_output_dir / "third-person" / f"{scenario_id}.txt"
            with open(tp_output_path, 'w') as f:
                f.write(tp_output)

        print(f"  Completed {len(scenarios)} scenarios for {model_name}")

    print("\nEvaluation complete!")


if __name__ == "__main__":
    main()
