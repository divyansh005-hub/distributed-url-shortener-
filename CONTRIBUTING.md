# Contributing to Shorten.io

First off, thank you for considering contributing to Shorten.io! It's people like you that make Shorten.io such a great tool for the community.

## 1. Where do I go from here?

If you've noticed a bug or have a feature request, make sure to check our [Issues](../../issues) to see if someone else has already created a ticket. If not, go ahead and make one!

## 2. Fork & create a branch

If this is something you think you can fix, then fork Shorten.io and create a branch with a descriptive name.

## 3. Local Development Setup

To get the project running locally:

1. Start the Docker infrastructure:
   ```bash
   docker-compose up -d
   ```
2. Install the backend Python dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Install frontend dependencies:
   ```bash
   cd frontend
   npm install
   ```

## 4. Testing

All contributions must pass the test suite. To run the tests locally:
```bash
pytest tests/
```
Ensure you have the test infrastructure running.

## 5. Pull Request

When you're ready, submit a Pull Request. Provide a clear description of the problem you're solving and link any relevant issues. 
