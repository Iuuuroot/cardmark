# Contributing

Thanks for your interest in md-flashdrill!

## Ground rules

- **Zero dependencies.** Everything must run on the Python 3.9+ standard
  library alone. Please don't add runtime dependencies.
- **Backwards compatibility.** `python flashdrill.py deck.md
  [--shuffle] [--missed-only]` and existing deck files must keep working.
- **Tests for new behavior.** Parser, scheduling, filtering and export
  changes should come with unittest coverage.

## Development

```bash
git clone https://github.com/Iuuuroot/md-flashdrill.git
cd md-flashdrill

# Run the test suite
python3 -m unittest discover -s tests -v

# Try it out
python3 flashdrill.py sample_deck.md --check
python3 flashdrill.py examples/ --list-tags
```

## Pull requests

1. Keep changes focused — one feature or fix per PR.
2. Update `README.md` (both the English and 繁體中文版 sections) and
   `CHANGELOG.md` when behavior changes.
3. Make sure the full test suite passes before submitting.

## Reporting bugs

Include the deck snippet that triggers the problem (or run
`flashdrill your-deck.md --check` and paste the output), your Python
version, and the exact command you ran.
