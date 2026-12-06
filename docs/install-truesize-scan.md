# Install TrueSize Scan on your iPhone

TrueSize Scan is the seller's iPhone app. It uses the LiDAR sensor to scan a product into a 3D model at its real size, then sends the model to the listing on the TrueSize website.

The app is not on the App Store. You install it yourself and sign it with your own Apple ID. This takes about 10 minutes the first time.

**Can't install it?** You can still make a 3D listing without the app. On the listing's **Photos** step, take four photos, or upload a metric GLB from another scan app. Buyers need nothing: the shop and AR run in the phone's browser.

## What you need

| | |
| --- | --- |
| **iPhone** | An iPhone Pro or Pro Max with LiDAR, from the iPhone 12 Pro onwards, or an iPad Pro with LiDAR. Other iPhones open the app but show "This iPhone can't scan". |
| **iOS** | iOS 17 or later |
| **Computer** | A Mac, or a Windows PC, for the one-time install |
| **Cable** | A USB cable for the iPhone |
| **Apple ID** | Any Apple ID. A free one works. You can use a spare Apple ID if you prefer. |
| **The app file** | [`TrueSizeScan.ipa`](../truesize-app/ios/dist/TrueSizeScan.ipa), in this repository |

## Install with Sideloadly (recommended)

[Sideloadly](https://sideloadly.io) is a free tool for Mac and Windows. It signs the app with your Apple ID and installs it over USB.

### 1. Get the app file

Download [`truesize-app/ios/dist/TrueSizeScan.ipa`](../truesize-app/ios/dist/TrueSizeScan.ipa). On GitHub, open the file and choose **Download raw file**.

### 2. Install Sideloadly on your computer

1. Download Sideloadly from [sideloadly.io](https://sideloadly.io) and install it.
2. **Windows only.** Install iTunes and iCloud from Apple's website, not from the Microsoft Store. Sideloadly needs these versions to talk to the iPhone.

### 3. Turn on Developer Mode on the iPhone

1. Open **Settings → Privacy & Security**.
2. Scroll to the bottom and tap **Developer Mode**. Turn it on.
3. Tap **Restart**. After the restart, tap **Turn On** and enter your passcode.

> **No Developer Mode option?** It sometimes appears only after the first install. Do step 4, then come back to this step.

### 4. Install the app

1. Connect the iPhone to the computer with the cable. Unlock it. If it asks, tap **Trust This Computer** and enter your passcode.
2. Open Sideloadly. Your iPhone shows in the **iDevice** list.
3. Drag `TrueSizeScan.ipa` onto the **IPA** box.
4. Type your Apple ID email in **Apple account**. Click **Start**.
5. Enter your Apple ID password, and the two-factor code if Apple asks for one.
6. Wait until Sideloadly says **Done**.

Sideloadly sends your Apple ID only to Apple, to make a signing certificate. If you don't want to use your main Apple ID, make a new free one for this.

### 5. Trust the app on the iPhone

The first time, iOS blocks the app until you trust your own Apple ID.

1. Open **Settings → General → VPN & Device Management**.
2. Under **Developer App**, tap your Apple ID email.
3. Tap **Trust "your email"**, then tap **Trust** again.

### 6. Open TrueSize Scan

Open the app from the Home Screen. Allow **Camera** when it asks. When it asks about the **Local Network**, tap **Allow** if you run the website on your own Wi-Fi.

## Scan a product

Start from the listing on the website, not from the app. Then the scan goes to the right listing.

1. In **Seller Centre**, open the listing and go to **Photos → 3D scan**.
   - **On the iPhone:** tap **Open TrueSize Scan**.
   - **On a laptop:** scan the QR code with the iPhone camera.
2. In the app, tap **Scan**. Point at the product, fit the box round it, then tap **Start**.
3. Walk slowly round the product. After each round, choose **Next round, from lower down** or **Flip it over for the bottom**. Three rounds give the best model.
4. Tap **Finish**. The phone builds the model in a few minutes. Keep the app open.
5. Check the size. Tap **Upload to my listing**, then **Open my listing** to review it on the website.

The phone and the website must reach each other. Use the site's HTTPS address, or put the phone and the computer running the site on the same Wi-Fi.

## Keep the app working

**A free Apple ID signs the app for 7 days.** After that, the app does not open. To renew it, connect the iPhone and do step 4 again. Your scans on the website are not affected.

- Sideloadly can renew the app automatically over Wi-Fi while the computer is on. See **Automatic refresh** in Sideloadly's settings.
- A free Apple ID can have at most 3 sideloaded apps installed at the same time.
- A paid Apple Developer account ($99 a year) signs the app for one year.

## Other ways to install

**AltStore or SideStore.** These also use your Apple ID. They can renew the app from the iPhone itself, without a cable each week. Follow their own setup guide, then open `TrueSizeScan.ipa` in the app.

**Build it with Xcode (Mac only).** This needs Xcode 26 or later.

```bash
brew install xcodegen
cd truesize-app/ios
xcodegen generate
open TrueSizeScan.xcodeproj
```

In Xcode, select the **TrueSizeScan** target, then **Signing & Capabilities**. Choose your Apple ID as the **Team**. If Xcode says the bundle ID is taken, change `com.truesize.scan` to a name of your own, such as `com.yourname.truesizescan`. Connect the iPhone and press **Run**. Then do steps 3 and 5 above.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| **"Untrusted Developer"** when you open the app | Do step 5. |
| **"Unable to verify app"** or "integrity could not be verified" | The iPhone needs internet the first time it opens the app. Connect to Wi-Fi and try again. If it still fails, do step 4 again. |
| **"Developer Mode required"** | Do step 3. |
| **The app stopped opening after a week** | The 7-day signature ended. Do step 4 again. |
| **"Maximum number of apps"** in Sideloadly | A free Apple ID allows 3 sideloaded apps. Delete one, or use another Apple ID. |
| **"This iPhone can't scan"** | The iPhone has no LiDAR, or runs iOS 16 or earlier. Tap **Use photos instead**. |
| **The upload fails** | The phone cannot reach the website. Open the listing from the site's HTTPS address, or join the same Wi-Fi as the computer running it. |
| **Sideloadly does not see the iPhone** | Unlock the iPhone and tap **Trust This Computer**. On Windows, reinstall iTunes from Apple's website. |

## For maintainers: update the app file

GitHub Actions builds the app when anything in `truesize-app/ios/` changes ([workflow](../.github/workflows/ios-scan.yml)). The build is unsigned, so anyone can sign it with their own Apple ID.

1. Open the latest **iOS scan app** run on `main` under **Actions**.
2. Download the `TrueSizeScan-ipa` artifact. GitHub deletes artifacts after 14 days, so copy it soon.
3. Replace `truesize-app/ios/dist/TrueSizeScan.ipa` with the new file, or attach it to a GitHub Release.
