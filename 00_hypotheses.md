# Hypotheses (written before any data work)

Date: YYYY-MM-DD  (commit this file before loading data)

Overarching question: is there a profitable, scalable used-car resale
opportunity in India?

Net margin per car = (resale price - acquisition price)
                   - (refurbishment + logistics + RTO/road tax + GST on margin
                      + holding cost + selling cost)

## Core hypotheses

| ID | Hypothesis | Test | Decision rule (set in advance) |
|---|---|---|---|
| H1 | Depreciation is front-loaded and brand-dependent; luxury loses value fastest | Log-price regression with age x brand-tier interaction; retention curves | Luxury annual depreciation exceeds mass-market by >= 3 pp; interaction significant and stable under CV |
| H2 | City gaps for comparable cars mostly fall inside the interstate transfer-cost band (efficient-market null) | City fixed effects with controls vs estimated transfer cost per city pair | Opportunity only where controlled gap > 1.5x transfer cost, in a liquid segment |
| H3 | Delhi's age limits (diesel 10 yrs, petrol 15 yrs) depress prices of near-limit diesel cars | Delhi vs other cities x diesel vs petrol x near-limit (7-10 yrs) vs young (2-5 yrs) | Near-limit Delhi diesel discount significantly larger than same-age petrol and young diesel discounts |
| H4 | Dealer listings carry a premium over individual listings that exceeds dealer cost to serve | Seller-type coefficient with controls; matched pairs | Premium significant and larger than refurb + warranty + GST on margin + holding cost |

## Supporting hypotheses

| ID | Hypothesis | Test |
|---|---|---|
| H5 | Diesel discount widens with age; automatics and CNG carry premiums | Fuel x age interaction; transmission effect |
| H6 | Listings priced below model value are mostly lemons, not bargains | Profile bottom-decile residuals; systematic vs idiosyncratic residuals |
| H7 | High-volume models have tighter, more predictable prices | Listing count vs residual dispersion by model |

## Not testable with public data

Transaction prices, days-to-sale, vehicle condition, real refurbishment costs,
and post-2025 price shifts (data predates the 2025 GST changes and Delhi ELV
enforcement).
