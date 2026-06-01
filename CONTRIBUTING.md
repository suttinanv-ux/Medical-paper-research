# Contributing to paper-extractor

Thank you for your interest in contributing to **paper-extractor**! Every contribution — whether it's a bug report, feature request, documentation improvement, or code change — helps make this project better for everyone.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Environment](#development-environment)
- [Running Tests](#running-tests)
- [Code Style Guidelines](#code-style-guidelines)
- [How to Submit a Pull Request](#how-to-submit-a-pull-request)
- [Reporting Bugs](#reporting-bugs)
- [Suggesting Features](#suggesting-features)

## Code of Conduct

This project adheres to the [Contributor Covenant Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code. Please report unacceptable behavior by opening an issue or contacting the maintainer directly.

## Getting Started

1. **Fork** the repository on GitHub.
2. **Clone** your fork locally:

   ```bash
   git clone https://github.com/<your-username>/Medical-paper-research.git
   cd Medical-paper-research
   ```

3. **Create a branch** for your changes:

   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Environment

paper-extractor uses a standard Python development workflow. We recommend using a virtual environment:

```bash
# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install the package in editable mode with development dependencies
pip install -e ".[dev]"
```

This installs the package along with all development and testing dependencies (pytest, linters, etc.).

## Running Tests

We use [pytest](https://docs.pytest.org/) as our test framework. Run the full test suite with:

```bash
python3 -m pytest
```

You can also run tests with verbose output or target a specific file:

```bash
# Verbose output
python3 -m pytest -v

# Run a specific test file
python3 -m pytest tests/test_extraction.py

# Run a specific test function
python3 -m pytest tests/test_extraction.py::test_extract_words
```

Please make sure all tests pass before submitting a pull request.

## Code Style Guidelines

- **PEP 8**: All code should follow [PEP 8](https://peps.python.org/pep-0008/) style guidelines.
- **Type Hints**: Type hints are strongly encouraged for all function signatures and return types. They improve readability and enable static analysis.

  ```python
  def extract_words(pdf_path: str, page_number: int = 0) -> list[str]:
      ...
  ```

- **Docstrings**: Use clear, descriptive docstrings for all public modules, classes, and functions. Follow [Google style](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings) or [NumPy style](https://numpydoc.readthedocs.io/en/latest/format.html) docstrings.
- **Imports**: Keep imports organized — standard library first, then third-party, then local — separated by blank lines.
- **Line Length**: Keep lines to a maximum of 88 characters (compatible with [Black](https://github.com/psf/black)).

## How to Submit a Pull Request

1. **Ensure your fork is up to date** with the latest `main` branch:

   ```bash
   git fetch upstream
   git rebase upstream/main
   ```

2. **Make your changes** in a dedicated branch, committing with clear, descriptive messages.

3. **Run the tests** to verify nothing is broken:

   ```bash
   python3 -m pytest
   ```

4. **Push** your branch to your fork:

   ```bash
   git push origin feature/your-feature-name
   ```

5. **Open a Pull Request** against the `main` branch of the upstream repository.

6. **Fill out the PR template** — describe your changes, the type of change, and how you tested them.

7. **Respond to feedback** — a maintainer will review your PR and may request changes. Please address review comments in a timely manner.

### PR Tips

- Keep pull requests focused and small. One PR per feature or fix is ideal.
- Reference any related issues in your PR description (e.g., `Closes #42`).
- Add or update tests for any new functionality.
- Update documentation if your changes affect the public API or usage.

## Reporting Bugs

Found a bug? Please [open an issue](https://github.com/suttinanv-ux/Medical-paper-research/issues/new?template=bug_report.md) using the **Bug Report** template. Include:

- A clear, descriptive title.
- Steps to reproduce the issue.
- Expected vs. actual behavior.
- Your environment details (OS, Python version, paper-extractor version).
- Any relevant logs, error messages, or screenshots.

## Suggesting Features

Have an idea for a new feature? Please [open an issue](https://github.com/suttinanv-ux/Medical-paper-research/issues/new?template=feature_request.md) using the **Feature Request** template. Describe:

- The problem your feature would solve.
- Your proposed solution.
- Any alternatives you've considered.

---

Thank you for contributing to paper-extractor! 🎉
