"""Compatibility entry point for local replay scripts."""

from system_one_arcade.clash.replay import DECKS, main, rebuild

__all__ = ["DECKS", "main", "rebuild"]

if __name__ == "__main__":
    main()
