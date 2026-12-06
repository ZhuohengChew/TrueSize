# Progress

## Phase board

| Phase | Status |
| --- | --- |
| 1 · Buyer AR | The desk lamp supports light controls in iPhone Quick Look and the Android AR app. |
| Hackathon showcase | The root README shows the buyer, seller and lamp-in-AR boards, the MIT license and a TrueSize Scan install guide. The seller demo attaches all five pitcher photos in one click. Viewers load ~11 MB copies of the big models; the originals are in `api/data/originals/`. |

## Next

- Deploy a static showcase on Cloudflare Pages: shop data exported to JSON, the fit check in the browser, the seller side in demo mode, no backend and no OpenAI key. The README explains running it locally with your own key.
- Check the light going on and off after placement on the demo phones.

## Change log

- `feat(web): polish the showcase site, README and 3D load size`
- `docs(readme): add buyer demo screenshots`
- `docs(readme): add TrueSize hackathon showcase`
- `feat(ar): add a desk lamp with on and off controls`
