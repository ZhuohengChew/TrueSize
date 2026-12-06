# Original 3D models (not used by the app)

Full-size models straight from the GPU runs, 54 to 69 MB each. The app serves the lighter `.web.glb` copies in
`data/files/` instead (made by `tools/shrink_models.py`: a fifth of the triangles, WebP textures up to 4096 px,
same measured size to 0.01 mm). These are kept as the source, in the same folder layout as `data/files/`, so each
one sits at the path of its copy without `.web`.

| Original | Shown by the app as |
| --- | --- |
| `products/33/model_93_…glb` | the pitcher listing |
| `products/33/jobs/90/preview_…glb`, `jobs/93/preview_…glb` | the pitcher's Before and after |
| `products/34/model_91_…glb` | the tansu chest listing |
| `products/35/model_92_…glb` | the Xbox controller listing |

To use an original again, move it back into `data/files/` at the same path and point the listing's `glb_path`
in `modelasset` back at it.
