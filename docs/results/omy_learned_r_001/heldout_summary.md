
### foundationpose (held-out train sequences: 4862 frames, 13 sequences; 3 seeds)

| frames | n | learned NLL | table-refit NLL | table-stage3 NLL | table-stage3-corr NLL | learned cover 1/2/3σ rot | learned cover 1/2/3σ trans | table-refit cover trans | actual |err| p50 rot° / trans mm | learned σ p50 rot° / trans mm |
|---|---:|---:|---:|---:|---:|---|---|---|---|---|
| all | 4862 | 7.60 ± 0.04 | 10.23 | 14.93 | 13.93 | 0.62/0.96/0.99 | 0.66/0.97/1.00 | 0.75/0.97/0.99 | 0.68 / 0.56 | 0.90 / 0.76 |
| visible_h_lt_0_5 | 3165 | 5.74 ± 0.03 | 8.40 | 12.88 | 12.63 | 0.61/0.96/0.99 | 0.67/0.98/1.00 | 0.74/0.97/1.00 | 0.56 / 0.42 | 0.65 / 0.55 |
| mid_0_5_to_0_85 | 1425 | 10.17 ± 0.05 | 12.67 | 17.38 | 15.67 | 0.65/0.96/0.99 | 0.63/0.97/1.00 | 0.77/0.96/0.99 | 0.96 / 0.88 | 1.44 / 1.14 |
| hidden_h_ge_0_85 | 272 | 15.73 ± 0.10 | 18.66 | 25.90 | 19.96 | 0.63/0.96/0.99 | 0.67/0.97/1.00 | 0.82/0.97/0.98 | 2.25 / 2.10 | 3.23 / 3.21 |

### geometry-none-s42 (held-out train sequences: 4862 frames, 13 sequences; 3 seeds)

| frames | n | learned NLL | table-refit NLL | table-stage3 NLL | table-stage3-corr NLL | learned cover 1/2/3σ rot | learned cover 1/2/3σ trans | table-refit cover trans | actual |err| p50 rot° / trans mm | learned σ p50 rot° / trans mm |
|---|---:|---:|---:|---:|---:|---|---|---|---|---|
| all | 4862 | 5.98 ± 0.08 | 7.23 | 7.15 | 13.56 | 0.72/0.93/0.98 | 0.72/0.95/0.99 | 0.72/0.94/0.99 | 0.36 / 0.25 | 0.69 / 0.41 |
| visible_h_lt_0_5 | 3165 | 4.13 ± 0.12 | 5.30 | 5.16 | 12.34 | 0.72/0.93/0.97 | 0.68/0.93/0.99 | 0.70/0.94/0.99 | 0.27 / 0.19 | 0.50 / 0.27 |
| mid_0_5_to_0_85 | 1425 | 8.48 ± 0.10 | 9.90 | 9.88 | 15.24 | 0.71/0.93/0.98 | 0.82/0.98/1.00 | 0.75/0.95/0.99 | 0.66 / 0.39 | 1.17 / 0.80 |
| hidden_h_ge_0_85 | 272 | 14.39 ± 0.07 | 15.82 | 16.07 | 18.95 | 0.74/0.96/1.00 | 0.69/0.92/0.98 | 0.83/0.96/0.99 | 1.69 / 1.39 | 2.85 / 2.44 |

Ideal Gaussian coverage: 0.68 / 0.95 / 0.997. NLL: 6-D diagonal Gaussian per frame, deg and mm units, lower is better.
