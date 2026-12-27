| Operation | Conc. | Config | Median latency ms (range of per-repeat medians) | Median p95 ms | Throughput req/s (range) | Server CPU fraction | Max RSS MB | Errors |
|---|---|---|---|---|---|---|---|---|
| read_list | 1 | baseline | 11.4 (10.1-12.8) | 17.9 | 81.8 (74.5-93.5) | 0.91 | 88 | 0 |
| read_list | 1 | patched_olddeps | 11.2 (10.9-11.7) | 14.6 | 86.5 (81.7-89.8) | 0.92 | 90 | 0 |
| read_list | 1 | patched_newdeps | 11.3 (11.2-12.2) | 15.7 | 84.0 (75.5-85.2) | 0.92 | 81 | 0 |
| read_list | 4 | baseline | 49.4 (46.6-49.7) | 75.0 | 78.6 (78.4-85.0) | 0.91 | 91 | 0 |
| read_list | 4 | patched_olddeps | 52.2 (44.7-53.0) | 78.9 | 74.3 (73.4-85.2) | 0.92 | 92 | 0 |
| read_list | 4 | patched_newdeps | 51.3 (47.4-55.2) | 80.9 | 75.3 (70.1-80.8) | 0.91 | 84 | 0 |
| read_detail | 1 | baseline | 10.4 (8.6-11.6) | 14.9 | 87.0 (84.6-105.1) | 0.89 | 93 | 0 |
| read_detail | 1 | patched_olddeps | 8.9 (8.9-10.7) | 13.4 | 100.9 (85.9-103.8) | 0.90 | 94 | 0 |
| read_detail | 1 | patched_newdeps | 9.5 (8.7-10.1) | 14.2 | 91.1 (90.1-99.9) | 0.89 | 85 | 0 |
| read_detail | 4 | baseline | 43.3 (36.0-46.1) | 84.3 | 81.8 (79.2-101.6) | 0.90 | 95 | 0 |
| read_detail | 4 | patched_olddeps | 40.6 (39.9-42.1) | 90.8 | 90.6 (85.2-90.6) | 0.90 | 96 | 0 |
| read_detail | 4 | patched_newdeps | 35.7 (33.8-37.2) | 68.4 | 103.6 (96.4-108.5) | 0.90 | 88 | 0 |
| write_observation | 1 | baseline | 9.7 (9.0-11.0) | 13.2 | 98.7 (83.0-102.6) | 0.84 | 95 | 0 |
| write_observation | 1 | patched_olddeps | 8.7 (8.7-9.0) | 11.9 | 108.1 (102.8-108.7) | 0.86 | 97 | 0 |
| write_observation | 1 | patched_newdeps | 8.9 (8.8-10.8) | 11.8 | 107.5 (90.8-108.0) | 0.87 | 89 | 0 |
| write_observation | 4 | baseline | 35.5 (34.8-48.6) | 87.6 | 94.5 (70.3-98.4) | 0.88 | 95 | 0 |
| write_observation | 4 | patched_olddeps | 23.7 (19.0-26.5) | 108.2 | 95.5 (94.5-108.4) | 0.87 | 98 | 0 |
| write_observation | 4 | patched_newdeps | 20.6 (18.9-21.9) | 103.7 | 102.4 (100.5-111.5) | 0.88 | 90 | 0 |
| sync_op | 1 | baseline | 9.9 (9.4-10.9) | 13.2 | 96.8 (87.3-101.9) | 0.86 | 95 | 0 |
| sync_op | 1 | patched_olddeps | 9.5 (9.4-11.6) | 13.2 | 97.9 (81.6-101.7) | 0.87 | 100 | 0 |
| sync_op | 1 | patched_newdeps | 9.0 (9.0-9.3) | 12.3 | 104.7 (103.1-105.1) | 0.88 | 94 | 0 |
| sync_op | 4 | baseline | 32.8 (30.4-35.8) | 103.1 | 95.5 (92.1-106.4) | 0.88 | 97 | 0 |
| sync_op | 4 | patched_olddeps | 21.8 (20.4-23.7) | 106.7 | 102.5 (88.2-120.8) | 0.88 | 101 | 0 |
| sync_op | 4 | patched_newdeps | 21.8 (19.4-23.6) | 76.5 | 107.9 (89.9-114.9) | 0.88 | 93 | 0 |

Median-latency ratio patched_olddeps / baseline (code effect) and patched_newdeps / patched_olddeps (dependency effect):

| Operation | Conc. | code effect | dependency effect |
|---|---|---|---|
| read_list | 1 | 0.98x | 1.01x |
| read_list | 4 | 1.06x | 0.98x |
| read_detail | 1 | 0.86x | 1.06x |
| read_detail | 4 | 0.94x | 0.88x |
| write_observation | 1 | 0.90x | 1.03x |
| write_observation | 4 | 0.67x | 0.87x |
| sync_op | 1 | 0.97x | 0.95x |
| sync_op | 4 | 0.67x | 1.00x |
