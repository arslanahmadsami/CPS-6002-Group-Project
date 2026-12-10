| Users | Requests | Failures | Error % | Req/s | Median ms | p95 ms | p99 ms | Max ms |
|---|---|---|---|---|---|---|---|---|
| 10 | 354 | 0 | 0.00 | 5.9 | 9 | 70 | 400 | 411 |
| 25 | 829 | 0 | 0.00 | 13.8 | 9 | 49 | 350 | 429 |
| 50 | 1671 | 0 | 0.00 | 27.9 | 9 | 56 | 360 | 436 |
| 100 | 3287 | 0 | 0.00 | 54.8 | 9 | 140 | 700 | 814 |
| 200 | 4428 | 0 | 0.00 | 73.8 | 730 | 2600 | 3800 | 6334 |
| 400 | 4707 | 7 | 0.15 | 78.4 | 2900 | 7600 | 13000 | 20917 |

Slowest endpoints at the highest load (p95):

- GET /login [GET]: p95 15000 ms, median 1600 ms, 400 requests, 6 failures
- POST /login [POST]: p95 11000 ms, median 4600 ms, 394 requests, 1 failures
- POST /faults/new [POST]: p95 10000 ms, median 5200 ms, 196 requests, 0 failures
- GET /reports/?days=[n]: p95 6900 ms, median 2800 ms, 246 requests, 0 failures
- GET /equipment/: p95 6700 ms, median 2800 ms, 734 requests, 0 failures
