# md-flashdrill

A zero-dependency Python CLI tool that turns plain Markdown `Q:/A:` notes into interactive terminal flashcard drills with local missed-card tracking.

## Why?
Most flashcard apps require heavy desktop clients, accounts, or proprietary formats. `md-flashdrill` works directly on version-controlled Markdown files using only the Python standard library.

## Usage

```bash
# Run a deck
python flashdrill.py sample_deck.md

# Shuffle card order
python flashdrill.py sample_deck.md --shuffle

# Review only previously missed cards
python flashdrill.py sample_deck.md --missed-only
Q: Your question here
A: Your answer here
Multi-line code block answers

Tag filtering (#topic)

CSV / Anki-friendly export
