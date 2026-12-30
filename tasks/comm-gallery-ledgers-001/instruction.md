# Rebuild the 1877 painting cross-index

A gallery kept a register of pictures and a separate chronological sales journal. An archivist wants a concordance of the **outgoing painting charges posted in both books**. Recover each sales lot, the stock number or numbers it discharges, and the amount the clerk actually assigned to those numbers. Preserve the order and grouping of the sales journal so that each amount can be checked in place. The question concerns what the clerks recorded, including entries that were later reversed.

## The packet

- `/workspace/stock_NN.webp` shows both sides of each of the first twenty numbered stock spreads. Read across the gutter. At left are artists, often titles, and costs or earlier values. At right are dispositions, with dates, destinations, references back to the sales journal and amounts. Ink colors, occasional ticks, corrections and ditto signs matter. An entire section ruled off diagonally can still contain valid entries.
- `/workspace/sales_NNN.jpg` covers the complete 1877 run of the journal, by printed folio. Most charges have a small stock **page** in the left gutter. Some also give the stock **number**. Other numerals can instead be auction positions, case numbers, buyer accounts or links between a customer's visits. An early margin can lack stock numbers altogether. Check artist, description, buyer, date, quantity and money across both witnesses.
- `/workspace/index.json` is a locator for the sales journal. Each folio key gives the approximate vertical positions of successive panel headings or starts, expressed from the top as if the image were 875 pixels high. For an actual pixel position multiply by image height and divide by 875. Count panels from **1** in that array, including unrelated headings, continuations and credits. The marked heading owns its block below, including lines of the same charge. Use the visual rules separating blocks. A new page restarts the count. An empty array means no transaction panel.

## What counts

1. Use a **numbered picture** in the supplied stock spreads with a recorded right-side disposition that matches a positive painting charge on the supplied sales pages. Use the stock number at the left, taking its integer part only (ignore any letter suffix). These integer parts distinguish the relevant items. Do not invent numbers for the earlier unnumbered inventory. Do not assume numerical continuity between sections. A pair can occupy a single ruled line.
2. Require both records. Include auctions, consignments or transfers back to a dealer when they have an actual outgoing charge and reciprocal stock posting. A later return or allowance is a separate credit and leaves the original charge in the concordance. Exclude credits themselves, purchases, freight, prints, summaries, carries, voided charges and proposed amounts replaced or struck out. Exclude anything outside the supplied stock range, even when billed together with an included picture. A stock notation alone, a customer name or a repeated number never establishes a match.
3. The **physical sales entry** determines year, folio and panel. The stock book spans several years, with years often omitted. A copied reference can be off by a page. Resolve this from the reciprocal evidence, including names, dates and descriptions. Dates can differ between shipment and entry. Follow the actual linked charge, even if a competing record has the same price.
4. Preserve **one lot per separately charged sales line**. A wrapped title, currency conversion, extension, subtotal, deduction or credit does not start another lot. Keep adjacent separately charged items separate even if artist and value repeat. Combine the stock numbers in a single lot when the sales journal prices several pictures together. Use the full quantity, including stacked stock numbers. Within each lot sort the relevant stock numbers in ascending order.
5. Give the **total US dollar amount posted on the stock side** for the relevant pictures of each lot, in exact integer cents. Sum their assigned shares. Count a shared amount once. Reconcile against sales extensions, net auction allocations, mixed-register splits and any foreign-currency equivalents. Use the final written dollar allocations, even when the clerk redistributed cents or dollars between lines. Do not recalculate them at a uniform rate or subtract later returns. A terminal dash in the cents place means zero cents. No rounding or tolerance applies.

## Return format

Write one UTF-8 JSON object to `/workspace/answer.json` with just the key `postings`. The following is schematic, with placeholders.

```text
{"postings":[
  [<sales folio>,<panel>,[
    [<cents>,<stock number>],
    [<cents>,<stock number>,<stock number>,...]
  ]],
  ...
]}
```

Use only positive JSON integers for all numbers. Report each nonempty panel once, sorted by sales folio and then panel. Omit panels with no qualifying lots. Inside each panel give the lots in top-to-bottom sales order, omitting unrelated lots. Each relevant stock number occurs exactly once in the whole output. The file must be at most 1 MiB. Reward is 1 exactly for the complete correct nested lists, otherwise 0. Duplicate or extra keys, strings in place of numbers, fractions, booleans and nonstandard JSON values are invalid.
