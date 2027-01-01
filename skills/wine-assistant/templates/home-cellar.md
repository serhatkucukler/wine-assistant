# Home cellar

> **All of this is an invented sample value:** every bottle, producer, number, date and note. The producers do not exist. It shows how the file can look after about six months.
> **How to read it:** lines that start with `>` explain a section. Everything else is data that the assistant uses.
>
> **Only while both files hold nothing but samples.** With real entries in them, copy both files to another folder first, then delete only the samples and count the bottles again. Sample wines are the ones by Example Cellars, Placeholder Farm, Madeup Vineyard, Specimen House and Sample Hill, and Corner Chair.
>
> **Removing the samples, in this order:**
> 1. In this file, delete the rows under "Technique log" and "Opened bottles" and the lines under "Style signals".
> 2. In `taste-profile.md`, delete the rows under "Tasting ledger".
> 3. In this file, delete the cards and the rows under "Quick reference", and set every number under "Summary" to 0.
> 4. In `taste-profile.md`, replace the grapes, the regions and, if needed, the blend rules.
>
> Keep all headings, and in every table the line with the column names and the line with the dashes. In this order the script's `check` stays clean after each step.

## Summary

> **What it is for:** how many bottles are at home, at a glance. Bottles are counted, not cards: a card with `(x2)` counts as 2.
> **How to fill it in:** change the number of the section and the total whenever a bottle comes in. When a bottle is opened at home, the assistant lowers them.

| Section | Bottles |
| --- | --- |
| Red | 7 |
| White | 4 |
| Rose | 2 |
| **Total** | **13** |

## Quick reference

> **What it is for:** one line per card, to find a bottle without reading all cards. `#` is the number of the card.
> **How to fill it in:** add a line together with every new card. "Drink" is the best time to open the bottle, often found on the producer's page, or `unknown`.

| # | Wine | Section | Bottles | Drink |
| --- | --- | --- | --- | --- |
| 1 | Example Cellars Square Table 2020 | Red | 2 | 2024 to 2028 |
| 2 | Placeholder Farm Blue Door 2021 | Red | 1 | unknown |
| 3 | Specimen House Rainy Tuesday 2021 | Red | 1 | 2024 to 2027 |
| 4 | Madeup Vineyard Long Ladder 2019 | Red | 3 | 2025 to 2030 |
| 5 | Sample Hill Window Seat 2023 | White | 2 | 2024 to 2026 |
| 6 | Madeup Vineyard Lost Umbrella 2023 | White | 1 | 2024 to 2025 |
| 7 | Specimen House First Page 2023 | White | 1 | 2024 to 2025 |
| 8 | Placeholder Farm Picnic Blanket 2023 | Rose | 2 | 2024 |

## Red

> **What the cards are for:** the facts about each wine at home. When one of these wines is rated, the assistant takes the grape and producer from its card.
> **How to fill them in:** by hand, one card per wine and year. Copy a card, give it the next number and change the text. The title is the number, the producer, the wine and the year; `(x2)` at the end means two bottles, no mark means one. Write `unknown` for anything that is not on the label. A wine does not need a rating to be here.

### #1 Example Cellars Square Table 2020 (x2)

- **Grape:** Merlot, Cabernet Franc (blend)
- **Region:** Colchagua
- **Alcohol:** 13.5%
- **Technique:** oak barrel
- **Drink:** 2024 to 2028
- **Note:** three bottles bought, one opened in May

### #2 Placeholder Farm Blue Door 2021

- **Grape:** Tempranillo
- **Region:** Alentejo
- **Alcohol:** unknown
- **Technique:** unknown
- **Drink:** unknown
- **Note:** a present, not tasted yet

### #3 Specimen House Rainy Tuesday 2021

- **Grape:** Touriga Nacional
- **Region:** Douro
- **Alcohol:** 14.0%
- **Technique:** oak barrel
- **Drink:** 2024 to 2027
- **Note:** open an hour before drinking

### #4 Madeup Vineyard Long Ladder 2019 (x3)

- **Grape:** Cabernet Franc
- **Region:** Villány
- **Alcohol:** 13.0%
- **Technique:** clay jar
- **Drink:** 2025 to 2030
- **Note:** wait until 2025

## White

### #5 Sample Hill Window Seat 2023 (x2)

- **Grape:** Riesling
- **Region:** Mosel
- **Alcohol:** 11.5%
- **Technique:** steel tank
- **Drink:** 2024 to 2026
- **Note:**

### #6 Madeup Vineyard Lost Umbrella 2023

- **Grape:** Albariño
- **Region:** Vinho Verde
- **Alcohol:** 12.5%
- **Technique:** rested on the yeast
- **Drink:** 2024 to 2025
- **Note:** serve very cold

### #7 Specimen House First Page 2023

- **Grape:** Verdejo
- **Region:** unknown
- **Alcohol:** 13.0%
- **Technique:** steel tank
- **Drink:** 2024 to 2025
- **Note:** first Verdejo, not tasted yet

## Rose

### #8 Placeholder Farm Picnic Blanket 2023 (x2)

- **Grape:** Cinsault
- **Region:** Itata
- **Alcohol:** 12.0%
- **Technique:** unknown
- **Drink:** 2024
- **Note:** for warm evenings

## Technique log

> **What it is for:** it sets the way a wine was made next to its rating. The same grape can taste soft from an oak barrel and sharp from a steel tank, and this table shows which one suits the user.
> **Who fills it in:** the assistant, after a new tasting, when the technique is known. One row per tasting, oldest first. Every wine here also has a row in the tasting ledger with the same date, rating and label.

| Date | Technique | Wine | Grape | Rating | Label | Note |
| --- | --- | --- | --- | --- | --- | --- |
| 2024-01-20 | oak barrel | Specimen House Rainy Tuesday 2021 | Touriga Nacional | 3.2 | Liked | rough |
| 2024-02-10 | oak barrel | Example Cellars Square Table 2018 | Merlot, Cabernet Franc (blend) | 3.5 | Liked | a bit tired |
| 2024-03-02 | steel tank | Sample Hill Harbour Red 2020 | Cabernet Franc | 4.0 | Loved | fresh |
| 2024-05-18 | oak barrel | Example Cellars Square Table 2020 | Merlot, Cabernet Franc (blend) | 4.2 | Loved | soft and round |
| 2024-06-01 | steel tank | Sample Hill Paper Boat 2022 | Riesling | 3.8 | Loved | sour in a good way |
| 2024-06-08 | rested on the yeast | Madeup Vineyard Lost Umbrella 2023 | Albariño | 4.1 | Loved | a little salty |
| 2024-06-15 | oak barrel | Specimen House Rainy Tuesday 2021 | Touriga Nacional | 3.7 | Loved | softer after an hour |

### Style signals

> **What it is for:** one line for each technique with three or more rows above. Fewer rows say too little.
> **Who fills it in:** the assistant, when a new row reaches or changes such a technique.

- **oak barrel:** 4 tastings, 3.2 to 4.2. Liked every time, more when the bottle was open for a while.

## Opened bottles

> **What it is for:** the bottles from this list that were opened at home. Wines drunk elsewhere are not in this table.
> **Who fills it in:** the assistant, when the user says that the bottle came from home. Oldest first. The last column starts with rating and label: `4.0 · Loved. note`. When a rating is corrected, the script corrects it here and in the technique log too.

| Date | Wine | Section | Grape | Rating and note |
| --- | --- | --- | --- | --- |
| 2024-02-10 | Example Cellars Square Table 2018 | Red | Merlot, Cabernet Franc (blend) | 3.5 · Liked. last bottle, a bit tired |
| 2024-03-02 | Sample Hill Harbour Red 2020 | Red | Cabernet Franc | 4.0 · Loved. with soup |
| 2024-05-18 | Example Cellars Square Table 2020 | Red | Merlot, Cabernet Franc (blend) | 4.2 · Loved. finished on the second evening |
| 2024-06-08 | Madeup Vineyard Lost Umbrella 2023 | White | Albariño | 4.1 · Loved. with fish |
| 2024-06-15 | Specimen House Rainy Tuesday 2021 | Red | Touriga Nacional | 3.7 · Loved. opened an hour before |
| 2024-06-22 | Placeholder Farm Picnic Blanket 2023 | Rose | Cinsault | 3.6 · Loved. on the balcony |
