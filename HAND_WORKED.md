# Worked items

One item from every metric and difficulty, 21 in all, worked line by line from the question text. Claude Code (an AI assistant) did this working; no person has checked it. `check.py` compares the last column with `revops_metrics_v1.jsonl`.

Amounts in the working are in thousands of USD unless a currency is named.

| Item | Working | Answer |
| --- | --- | --- |
| nrr-easy-02 | Opening: A01 58 + A02 134 + A03 80 + A04 92 = 364. Closing, same accounts: 46 + 140 + 0 + 118 = 304. 304 / 364 = 0.83516. A05 is left out. | 83.5 |
| nrr-medium-02 | Opening: 158 + 52 + 86 + 78 + 136 = 510. Closing: A01 158 + 20 - 8 = 170; A02 0; A03 86 + 46 - 132 = 0; A04 78 + 26 = 104; A05 136 - 16 = 120; total 394. 394 / 510 = 0.77255. | 77.3 |
| nrr-hard-02 | Opening: USD 64 + 106 + 142 + 54 = 366; GBP 38 + 66 + 90 = 194, x 1.35 = 261.9; total 627.9. Closing: USD 60 + 162 + 164 + 66 = 452; GBP 0 + 52 + 84 = 136, x 1.35 = 183.6; total 635.6. 635.6 / 627.9 = 1.01226. A01 and A07 are left out. | 101.2 |
| grr-easy-02 | Opening: 70 + 118 + 154 + 146 + 44 + 66 = 598. Kept: 70 + 118 + 154 + 0 + 40 + 56 = 438. 438 / 598 = 0.73244. | 73.2 |
| grr-medium-02 | Opening: 82 + 126 + 60 + 82 + 50 = 400. Closing: A01 82 + 12 - 28 = 66; A02 0; A03 60 + 14 - 74 = 0; A04 94; A05 30. Kept: 66 + 0 + 0 + 82 + 30 = 178. 178 / 400 = 0.445. | 44.5 |
| grr-hard-02 | Opening: GBP 26 + 42 + 100 = 168, x 1.25 = 210; USD 62; EUR 44 + 84 + 66 + 64 = 258, x 1.2 = 309.6; total 581.6. Kept: GBP 26 + 42 + 0 = 68, x 1.25 = 85; USD 48; EUR 38 + 84 + 66 + 64 = 252, x 1.2 = 302.4; total 435.4. 435.4 / 581.6 = 0.74862. | 74.9 |
| arr_bridge-easy-02 | New 66 + 99 = 165. Expansion 16 + 90 = 106. Contraction 116 + 85 = 201. Churn 18. 2,470 + 165 + 106 - 201 - 18 = 2,522. The fee is left out. | 2522000 |
| arr_bridge-medium-02 | In Q2: new 96 + 24 + 17 = 137; expansion 74 + 56 = 130; contraction 45; churn 104. 137 + 130 - 45 - 104 = 118. | 118000 |
| arr_bridge-hard-02 | Expansion: A02 GBP 136 - 80 = 56, x 1.3 = 72.8; A08 124 - 98 = 26. 72.8 + 26 = 98.8. | 98800 |
| pipeline_coverage-easy-02 | Open 150 + 114 + 108 = 372. Won 144 + 156 = 300. 500 - 300 = 200. 372 / 200 = 1.86. | 1.86 |
| pipeline_coverage-medium-02 | Open in Q3: D05 74 + D07 68 + D09 62 = 204. Won in Q3: 74 + 38 = 112. 420 - 112 = 308. 204 / 308 = 0.6623. | 0.66 |
| pipeline_coverage-hard-02 | Open in Q2 at stage 2 or later: GBP 170 + 62 + 48 = 280, x 1.25 = 350; EUR 86 x 1.05 = 90.3; USD 40; total 480.3. Won in Q2: GBP 54 x 1.25 = 67.5; EUR 30 x 1.05 = 31.5; total 99. 370 - 99 = 271. 480.3 / 271 = 1.7723. | 1.77 |
| weighted_forecast-easy-02 | Won 128 + 100 = 228. Proposal 30 + 20 = 50, x 45% = 22.5. Negotiation 88 x 65% = 57.2. 228 + 22.5 + 57.2 = 307.7. | 307700 |
| weighted_forecast-medium-02 | Won in Q2: 72 + 78 = 150. Negotiation 132 x 65% = 85.8. Proposal 158 + 126 + 88 = 372, x 40% = 148.8. 150 + 85.8 + 148.8 = 384.6. | 384600 |
| weighted_forecast-hard-02 | Won in Q2: 140 + 148 x 1.05 = 140 + 155.4 = 295.4. Open in Q2: D01 42 x 1.3 x 10% = 5.46; D02 98 x 10% = 9.8; D03 142 x 1.05 x 30% = 44.73; D08 46 x 1.3 x 10% = 5.98; D09 144 x 1.3 x 30% = 56.16; total 122.13. 295.4 + 122.13 = 417.53. | 417530 |
| win_rate-easy-02 | Won 118 + 104 + 82 = 304. Lost 12 + 56 + 106 = 174. 304 / 478 = 0.63598. | 63.6 |
| win_rate-medium-02 | Won 94 + 30 + 44 = 168. Lost 36 + 22 + 86 = 144. 168 / 312 = 0.53846. | 53.8 |
| win_rate-hard-02 | New business in Q3. Won: 66 + 76 = 142. Lost: GBP 94 x 1.3 = 122.2; EUR 54 x 1.2 = 64.8; USD 14; EUR 32 x 1.2 = 38.4; total 239.4. 142 / 381.4 = 0.37231. | 37.2 |
| quota_attainment-easy-02 | New and expansion in Q3: 38 + 46 + 26 + 40 + 104 = 254. 254 / 350 = 0.72571. | 72.6 |
| quota_attainment-medium-02 | Ramped bookings: 422 + 312 + 276 + 288 + 290 = 1,588. Ramped quotas: 380 + 440 + 400 + 220 + 440 = 1,880. 1,588 / 1,880 = 0.84468. | 84.5 |
| quota_attainment-hard-02 | Credited in Q3: D04 30 x 1.25 x 75% = 28.125; D06 116 x 75% = 87; D07 24 x 1.25 x 75% = 22.5; D08 52 x 50% = 26; D09 26 x 1.2 x 60% = 18.72; total 182.345. 182.345 / 150 = 1.21563. | 121.6 |
