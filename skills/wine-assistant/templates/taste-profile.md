# Taste profile

> **All of this is an invented sample value:** every preference, wine, producer, rating, date and note. The producers do not exist. It shows how the file can look after about six months.
> **How to read it:** lines that start with `>` explain a section. Everything else is data that the assistant uses.
>
> **Only while both files hold nothing but samples.** With real entries in them, copy both files to another folder first, then delete only the samples and count the bottles again. Sample wines are the ones by Example Cellars, Placeholder Farm, Madeup Vineyard, Specimen House and Sample Hill, and Corner Chair.
>
> **Removing the samples, in this order:**
> 1. In `home-cellar.md`, delete the rows under "Technique log" and "Opened bottles" and the lines under "Style signals".
> 2. In this file, delete the rows under "Tasting ledger".
> 3. In `home-cellar.md`, delete the cards and the rows under "Quick reference", and set every number under "Summary" to 0.
> 4. In this file, replace the grapes, the regions and, if needed, the blend rules.
>
> Keep all headings, and in every table the line with the column names and the line with the dashes. In this order the script's `check` stays clean after each step.

## Red grapes

> **What it is for:** the first filter for every suggestion. Filled in by the user, by hand.
> **How to fill it in:** grape names separated by commas, each grape in one list only. A grape that fits none of them stays out of all four lists.
> - **Loved:** liked several times, a safe choice.
> - **Want to try:** not tasted yet, but interesting. These are suggested first.
> - **Neutral:** neither good nor bad. Left out of suggestions.
> - **Disliked:** left out of suggestions.

- **Loved:** Cabernet Franc, Merlot
- **Want to try:** Tempranillo
- **Neutral:** Gamay
- **Disliked:** Malbec

## White grapes

> Works like the red lists. Rosé has no lists of its own: its grapes are looked up in the red lists.

- **Loved:** Albariño, Riesling
- **Want to try:** Verdejo
- **Neutral:** Pinot Blanc
- **Disliked:** Chardonnay

## Preferred regions

> **What it is for:** a small bonus when two wines are otherwise equal. A wine from another region is never dropped for that.
> **How to fill it in:** regions or whole countries, by hand. A line may stay empty.

- Red: Douro, Colchagua
- White: Mosel, Vinho Verde

## Blends

> **What it is for:** a blend holds several grapes, so the lists above need a rule for it.
> **How to fill it in:** keep these rules or write other ones in plain sentences.

- A blend counts as its largest grape, which is written first: `Merlot, Cabernet Franc (blend)`.
- A blend with a disliked grape as its largest grape is dropped.

## Tasting ledger

> **What it is for:** the record of every wine tasted, and the only place that says how much a wine was liked.
> **How to fill it in:** not by hand. `/wine-assistant rate <wine> <1.0-5.0> [- note]` writes a row through the script, which also sets the label and the order.
> - **Rating and Label:** 1.0 to 5.0 with one decimal. 3.6 and up is Loved, 3.1 to 3.5 is Liked, 3.0 and below is Disliked.
> - **Order:** highest rating first. On a tie the older row stays above.
> - **Date:** the day of the tasting, as year-month-day, or `unknown`.
> - **Source:** `manual` is a normal entry. `manual → corrected YYYY-MM-DD` means that the rating was wrong and was replaced on that day.
> - **Note:** optional. A note added later comes after a dot with its own date.
> - **Same wine twice:** every day of tasting has its own row, and the old rating stays. A second glass on the same day goes into the note. Another year of the same name is another wine.
> - **unknown:** the grape or producer could not be found. It is not guessed.

### Red

| Grape | Producer | Wine | Rating | Label | Date | Source | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Merlot, Cabernet Franc (blend) | Example Cellars | Square Table 2020 | 4.2 | Loved | 2024-05-18 | manual | soft and round, even better on the second evening |
| Cabernet Franc | Sample Hill | Harbour Red 2020 | 4.0 | Loved | 2024-03-02 | manual | fresh, dries the mouth a little |
| Touriga Nacional | Specimen House | Rainy Tuesday 2021 | 3.7 | Loved | 2024-06-15 | manual | opened an hour before, much softer this time |
| Merlot, Cabernet Franc (blend) | Example Cellars | Square Table 2018 | 3.5 | Liked | 2024-02-10 | manual | pleasant, a bit tired |
| Merlot | Example Cellars | Plain Label 2019 | 3.4 | Liked | 2024-04-06 | manual |  |
| Touriga Nacional | Specimen House | Rainy Tuesday 2021 | 3.2 | Liked | 2024-01-20 | manual | rough, opened just before dinner |
| Gamay | Madeup Vineyard | Odd Sock 2022 | 3.1 | Liked | 2024-02-24 | manual → corrected 2024-02-25 | light, easy to forget |
| Malbec | Placeholder Farm | Test Barrel 2021 | 2.5 | Disliked | 2024-05-04 | manual | too heavy, warm in the throat |

### White

| Grape | Producer | Wine | Rating | Label | Date | Source | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Albariño | Madeup Vineyard | Lost Umbrella 2023 | 4.1 | Loved | 2024-06-08 | manual | a little salty, good with fish · 2024-06-09: best when very cold |
| Riesling | Sample Hill | Paper Boat 2022 | 3.8 | Loved | 2024-06-01 | manual | sour like a green apple, in a good way |
| Pinot Blanc | Specimen House | Spare Button 2022 | 3.3 | Liked | 2024-04-20 | manual | fine, nothing special |
| Chardonnay | Specimen House | Second Draft 2021 | 2.8 | Disliked | 2024-03-16 | manual | restaurant, one of three wines; tasted of butter |

### Rose

| Grape | Producer | Wine | Rating | Label | Date | Source | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Cinsault | Placeholder Farm | Picnic Blanket 2023 | 3.6 | Loved | 2024-06-22 | manual | light, smells of strawberry |
| unknown | unknown | Corner Chair | 2.9 | Disliked | 2024-05-25 | manual | by the glass, name guessed from photo; too sweet |
