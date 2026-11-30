# Home screen button ("Als App speichern")

A button that puts a website on the home screen of a phone or on the desktop as an app, with one tap where the browser allows it and with short instructions where it does not. Plain JavaScript and CSS, no dependencies, no service worker, no build step. The button texts are German.

Live on https://www.gottschlich.cloud: open the menu (≡) and choose **Als App speichern**.

![Maskable icon: zones and three launcher masks](docs/maskable-check.png)

## Behaviour

| Platform | What the button does |
|---|---|
| Android with Chrome, Edge or Samsung Internet | Opens the browser's own install dialog (`beforeinstallprompt`); one tap on "Installieren" is enough |
| Desktop with Chrome or Edge | Same as above |
| Chromium without the event (for example when the app is already installed) | Instructions via the browser menu |
| Android with Firefox | Instructions via the browser menu |
| iPhone and iPad, every browser | Apple offers no API. Instructions via "Teilen" and "Zum Home-Bildschirm"; step 1 depends on the browser: Safari "Teilen" (otherwise first "⋯"), Edge and Firefox menu ≡ then "Teilen" (user agent `EdgiOS`, `FxiOS`), Chrome "Teilen" in the address bar (user agent `CriOS`) |
| Safari on the Mac | Instructions via "Ablage", "Zum Dock hinzufügen" (macOS 14 Sonoma or later) |
| Firefox on the desktop | A note to use Chrome, Edge or Safari |
| Started as an app | No button (`display-mode: standalone`, `navigator.standalone`) |

## Files

| File | Purpose |
|---|---|
| `homescreen.js` | The logic. Finds every element with `data-homescreen`, shows it, and builds the instructions dialog itself |
| `homescreen.css` | The dialog and the `hidden` fix; values follow the gottschlich.cloud corporate design |
| `index.html`, `demo.css` | Demo page; `demo.css` provides the `.button` class that a real site brings itself |
| `manifest.webmanifest` | Web app manifest of the demo |
| `images/` | App icons: `icon-*` (purpose `any`), `icon-maskable-*` (purpose `maskable`), `apple-touch-icon.png` for iOS |
| `tools/maskable_icon.py` | Renders the maskable icon from a transparent motif and a check sheet with the zones drawn in |
| `tests/check.py` | Headless checks with eight browser identities |

## Usage

```html
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="images/apple-touch-icon.png">
<link rel="stylesheet" href="homescreen.css">
...
<button type="button" class="button" data-homescreen hidden>Als App speichern</button>
...
<script src="homescreen.js"></script>
```

The button starts `hidden`, so it never shows without JavaScript. Any number of buttons may carry `data-homescreen`; on gottschlich.cloud it is the last entry of the menu. The dialog shows the `apple-touch-icon` next to its title. All texts sit in the `TEXTE` object at the top of `homescreen.js`; translate them there.

The manifest needs `display: "standalone"` and icons of 192 and 512 px. Set `id`, `start_url` and `scope`; without `start_url` the app opens on whatever page it was installed from. Relative values (`"./"`) keep the demo working in any directory.

## Pitfalls

- **No service worker needed.** Chromium reports the page as installable without one (`Page.getInstallabilityErrors` empty, measured 2026-10-21 with Playwright 1.62). A service worker with scope `/` would also sit over every other path of the site.
- **Installing needs HTTPS.** `localhost` counts as secure on the desktop; a phone needs a real HTTPS address.
- **`hidden` against `.button`.** A `.button` rule that sets `display` overrides the `hidden` attribute. `homescreen.css` therefore forces `display: none` for `[data-homescreen][hidden]` and for a list item that holds it.
- **`<button>`, not `<a>`.** Menu scripts often hide the menu and follow the link on every click on an anchor. A `<button>` opens the dialog without leaving the page; it needs `font-family: inherit`, which `homescreen.css` sets.
- **Android crops the icon.** Launchers show only the inner 72 of 108 dp of an adaptive icon and cut it to their shape; only a circle of 66 dp (61 % of the width) is safe. Edge on a Samsung phone cut off a motif that filled 86 % of the width; at 56 % nothing was lost. `tools/maskable_icon.py` scales the motif to 56 %; for a bust whose body runs off the bottom edge, `--cut-y` limits the part that has to fit.
- **One `beforeinstallprompt` opens one dialog.** After the user cancels, the next click shows the instructions instead.
- **Headless Chromium** never fires `beforeinstallprompt` and does not emulate `display-mode`; `tests/check.py` simulates both.

## Testing

```bash
python3 -m http.server 8000
python3 tests/check.py http://127.0.0.1:8000/
```

The checks only change the user agent of Chromium, so they cover the page's own logic, not Safari, Firefox or a real phone.

Verified on devices on 2026-11-30 at https://www.gottschlich.cloud, which serves the same `homescreen.js`, `homescreen.css` and maskable icons as this repository: Android (Samsung) with Edge installed the app, and the launcher shows the Arti icon uncropped; iPhone with Edge showed matching instructions; a Windows PC worked as expected (browser not recorded).

Verified on 2026-10-21, with an earlier version of the same mechanism: on an iPhone the app installed from Edge started without the browser bar and without the button.

Not yet verified on a device: Android with Chrome, iPhone with Safari, and the desktop instructions for Chrome, Edge and Safari.

## Licence

The code and the documentation are licensed under [MIT No Attribution](LICENSE): use them freely, no attribution required.

The images of the mascot Arti (everything in `images/`, `docs/maskable-check.png`) and the word mark "gottschlich.cloud" are **not** covered by that licence. All rights reserved by gottschlich.cloud GmbH; see [images/NOTICE.md](images/NOTICE.md). Replace them with your own icons when you reuse the code.
