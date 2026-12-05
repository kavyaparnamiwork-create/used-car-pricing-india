# Step 5: unit economics

Costs come from public sources and labelled assumptions (`config/`). Spreads are gross gaps in ASKING prices from Step 4, converted to transaction prices with buy/sell haircuts. Representative car: Rs 5 lakh asking price, 5 years old, mass market.

## Calibration against a public data point

An ex-CarDekho retail executive reported buying at Rs 5 lakh, selling at Rs 5.5 lakh after about 3 months, and losing Rs 30,000-35,000 per car (Entrackr). Our cost model, given the same inputs, gives **Rs -36,922** including GST on margin and **Rs -29,295** excluding it, bracketing the reported range.

## Retail deal (core business)

- Break-even gross asking spread: **16.1%** with base costs; Bounds: -4.4% if every assumption is favourable at once, 42.2% if every one is unfavourable at once (extreme cases; the Monte Carlo gives realistic odds).
- Observed dealer premium: not yet available (run Steps 2-4 on the Kaggle data). The waterfall below uses an illustrative 15% spread.
- Probability of profit per car at 15.0% spread, all cost inputs uncertain: **30%** (Monte Carlo, 5,000 draws, independent triangular distributions).

### Waterfall

| line | inr |
|---|---|
| Sale price | 546,250 |
| Ancillary revenue (finance, insurance) | 8,000 |
| Purchase price | -465,000 |
| Refurbishment | -25,000 |
| RTO ownership transfer | -6,000 |
| Holding (capital + parking) | -14,173 |
| Sales staff, security | -8,000 |
| Fuel, driver | -3,000 |
| Marketing | -5,000 |
| Warranty provision | -5,000 |
| Overheads | -15,000 |
| GST on margin | -12,394 |
| Net margin | -4,317 |
| Net margin % of purchase | -1 |

### Net margin by gross spread

| gross_spread_pct | net_margin_inr | net_margin_pct |
|---|---|---|
| 5.0 | -44,570.9 | -9.6 |
| 10.0 | -24,443.8 | -5.3 |
| 15.0 | -4,316.7 | -0.9 |
| 20.0 | 15,810.4 | 3.4 |
| 25.0 | 35,937.6 | 7.7 |

### Break-even spread (%) by price point

| price_lakh | tier | break_even_base_pct | break_even_unfavourable_pct |
|---|---|---|---|
| 3.0 | mass | 26.7 | 62.1 |
| 5.0 | mass | 16.1 | 42.2 |
| 8.0 | mass | 10.1 | 31.1 |
| 8.0 | premium_mass | 11.3 | 33.0 |
| 15.0 | luxury | 8.6 | 27.6 |
| 25.0 | luxury | 5.2 | 21.6 |

### Biggest profit levers (tornado)

| parameter | net_at_low | net_at_high | swing |
|---|---|---|---|
| buy_haircut_pct | -21,660 | 17,363 | 39,023 |
| sell_haircut_pct | 10,302 | -28,681 | 38,983 |
| refurb_inr | 5,683 | -19,317 | 25,000 |
| ancillary_revenue_inr | -12,317 | 7,683 | 20,000 |
| holding_days | 2,770 | -11,403 | 14,173 |
| overhead_inr | 2,683 | -9,317 | 12,000 |
| marketing_inr | -1,317 | -9,317 | 8,000 |
| manpower_sales_inr | -2,317 | -8,317 | 6,000 |

## Relocation (geographic arbitrage)

Minimum like-for-like price gap needed before moving a car between cities is worth it:

| route | case | age | road_km | transport_inr | net_road_tax_inr | extra_holding_inr | break_even_gap_pct |
|---|---|---|---|---|---|---|---|
| Mumbai -> Pune | Same state, short haul | 5.0 | 156.2 | 5,593.6 | 0.0 | 1,734.0 | 1.8 |
| Chennai -> Coimbatore | Same state, medium haul | 5.0 | 555.6 | 8,388.9 | 0.0 | 1,734.0 | 2.5 |
| Delhi -> Jaipur | Delhi near-limit car to Rajasthan | 8.0 | 306.0 | 6,641.7 | 22,854.6 | 7,431.5 | 9.2 |
| Delhi -> Bangalore | Low-tax to high-tax state, long haul | 5.0 | 2,261.7 | 20,331.9 | 67,796.6 | 7,431.5 | 23.7 |

Full 11x11 matrix: `relocation_break_even_matrix.csv` and `fig_relocation_break_even_matrix.png`.

## Observed opportunities, net of costs

_Run Steps 2-4 on the Kaggle data to populate this section._

## Caveats

- Haircuts convert asking to transaction prices but are themselves assumptions; they sit near the top of the tornado, which is why transaction data is the first validation priority.
- Ancillary revenue (finance and insurance commissions) is unsourced and material; confirm it with lenders before relying on it.
- Road tax uses indicative state rates for a Rs 5-10 lakh petrol car and an approximate age schedule; actual dues depend on state tables, fuel and engine size.
- Costs per car (overheads, refurbishment) fall with scale and specialisation; the base case reflects a sub-scale operator.
- Refurbishment is assumed independent of age. In practice it rises with age and km, and Step 4 shows pricing uncertainty also rises with age, so older cars need a wider spread than shown.