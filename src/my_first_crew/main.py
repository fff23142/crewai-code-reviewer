#!/usr/bin/env python
import json
import os
import sys
import warnings
from datetime import datetime

from my_first_crew.crew import MyFirstCrew

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")


def run():
    """Run the crew."""
    inputs = {
        "topic": "Code Review",
        "current_year": str(datetime.now().year),
    }
    try:
        result = MyFirstCrew().crew().kickoff(inputs=inputs)
        return result
    except Exception as e:
        raise Exception(f"An error occurred while running the crew: {e}")


def run_pr_review():
    """
    Run the crew in PR review mode.
    Reads PR context from environment variables for CI integration.
    """
    pr_number = os.environ.get("PR_NUMBER", "unknown")
    pr_title = os.environ.get("PR_TITLE", "unknown")

    inputs = {
        "topic": f"PR Review — PR #{pr_number}: {pr_title}",
        "current_year": str(datetime.now().year),
        "mode": "pr_review",
    }
    try:
        result = MyFirstCrew().crew().kickoff(inputs=inputs)
        return result
    except Exception as e:
        raise Exception(f"An error occurred while running PR review: {e}")


def train():
    """Train the crew for a given number of iterations."""
    inputs = {
        "topic": "Code Review",
        "current_year": str(datetime.now().year),
    }
    try:
        MyFirstCrew().crew().train(
            n_iterations=int(sys.argv[1]), filename=sys.argv[2], inputs=inputs
        )
    except Exception as e:
        raise Exception(f"An error occurred while training the crew: {e}")


def replay():
    """Replay the crew execution from a specific task."""
    try:
        MyFirstCrew().crew().replay(task_id=sys.argv[1])
    except Exception as e:
        raise Exception(f"An error occurred while replaying the crew: {e}")


def test():
    """Test the crew execution and returns the results."""
    inputs = {
        "topic": "Code Review",
        "current_year": str(datetime.now().year),
    }
    try:
        MyFirstCrew().crew().test(
            n_iterations=int(sys.argv[1]), eval_llm=sys.argv[2], inputs=inputs
        )
    except Exception as e:
        raise Exception(f"An error occurred while testing the crew: {e}")


def run_with_trigger():
    """Run the crew with trigger payload."""
    if len(sys.argv) < 2:
        raise Exception("No trigger payload provided. Please provide JSON payload as argument.")

    try:
        trigger_payload = json.loads(sys.argv[1])
    except json.JSONDecodeError:
        raise Exception("Invalid JSON payload provided as argument")

    inputs = {
        "crewai_trigger_payload": trigger_payload,
        "topic": "Code Review",
        "current_year": str(datetime.now().year),
    }
    try:
        result = MyFirstCrew().crew().kickoff(inputs=inputs)
        return result
    except Exception as e:
        raise Exception(f"An error occurred while running the crew with trigger: {e}")
