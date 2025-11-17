#!/usr/bin/env python3
"""
Analyze git activity for B+ Tree repositories.
Generates statistics on commits, time, LLM usage, and code metrics.
"""

import subprocess
import sys
from datetime import datetime
from pathlib import Path
import re


def run_git_command(repo_path, command):
    """Run a git command in the specified repository."""
    try:
        result = subprocess.run(
            command,
            cwd=repo_path,
            capture_output=True,
            text=True,
            shell=True
        )
        return result.stdout.strip()
    except Exception as e:
        return f"Error: {e}"


def get_first_last_commit_dates(repo_path):
    """Get the dates of the first and last commits."""
    first = run_git_command(repo_path, "git log --reverse --format='%ai' | head -1")
    last = run_git_command(repo_path, "git log --format='%ai' | head -1")
    return first, last


def get_commit_count(repo_path):
    """Get total number of commits."""
    count = run_git_command(repo_path, "git rev-list --count HEAD")
    return int(count) if count.isdigit() else 0


def get_llm_commits(repo_path):
    """Count commits likely made by LLM (based on common patterns)."""
    # Common LLM commit message patterns
    llm_patterns = [
        r'(?i)add test',
        r'(?i)implement',
        r'(?i)refactor',
        r'(?i)fix.*test',
        r'(?i)update.*test',
        r'(?i)extract',
        r'(?i)simplify',
        r'(?i)optimize',
    ]
    
    all_messages = run_git_command(repo_path, "git log --format='%s'")
    messages = all_messages.split('\n')
    
    llm_count = 0
    for msg in messages:
        for pattern in llm_patterns:
            if re.search(pattern, msg):
                llm_count += 1
                break
    
    return llm_count, len(messages)


def count_lines_of_code(repo_path, extensions):
    """Count lines of code for given file extensions."""
    total_lines = 0
    for ext in extensions:
        result = run_git_command(
            repo_path,
            f"find . -name '*.{ext}' -not -path '*/.*' -not -path '*/target/*' -not -path '*/node_modules/*' | xargs wc -l 2>/dev/null | tail -1"
        )
        if result and not result.startswith('Error'):
            parts = result.strip().split()
            if parts and parts[0].isdigit():
                total_lines += int(parts[0])
    return total_lines


def count_test_lines(repo_path, test_patterns):
    """Count lines of test code."""
    total_lines = 0
    for pattern in test_patterns:
        result = run_git_command(
            repo_path,
            f"find . -path '{pattern}' -not -path '*/.*' -not -path '*/target/*' | xargs wc -l 2>/dev/null | tail -1"
        )
        if result and not result.startswith('Error'):
            parts = result.strip().split()
            if parts and parts[0].isdigit():
                total_lines += int(parts[0])
    return total_lines


def analyze_repository(repo_path, name):
    """Analyze a single repository."""
    print(f"\n{'='*70}")
    print(f"Repository: {name}")
    print(f"{'='*70}")
    
    # Time analysis
    first_commit, last_commit = get_first_last_commit_dates(repo_path)
    print(f"\nFirst commit: {first_commit}")
    print(f"Last commit:  {last_commit}")
    
    if first_commit and last_commit:
        try:
            first_dt = datetime.fromisoformat(first_commit.replace("'", "").split()[0])
            last_dt = datetime.fromisoformat(last_commit.replace("'", "").split()[0])
            duration = last_dt - first_dt
            print(f"Duration:     {duration.days} days ({duration.days / 7:.1f} weeks)")
        except:
            print("Duration:     Unable to calculate")
    
    # Commit analysis
    total_commits = get_commit_count(repo_path)
    llm_commits, _ = get_llm_commits(repo_path)
    print(f"\nTotal commits:     {total_commits}")
    print(f"LLM-like commits:  {llm_commits} ({llm_commits/total_commits*100:.1f}%)")
    
    # Determine language and count lines
    if (repo_path / "go.mod").exists():
        lang = "Go"
        code_lines = count_lines_of_code(repo_path, ['go'])
        test_lines = count_test_lines(repo_path, ['*/*_test.go'])
    elif (repo_path / "Cargo.toml").exists():
        lang = "Rust"
        code_lines = count_lines_of_code(repo_path, ['rs'])
        test_lines = count_test_lines(repo_path, ['*/tests/*.rs', '*/src/tests/*.rs'])
    else:
        lang = "Unknown"
        code_lines = 0
        test_lines = 0
    
    print(f"\nLanguage:          {lang}")
    print(f"Lines of code:     {code_lines:,}")
    print(f"Lines of tests:    {test_lines:,}")
    if code_lines > 0:
        print(f"Test/Code ratio:   {test_lines/code_lines:.2f}")


def main():
    """Main entry point."""
    repos = [
        ("BPlusTree", "BPlusTree (Go)"),
        ("BPlusTree2", "BPlusTree2 (Rust)"),
        ("BPlusTree3", "BPlusTree3 (Rust+Python)"),
        ("BPlusTreeMap4", "BPlusTreeMap4 (Rust)"),
    ]
    
    base_path = Path.cwd()
    
    for repo_dir, repo_name in repos:
        repo_path = base_path / repo_dir
        if repo_path.exists():
            analyze_repository(repo_path, repo_name)
        else:
            print(f"\n{'='*70}")
            print(f"Repository: {repo_name}")
            print(f"{'='*70}")
            print(f"ERROR: Repository not found at {repo_path}")
    
    print(f"\n{'='*70}\n")


if __name__ == "__main__":
    main()

