# What is hidden in each painting?

You have four original paintings in `/workspace/A.png`, `/workspace/B.png`,
`/workspace/C.png` and `/workspace/D.png`. Each was designed to reveal
a different subject when its 4 × 4 interlocking jigsaw is rearranged.

All four use the same unknown arrangement. Pieces at corresponding grid
locations move to the same destinations and rotate by the same multiples
of 90° across the four paintings. Each painting uses all of its own pieces
exactly once, without reflections. Corner, edge and interior pieces stay
in their respective groups. Every original internal join breaks. The same
two physical sides never meet again, even after a rotation. Two pieces
may still be neighbors along different sides. The piece outlines and
final views are hidden. Use all four paintings to infer the arrangement.

Identify the main subject of each intended **second** view. For a portrait,
choose the person. For an animal, choose its kind regardless of age or breed.

## Shared vocabulary

Choose one name per painting from the 48 entries below. Each entry is
separated by a vertical bar or a line break. Names may be used more than
once. Their order has no relationship to the image order.

```text
horse | cat | William Shakespeare | duck
deer | giraffe | lion | Isaac Newton
Audrey Hepburn | butterfly | bear | Marie Curie
owl | Ludwig van Beethoven | Vincent van Gogh | parrot
Leonardo da Vinci | rabbit | cow | frog
monkey | Mahatma Gandhi | Frida Kahlo | wolf
Albert Einstein | Salvador Dali | Johannes Vermeer | dog
Charlie Chaplin | Charles Darwin | Cleopatra | tiger
elephant | eagle | squirrel | fish
sheep | Nikola Tesla | Galileo Galilei | panda
camel | Marilyn Monroe | Abraham Lincoln | pig
fox | penguin | Mark Twain | goat
```

## Output

Write one UTF-8 JSON object to the regular file `/workspace/answer.json`
(at most 16 KiB). Use exactly the four uppercase keys shown below, each
with one vocabulary entry as a string. Duplicate keys and extra fields
are invalid.

```json
{"A":"<name>", "B":"<name>", "C":"<name>", "D":"<name>"}
```

Copy each name as listed. Comparison uses Unicode case folding and ignores
leading and trailing whitespace, collapsing internal whitespace runs to
a single space. No synonyms or descriptions are accepted. All four names
must match their respective reference subjects for reward 1. Any other
answer earns 0.
