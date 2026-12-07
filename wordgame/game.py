"""Pure game rules for Word Chain: no Flask, no database.

Each link shows a clue and the answer's first letter. The player has 3 guesses
at level 1 (words 1-3), 2 at level 2 (words 4-6) and 1 from word 7 on.
The next answer starts with the last letter of the one just solved, so the
words form a chain (APPLE -> EAGLE -> EARTH -> H...). Using up a word's guesses
ends the chain, and so does pressing End chain; the score is how many links were solved.

A hint reveals the answer's last letter (so you can see where the chain goes
next) and costs one guess, the "hints cost a try" idea from issue #1.
"""

from dataclasses import dataclass, field

WORD_LENGTH = 5
GUESSES_PER_LINK = 3  # at level 1
WORDS_PER_LEVEL = 3
MAX_LEVEL = 3


def level_for(link_number: int) -> int:
    """Words 1-3 are level 1, 4-6 level 2, 7 and on level 3."""
    return min(1 + (link_number - 1) // WORDS_PER_LEVEL, MAX_LEVEL)


def guesses_for(link_number: int) -> int:
    """The chain gets harder as it grows: 3, then 2, then 1 guess per word.

    Added after Shree's review (issue #4): the same difficulty every time got boring.
    """
    return GUESSES_PER_LINK + 1 - level_for(link_number)


class InvalidGuess(ValueError):
    """The guess can't be judged; it must not use up a guess."""


def normalize(guess: str, allowed: set[str] | frozenset[str], first_letter: str) -> str:
    """Clean a submitted guess, or raise InvalidGuess with a reason to show."""
    word = (guess or "").strip().lower()
    if len(word) != WORD_LENGTH or not word.isalpha() or not word.isascii():
        raise InvalidGuess(f"Enter a {WORD_LENGTH}-letter word using A–Z.")
    if not word.startswith(first_letter):
        raise InvalidGuess(f"This link's word starts with {first_letter.upper()}.")
    if word not in allowed:
        raise InvalidGuess(f"“{word.upper()}” isn't in the dictionary. Try another real word.")
    return word


@dataclass
class Link:
    """One word in the chain and what the player did on it."""

    word: str
    guesses: list[str] = field(default_factory=list)
    hinted: bool = False
    allowed: int = GUESSES_PER_LINK  # guesses for this word; older saves default to 3

    @property
    def solved(self) -> bool:
        return bool(self.guesses) and self.guesses[-1] == self.word

    @property
    def tries_used(self) -> int:
        return len(self.guesses) + int(self.hinted)

    @property
    def failed(self) -> bool:
        return not self.solved and self.tries_used >= self.allowed

    @property
    def tries_left(self) -> int:
        return max(self.allowed - self.tries_used, 0)

    def as_dict(self) -> dict:
        return {
            "word": self.word,
            "guesses": self.guesses,
            "hinted": self.hinted,
            "allowed": self.allowed,
        }


@dataclass
class ChainState:
    """A whole chain. ``links[-1]`` is the link being played."""

    links: list[Link]
    ended: bool = False
    quit: bool = False  # the player chose "End chain"

    @classmethod
    def start(cls, first_word: str) -> "ChainState":
        return cls(links=[Link(first_word)])

    @classmethod
    def from_dict(cls, data: dict) -> "ChainState":
        return cls(
            links=[Link(**link) for link in data["links"]],
            ended=data["ended"],
            quit=data.get("quit", False),  # chains saved before Review 4 have no flag
        )

    def as_dict(self) -> dict:
        return {
            "links": [link.as_dict() for link in self.links],
            "ended": self.ended,
            "quit": self.quit,
        }

    @property
    def current(self) -> Link:
        return self.links[-1]

    @property
    def length(self) -> int:
        """The score: how many links were solved."""
        return sum(link.solved for link in self.links)

    @property
    def moves(self) -> int:
        """Every guess and hint so far; used to spot repeated form submissions."""
        return sum(link.tries_used for link in self.links)

    @property
    def level(self) -> int:
        """The level of the word being played now."""
        return level_for(len(self.links))

    @property
    def used_words(self) -> set[str]:
        return {link.word for link in self.links}

    def next_letter(self) -> str:
        return self.current.word[-1]

    def can_hint(self) -> bool:
        link = self.current
        return not self.ended and not link.hinted and link.tries_left > 1

    def guess(self, word: str) -> bool:
        """Record a valid guess; True if it solved the current link."""
        if self.ended:
            raise InvalidGuess("This chain is already over.")
        self.current.guesses.append(word)
        if self.current.failed:
            self.ended = True
        return self.current.solved

    def use_hint(self) -> str:
        """Reveal the current answer's last letter; costs one guess."""
        if not self.can_hint():
            raise InvalidGuess("No hint available for this link.")
        self.current.hinted = True
        return self.current.word[-1]

    def end(self) -> None:
        """Stop the chain now; the score is the links solved so far."""
        if self.ended:
            raise InvalidGuess("This chain is already over.")
        self.ended = True
        self.quit = True

    def add_link(self, word: str | None) -> None:
        """Continue the chain with ``word``, or finish it if no word is left."""
        if word is None:
            self.ended = True  # every possible next word has been used
            return
        if word[0] != self.next_letter() or word in self.used_words:
            raise ValueError("next word must start with the last letter and be new")
        self.links.append(Link(word, allowed=guesses_for(len(self.links) + 1)))
