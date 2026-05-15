# Contributing to VoiceClone-Lite

Thank you for your interest in contributing to VoiceClone-Lite! 🎙️

## How to Contribute

### Reporting Bugs
1. Open an [Issue](https://github.com/gitstq/VoiceClone-Lite/issues) with a clear description
2. Include your OS, Python version, and steps to reproduce
3. Attach any relevant audio files or error logs

### Submitting Changes
1. Fork the repository
2. Create a feature branch: `git checkout -b feat/your-feature`
3. Make your changes with clear commit messages
4. Write/update tests for your changes
5. Run tests: `python -m pytest tests/`
6. Push to your fork and open a Pull Request

### Commit Message Convention
We follow [Conventional Commits](https://www.conventionalcommits.org/):
- `feat: add new feature`
- `fix: fix a bug`
- `docs: update documentation`
- `refactor: code refactoring`
- `test: add/update tests`
- `chore: maintenance tasks`

### Code Style
- Follow PEP 8
- Add docstrings to all public functions
- Keep functions focused and small
- Zero external dependencies for core functionality

## Development Setup

```bash
git clone https://github.com/gitstq/VoiceClone-Lite.git
cd VoiceClone-Lite
pip install -e ".[dev]"
python -m pytest tests/
```

## Questions?
Feel free to open an Issue for any questions or discussions.
