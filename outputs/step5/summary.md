# Step 5: unit economics

Costs come from public sources and labelled assumptions (`config/`). Spreads are gross gaps in ASKING prices from Step 4, converted to transaction prices with buy/sell haircuts. Representative car: Rs 5 lakh asking price, 5 years old, mass market.

## Calibration against a public data point

An ex-CarDekho retail executive reported buying at Rs 5 lakh, selling at Rs 5.5 lakh after about 3 months, and losing Rs 30,000-35,000 per car (Entrackr). Our cost model, given the same inputs, gives **Rs -36,922** including GST on margin and **Rs -29,295** excluding it, bracketing the reported range.

## Retail deal (core business)

- Break-even gross asking spread: **16.1%** with base costs; Bounds: -4.4% if every assumption is favourable at once, 42.2% if every one is unfavourable at once (extreme cases; the Monte Carlo gives realistic odds).
- Observed dealer premium from Step 4: **3.8%**.
- Probability of profit per car at 3.8% spread, all cost inputs uncertain: **0%** (Monte Carlo, 5,000 draws, independent triangular distributions).

### Waterfall

| line | inr |
|---|---|
| Sale price | 493,035 |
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
| GST on margin | -4,277 |
| Net margin | -49,414 |
| Net margin % of purchase | -11 |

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
| buy_haircut_pct | -66,758 | -27,734 | 39,023 |
| sell_haircut_pct | -36,219 | -71,405 | 35,185 |
| refurb_inr | -39,414 | -64,414 | 25,000 |
| ancillary_revenue_inr | -57,414 | -37,414 | 20,000 |
| holding_days | -42,328 | -56,500 | 14,173 |
| overhead_inr | -42,414 | -54,414 | 12,000 |
| marketing_inr | -46,414 | -54,414 | 8,000 |
| manpower_sales_inr | -47,414 | -53,414 | 6,000 |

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

| type | description | gross_spread_pct | ci_low_pct | break_even_spread_pct | net_inr_base | net_inr_at_ci_low | verdict |
|---|---|---|---|---|---|---|---|
| Geographic (inter-state) | Buy in Kolkata, sell in Bangalore | 48.4 | 43.8 | 21.2 | 109,452.7 | 91,041.2 | ROBUST |
| Geographic (inter-state) | Buy in Kolkata, sell in Hyderabad | 44.0 | 40.0 | 18.3 | 103,540.0 | 87,395.3 | ROBUST |
| Geographic (inter-state) | Buy in Kolkata, sell in Coimbatore | 43.4 | 38.1 | 18.2 | 101,389.0 | 80,036.9 | ROBUST |
| Geographic (inter-state) | Buy in Kolkata, sell in Chennai | 32.2 | 28.8 | 17.3 | 60,171.4 | 46,335.3 | ROBUST |
| Geographic (inter-state) | Buy in Delhi, sell in Bangalore | 29.0 | 25.5 | 23.7 | 21,114.8 | 6,960.4 | ROBUST |
| Geographic (inter-state) | Buy in Kolkata, sell in Ahmedabad | 26.3 | 22.0 | 8.0 | 73,741.6 | 56,107.2 | ROBUST |
| Geographic (inter-state) | Buy in Mumbai, sell in Bangalore | 26.2 | 22.8 | 18.2 | 32,141.5 | 18,316.3 | ROBUST |
| Geographic (inter-state) | Buy in Delhi, sell in Hyderabad | 25.1 | 21.9 | 20.5 | 18,498.1 | 5,384.1 | ROBUST |
| Geographic (inter-state) | Buy in Delhi, sell in Coimbatore | 24.6 | 20.3 | 20.7 | 15,605.5 | -1,514.8 | MARGINAL |
| Geographic (inter-state) | Buy in Kolkata, sell in Kochi | 24.1 | 19.8 | 18.5 | 22,700.6 | 5,340.7 | ROBUST |
| Geographic (inter-state) | Buy in Kolkata, sell in Jaipur | 23.2 | 19.4 | 10.2 | 52,145.1 | 36,984.0 | ROBUST |
| Geographic (inter-state) | Buy in Mumbai, sell in Hyderabad | 22.4 | 19.4 | 15.6 | 27,489.4 | 15,457.1 | ROBUST |
| Geographic (inter-state) | Buy in Kolkata, sell in Pune | 22.2 | 19.0 | 16.3 | 23,638.7 | 10,767.1 | ROBUST |
| Geographic (inter-state) | Buy in Mumbai, sell in Coimbatore | 21.9 | 18.1 | 15.0 | 27,607.7 | 12,194.7 | ROBUST |
| Geographic (inter-state) | Buy in Pune, sell in Bangalore | 21.4 | 18.0 | 18.0 | 13,986.8 | 203.2 | ROBUST |
| Geographic (inter-state) | Buy in Jaipur, sell in Bangalore | 20.5 | 16.8 | 22.6 | -8,703.0 | -23,631.3 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Kochi, sell in Bangalore | 19.6 | 15.9 | 16.4 | 12,598.4 | -1,984.8 | MARGINAL |
| Geographic (inter-state) | Buy in Pune, sell in Hyderabad | 17.8 | 15.0 | 15.3 | 9,957.4 | -1,413.7 | MARGINAL |
| Geographic (inter-state) | Buy in Kolkata, sell in Mumbai | 17.6 | 14.7 | 16.5 | 4,361.7 | -7,487.0 | MARGINAL |
| Geographic (inter-state) | Buy in Ahmedabad, sell in Bangalore | 17.5 | 13.4 | 23.3 | -23,485.1 | -39,899.1 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Pune, sell in Coimbatore | 17.3 | 13.4 | 14.8 | 10,002.6 | -5,830.7 | MARGINAL |
| Geographic (inter-state) | Buy in Jaipur, sell in Hyderabad | 16.9 | 13.9 | 19.5 | -10,460.8 | -22,633.2 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Jaipur, sell in Coimbatore | 16.4 | 11.9 | 19.6 | -12,984.3 | -30,992.8 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Kochi, sell in Hyderabad | 16.0 | 12.8 | 15.4 | 2,202.4 | -10,702.4 | MARGINAL |
| Geographic (inter-state) | Buy in Kochi, sell in Coimbatore | 15.5 | 12.7 | 12.4 | 12,407.2 | 1,124.2 | ROBUST |
| Geographic (inter-state) | Buy in Kolkata, sell in Delhi | 15.1 | 12.1 | 8.7 | 25,557.7 | 13,515.5 | ROBUST |
| Geographic (inter-state) | Buy in Delhi, sell in Chennai | 14.9 | 12.0 | 20.3 | -21,608.8 | -33,306.5 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Ahmedabad, sell in Hyderabad | 14.0 | 10.5 | 20.4 | -25,872.6 | -39,902.8 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Ahmedabad, sell in Coimbatore | 13.5 | 9.4 | 20.2 | -27,049.7 | -43,632.1 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Mumbai, sell in Chennai | 12.4 | 9.6 | 15.1 | -10,917.5 | -22,347.8 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Chennai, sell in Bangalore | 12.3 | 9.8 | 16.2 | -16,068.5 | -25,908.3 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Delhi, sell in Ahmedabad | 9.8 | 6.2 | 8.2 | 6,341.7 | -8,308.8 | MARGINAL |
| Segment mispricing | Maruti Swift in Kochi listed below model value | 9.3 |  | 12.3 | -12,074.6 |  | UNPROFITABLE |
| Geographic (inter-state) | Buy in Chennai, sell in Hyderabad | 8.9 | 6.7 | 14.7 | -23,131.7 | -32,161.9 | UNPROFITABLE |
| Geographic (same state) | Buy in Chennai, sell in Coimbatore | 8.4 | 4.9 | 2.5 | 23,858.7 | 9,418.4 | ROBUST |
| Geographic (inter-state) | Buy in Pune, sell in Chennai | 8.2 | 5.5 | 14.9 | -26,901.5 | -37,798.5 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Delhi, sell in Kochi | 7.9 | 4.8 | 21.0 | -52,787.2 | -65,282.4 | UNPROFITABLE |
| Channel | Buy from individuals, retail as dealer: fuel=Petrol | 7.5 | 3.5 | 16.1 | -34,542.2 | -50,461.0 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Mumbai, sell in Ahmedabad | 7.4 | 3.9 | 4.0 | 13,954.3 | -93.7 | MARGINAL |
| Geographic (inter-state) | Buy in Jaipur, sell in Chennai | 7.3 | 4.2 | 19.2 | -47,953.6 | -60,494.4 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Delhi, sell in Jaipur | 7.1 | 4.0 | 9.8 | -11,054.5 | -23,386.6 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Kochi, sell in Chennai | 6.5 | 3.1 | 13.4 | -27,579.5 | -41,221.2 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Delhi, sell in Pune | 6.2 | 3.7 | 17.5 | -45,599.3 | -55,625.6 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Mumbai, sell in Kochi | 5.6 | 2.8 | 15.2 | -38,965.8 | -50,154.5 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Mumbai, sell in Jaipur | 4.7 | 1.9 | 7.8 | -12,494.4 | -24,036.8 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Ahmedabad, sell in Chennai | 4.6 | 0.8 | 20.1 | -62,227.4 | -77,497.3 | UNPROFITABLE |
| Channel | Buy from individuals, retail as dealer: age_band=0-2 | 4.2 | 1.1 | 16.1 | -47,990.2 | -60,448.2 | UNPROFITABLE |
| Geographic (same state) | Buy in Mumbai, sell in Pune | 3.9 | 1.4 | 1.8 | 8,447.9 | -1,832.8 | MARGINAL |
| Geographic (inter-state) | Buy in Coimbatore, sell in Bangalore | 3.5 | 0.4 | 16.1 | -50,683.9 | -63,073.4 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Pune, sell in Ahmedabad | 3.4 | 0.1 | 4.1 | -3,065.2 | -16,105.3 | UNPROFITABLE |
| Channel | Buy from individuals, retail as dealer: brand_tier=mass | 3.3 | 1.1 | 16.1 | -51,364.3 | -60,087.7 | UNPROFITABLE |
| Geographic (inter-state) | Buy in Hyderabad, sell in Bangalore | 3.1 | 0.8 | 16.0 | -52,117.8 | -61,265.6 | UNPROFITABLE |

## Caveats

- Haircuts convert asking to transaction prices but are themselves assumptions; they sit near the top of the tornado, which is why transaction data is the first validation priority.
- Ancillary revenue (finance and insurance commissions) is unsourced and material; confirm it with lenders before relying on it.
- Road tax uses indicative state rates for a Rs 5-10 lakh petrol car and an approximate age schedule; actual dues depend on state tables, fuel and engine size.
- Costs per car (overheads, refurbishment) fall with scale and specialisation; the base case reflects a sub-scale operator.
- Refurbishment is assumed independent of age. In practice it rises with age and km, and Step 4 shows pricing uncertainty also rises with age, so older cars need a wider spread than shown.