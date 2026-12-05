# Accuracy test set (phase 7)

One row per product in `testset.csv`: the size measured with a ruler, and the photos used. The accuracy script (phase 7) will run each product through the pipeline and report the proportion error and the photo overlap.

| Column | Meaning |
|---|---|
| `key` | Folder name under `api/seed/` or a job id |
| `true_l_mm`, `true_w_mm`, `true_h_mm` | Ruler-measured length, width, height |
| `notes` | Anything unusual about the product or the photos |
