"""GRID grammar and a CTC forward-backward decoder, independent of any recording."""
import math
import numpy as np

# Full GRID space. No ordering, uniqueness or exclusion constraints across speakers.
GROUPS = (
    "bin lay place set".split(),
    "blue green red white".split(),
    "at by in with".split(),
    list("abcdefghijklmnopqrstuvxyz"),
    "zero one two three four five six seven eight nine".split(),
    "again now please soon".split(),
)
assert math.prod(map(len, GROUPS)) == 64000
NAMES = "ay bee cee dee ee eff gee aitch eye jay kay ell em en oh pee cue ar ess tee you vee ex why zed".split()
WRITTEN = {key: [key, alias] for key, alias in zip(GROUPS[3], NAMES, strict=True)}
WRITTEN["z"].append("zee")
WRITTEN.update({"two": ["two", "to", "too"], "four": ["four", "for"],
                "one": ["one", "won"], "eight": ["eight", "ate"],
                "by": ["by", "buy", "bye"], "red": ["red", "read"]})

# Hand-written broad pronunciations for all slots. "/" separates alternatives.
PHONES = (
    ("b ɪ n", "l eɪ", "p l eɪ s", "s ɛ t"),
    ("b l uː", "ɡ ɹ iː n", "ɹ ɛ d", "w aɪ t"),
    ("æ t/ə t", "b aɪ", "ɪ n", "w ɪ ð/w ɪ θ"),
    ("eɪ", "b iː", "s iː", "d iː", "iː", "ɛ f", "dʒ iː", "eɪ tʃ/h eɪ tʃ",
     "aɪ", "dʒ eɪ", "k eɪ", "ɛ l", "ɛ m", "ɛ n", "oʊ/əʊ", "p iː", "k j uː",
     "ɑː/ɑːɹ", "ɛ s", "t iː", "j uː", "v iː", "ɛ k s", "w aɪ", "z ɛ d/z iː"),
    ("z ɪ ɹ oʊ/z iə ɹ əʊ", "w ʌ n", "t uː", "θ ɹ iː", "f ɔː/f ɔːɹ",
     "f aɪ v", "s ɪ k s", "s ɛ v ə n", "eɪ t", "n aɪ n"),
    ("ə ɡ ɛ n/ə ɡ eɪ n", "n aʊ", "p l iː z", "s uː n"),
)


def lexicon(vocab, phones):
    slots = []
    for words, pronunciations in zip(GROUPS, PHONES, strict=True):
        slot = {}
        for word, ipa in zip(words, pronunciations, strict=True):
            forms = ([p.split() for p in ipa.split("/")] if phones else
                     [list(w.upper()) for w in WRITTEN.get(word, [word])])
            slot[word] = [[vocab[c] for c in form] for form in forms]
        slots.append(slot)
    return slots


class Lattice:
    """Uniform words, equiprobable variants within each word. Blank is index 0."""
    def __init__(self, slots, separator=None):
        emissions = []
        links = []
        marks = []

        def node(symbol):
            idx = len(emissions)
            emissions.append(symbol)
            links.append((idx, idx, 0.))  # staying in a CTC state
            return idx

        def extend(previous, symbols, penalty=0., mark=None):
            for symbol in symbols:
                char, blank = node(symbol), node(0)
                for state in previous:
                    if emissions[state] != symbol:
                        if mark is not None:
                            marks.append((*mark, len(links)))
                        links.append((state, char, penalty))
                links.append((char, blank, 0.))
                previous, penalty, mark = [char, blank], 0., None
            return previous

        ends = [node(0)]
        if separator is not None:
            ends += extend(ends, [separator])
        for i, slot in enumerate(slots):
            new = []
            for word, variants in slot.items():
                for seq in variants:
                    new += extend(ends, seq, -math.log(len(variants)*len(slot)), (i, word))
            ends = new
            if separator is not None:
                # Permit joined and separated words, including an optional final separator.
                ends += extend(ends, [separator])

        self.src, self.dst, self.penalty = map(np.asarray, zip(*links))
        self.symbols = np.asarray(emissions)
        self.ends = ends
        self.slots = slots
        self.marks = marks

    def decode(self, logp):
        # Sum all CTC alignments by dynamic programming, including repeated phonemes.
        t = len(logp)
        forward = np.full((t+1, len(self.symbols)), -np.inf)
        forward[0, 0] = 0.
        scores = logp[:, self.symbols[self.dst]] + self.penalty
        for step in range(t):
            np.logaddexp.at(forward[step+1], self.dst, forward[step, self.src] + scores[step])
        total = np.logaddexp.reduce(forward[t, self.ends])
        if not np.isfinite(total):
            raise ValueError("No complete CTC path")
        beta = np.full(len(self.symbols), -np.inf)
        beta[self.ends] = 0.
        importance = np.full(len(self.src), -np.inf)
        for step in reversed(range(t)):
            outgoing = scores[step] + beta[self.dst]
            importance = np.logaddexp(importance, forward[step, self.src] + outgoing)
            beta.fill(-np.inf)
            np.logaddexp.at(beta, self.src, outgoing)
        if not np.isclose(total, beta[0]):
            raise ArithmeticError("forward/backward mismatch")
        result = [{word: -np.inf for word in s} for s in self.slots]
        for i, word, edge in self.marks:
            result[i][word] = float(np.logaddexp(result[i][word], importance[edge]-total))
        for slot in result:
            if not np.isclose(np.exp(list(slot.values())).sum(), 1.):
                raise ArithmeticError("word marginals are not normalized")
        return [dict(sorted(s.items(), key=lambda p: -p[1])) for s in result]


def sentence(result):
    return ' '.join(next(iter(s)) for s in result)
