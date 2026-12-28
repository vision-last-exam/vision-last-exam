# Read the woven inscriptions in a real jacquard-woven silk souvenir

`/workspace/top_inscription.png` and `/workspace/bottom_inscription.png` are lossless crops of a real historical jacquard-woven silk souvenir commemorating an American exposition. The lettering is woven into the silk itself (not printed or overlaid) and is legible in the pixel data.

Read the inscriptions and write `/workspace/answer.json` with this exact schema:

```json
{
  "exposition": "<event name>",
  "city": "<host city>",
  "year": <four-digit integer>,
  "feature": "<two named features in reading order>",
  "manufacturer": "<manufacturer name>",
  "manufacturer_location": "<manufacturer city and state>"
}
```

Requirements:

- `exposition`: the full exposition name from the top crop (e.g. all words before the city).
- `city`: the host city from the top crop.
- `year`: four-digit integer year from the top crop.
- `feature`: the two named features from the bottom crop, joined by a single space in top-to-bottom reading order.
- `manufacturer`: the manufacturer name from the lower-right credit of the bottom crop.
- `manufacturer_location`: the manufacturer's city and state abbreviation from that credit.
- String matching is case-insensitive, punctuation-insensitive, and whitespace-normalized; use the exact words visible in the image.
- Top-level object must have exactly these six keys; no extra keys, comments, or non-finite/boolean values.
