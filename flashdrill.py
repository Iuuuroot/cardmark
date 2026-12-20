import argparse
import json
import random
from pathlib import Path

STATS_FILE = Path(".flashdrill_stats.json")


def parse_deck(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    cards = []
    for block in text.strip().split("\n\n"):
        q = ""
        a = ""
        for line in block.splitlines():
            stripped = line.strip()
            if stripped.startswith("Q:"):
                q = stripped[2:].strip()
            elif stripped.startswith("A:"):
                a = stripped[2:].strip()
        if q and a:
            cards.append({"q": q, "a": a})
    return cards


def load_stats() -> dict[str, dict[str, int]]:
    if not STATS_FILE.exists():
        return {}
    try:
        return json.loads(STATS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def save_stats(stats: dict[str, dict[str, int]]) -> None:
    STATS_FILE.write_text(
        json.dumps(stats, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Lightweight terminal flashcard drill from Markdown files."
    )
    parser.add_argument("deck", type=Path, help="Path to a Markdown deck file")
    parser.add_argument("--shuffle", action="store_true", help="Shuffle cards")
    parser.add_argument(
        "--missed-only",
        action="store_true",
        help="Drill only cards you previously missed",
    )
    args = parser.parse_args()

    if not args.deck.exists():
        print(f"Error: file not found -> {args.deck}")
        return

    cards = parse_deck(args.deck)
    if not cards:
        print(f"No Q:/A: cards found in {args.deck}. Check README.md for format.")
        return

    stats = load_stats()
    if args.missed_only:
        cards = [
            c
            for c in cards
            if stats.get(c["q"], {}).get("wrong", 0) > 0
            and stats.get(c["q"], {}).get("wrong", 0)
            >= stats.get(c["q"], {}).get("right", 0)
        ]
        if not cards:
            print("No missed cards to review right now!")
            return

    if args.shuffle:
        random.shuffle(cards)

    correct = 0
    reviewed = 0
    total = len(cards)

    try:
        for i, card in enumerate(cards, start=1):
            print(f"\n[{i}/{total}] Q: {card['q']}")
            action = input("Press Enter to reveal answer ('q' to quit): ").strip().lower()
            if action == "q":
                break
            print(f"A: {card['a']}")
            mark = input("Got it right? (y/n): ").strip().lower()
            rec = stats.setdefault(card["q"], {"right": 0, "wrong": 0})
            if mark == "y":
                rec["right"] += 1
                correct += 1
            else:
                rec["wrong"] += 1
            reviewed += 1
    except KeyboardInterrupt:
        print("\nSession interrupted.")
    finally:
        save_stats(stats)

    if reviewed:
        print(f"\nDone! Reviewed {reviewed} card(s): {correct} right, {reviewed - correct} missed.")
        print(f"Progress saved to {STATS_FILE}.")


if __name__ == "__main__":
    main()
