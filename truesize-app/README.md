# TrueSize (prototype)

Shopee-style shop where every AR listing has a 3D model at its real size. Buyers rotate it, read its measured size, and place it in their room through the phone camera. Design documents are in [`../docs/`](../docs/).

## Run it

1. Double-click **`start.bat`**. The first run installs packages and loads two demo listings.
2. Three windows open: backend, web app, tunnel. Keep them open.
3. On the laptop, open **http://localhost:3000**.
4. On a phone, scan the QR code in the tunnel window, or use the address printed there.

For the phone address, set up ngrok once so the address stays the same every start:

1. Make a free account at dashboard.ngrok.com. Copy "Your Authtoken" and claim your free domain under "Domains".
2. Copy `api/.env.example` to `api/.env` if you have not, then fill in `NGROK_AUTHTOKEN` and `NGROK_DOMAIN` (for example `name.ngrok-free.app`).
3. Install ngrok: `winget install ngrok.ngrok`.

Each person uses their own ngrok account and domain. If `NGROK_DOMAIN` is empty, the tunnel window falls back to a Cloudflare quick tunnel (`winget install Cloudflare.cloudflared`), whose address changes every start, so the Colab worker and phones need the new address each time. With neither tool the site works on the laptop only. Camera and AR need the tunnel's `https` address.

`start.bat dev` runs the web app in development mode instead.

## Try AR

1. Open a product on the phone and tap **View in your room**.
2. Read the three tips, tap **Open camera**, and move the phone slowly over a desk.
3. The product appears at 100% size. It can be moved and turned, not resized.

On a laptop the same button shows a QR code that opens the product on a phone.

Android: Chrome asks once for permission to map the surroundings; choose Allow. It needs "Google Play Services for AR" (installed by default on supported phones). iPhone uses Quick Look.

## What works now

| Area | Status |
|---|---|
| Catalogue, search, category filter | Done |
| Product page: photos, 3D viewer, size lines, measured size | Done; checked on an Android phone |
| View in your room (fixed scale), laptop QR handoff | AR opens on Android; ruler test and iPhone test still to do |
| Trust badge with "what was checked" | Done |
| Cart (no checkout) | Done |
| Seller Centre: listing form, photo upload, generation progress, review, publish | Done; tested with the stand-in worker |
| Colab worker | Written; not yet run in Colab |
| Camera capture copilot, GPT agents, variants, compare, fit check | Phases 3 to 6 |

## Add a listing as a seller

1. Switch to **Seller Centre**, then **Add a new product**: name, price and the real size measured with a ruler.
2. Add four photos (front, left, back, right). Top and bottom are optional.
3. Press **Generate 3D model**. The job waits until a generator takes it:
   - **Real models:** open `worker/truesize_worker.ipynb` in Google Colab (T4 GPU), run the cells, and paste the public address and the `WORKER_TOKEN` from `api/.env`. About 10 to 25 minutes per product.
   - **Testing the flow only:** run `api\.venv\Scripts\python tools\fake_worker.py`. It returns a stored sample model, not one made from the photos, and the review page says so.
4. Review the model beside the photos, turn it if the front is not facing you, then **Publish listing**.

## Demo listings

`api/seed/seed.json` lists the demo products. Models from Hunyuan3D go through the same true-size step as a real job. Run the seeder after changing their `stated_mm`:

```
cd api
.venv\Scripts\python -m seed.seed
```

`start.bat` adds **Coral architect desk lamp** to the shop on first launch after updating. On other platforms, run `python -m seed.seed --only desk_lamp --if-missing` from `api/` with the virtual environment active.

On iPhone, open the listing in Safari and choose **View in your room → Open camera**. In Quick Look, select **AR** and point at a table. The lamp starts off. Open the configuration control and choose **Light → On** to see the bulb and tabletop glow. Choose **Off** to switch both off.

On Android, the TrueSize AR app shows a light button after placement. To offer the updated app for download, run `gradlew.bat assembleRelease` from `android/` and copy `app/build/outputs/apk/release/app-release.apk` to `web/public/truesize-ar.apk` in the web project.

## Tests

```
cd api
.venv\Scripts\python -m pytest -q
```

See [`AGENTS.md`](AGENTS.md) for the folder layout and the project rules.
