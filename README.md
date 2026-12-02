# Take One

Practise recorded video interviews. Answer a question on camera, then see the three things to fix first.

Everything runs on your own computer or phone. Your recordings never leave it.

![Results page](docs/review.png)

## Get it

**Android:** get Take One from Google Play, or download `TakeOne-<version>-android.apk` from [Releases](../../releases) and
open it on your phone. Use one source or the other: an APK from GitHub cannot update the Play version, or the reverse.
The app works offline and has no internet permission. Speech recognition runs on the phone, so a long answer takes a
little while to analyse. Android 8 or later with an up-to-date Android System WebView.

**Windows:** download `TakeOne-windows.zip` from [Releases](../../releases), unzip it, and double-click `TakeOne.exe`.
Nothing to install. It opens in your browser and works offline. Windows may warn that the app is from an unknown
publisher, because it is not signed: choose More info, then Run anyway. Use a recent Chrome or Edge.

**Mac (macOS 13 or later):** paste this into Terminal. It picks the right app for your Mac, downloads it from
[Releases](../../releases), puts it in Applications and opens it. Run it again later to update.

```
curl -fsSL https://raw.githubusercontent.com/mbotan18/Take-One/main/install-mac.sh | sh
```

Or download the zip yourself from [Releases](../../releases): `TakeOne-mac-apple-silicon.zip` for an M1 or newer
(Apple menu, About This Mac, Chip), `TakeOne-mac-intel.zip` for an Intel processor. Unzip it and move Take One to
Applications. The app is not signed by Apple, so the first time you open it macOS says it cannot check it, and on
macOS 15 Control-click, Open no longer gets past this. Choose Done, then open System Settings, Privacy & Security,
scroll down and choose Open Anyway next to Take One. You only do this once. Or, in Terminal:
`xattr -dr com.apple.quarantine "/Applications/Take One.app"`.

Take One opens in your browser and has no window of its own. It stops by itself 10 minutes after you close the page.
To stop it at once, quit TakeOne in Activity Monitor. Use a recent Chrome or Edge: Safari has not been tested. If the
browser cannot see your camera, allow it in System Settings, Privacy & Security, Camera (and Microphone).

**Linux, or from source:** you need Python 3.11 to 3.13. Download this repository, then run `./start.sh`, or
`start.bat` on Windows. The first run downloads about 160 MB of models. Linux has not been tested yet.

**Building the apps:** `build.ps1` makes the Windows zip and `build_mac.sh` the Mac zip, on a Mac. For Android, run `python setup_models.py --phone` once,
then `./gradlew bundleRelease assembleRelease` in `android/`. `python android/serve.py` previews the phone app in a desktop
browser. [play/README.md](play/README.md) covers signing and publishing. The version number is in `VERSION`.

## What it looks at

Most important first. HireVue says its AI scores only the words; people also notice the delivery.

1. **What you said.** Whether you covered what that kind of question needs, specifics, clarity and length.
2. **How you said it.** Ums and ahs, long or mid-sentence pauses, tone and pace.
3. **How you looked.** Eyes on the lens, signs of reading, expression.

It knows past-experience, situational, technical, unfamiliar-task, risk and ethics, opinion, market, why this firm, why this
role, why you, about you, case and pitch questions. It works for any company. Paste a list to answer them one after another in one session, or save them for later.

## Marking with AI

The scores above cannot tell a good answer from a fluent one. An AI can, and the free ChatGPT, Gemini or Claude is enough.
No key and no setup:

1. On a result, press ChatGPT, Gemini or Claude. The take is copied as one short page and the chat opens.
2. Paste and send.
3. Copy the whole reply and press Ctrl V (Cmd V on a Mac) back in Take One. The marks, fixes and checked claims fill in.

Or save the page as a `.md` file and attach it. On Android, press Paste reply instead of Ctrl V. If you use Claude Code, open the Take One folder and say "Review my latest
answer" or "Research Acme for my interview".

Only the question, your words and any saved company notes are in that page. Your video, voice and delivery scores are not.
The chat's own privacy rules apply to what you paste. Open a source before you rely on it, because chats can cite pages that
do not say what they claim.

## Good to know

- These are practice scores with hand-set thresholds, not any employer's.
- Eye contact is measured against a quick calibration in your first thinking time, kept while you sit in the same place. A narrow teleprompter right beside the lens is not caught.
- Speech recognition is English only, and can mishear names and figures.
- Vocal emotion is an optional 610 MB add-on under Options. Its licence allows non-commercial use only.
- On a computer your takes are in the `data` folder, next to `TakeOne.exe` or in your copy of this repository. The Mac
  app keeps them in `~/Library/Application Support/Take One/data` (in Finder, Go, Go to Folder). Delete the folder to
  delete them. On Android, delete a take from
  its results page, or uninstall the app.
- The Android app has no vocal emotion add-on, and its speech recognition picks the likeliest words one at a time, so its
  punctuation, and with it which pauses count as mid-sentence, can differ a little from the desktop's.
- [Privacy policy](PRIVACY.md).

## What it is based on

- [HireVue 2025 AI explainability statement](https://www.hirevue.com/wp-content/uploads/2025/10/HV_2025_AI-Explainability-Statement.pdf) and
  [assessment science paper](https://www.hirevue.com/wp-content/uploads/2023/01/2021_10_HireVue_Assessment_Science_white_paper-FINAL.pdf): transcript-only AI scoring, competencies, five levels.
- [Naim et al. 2015](https://arxiv.org/abs/1504.03425): fluency, fewer fillers, varied vocabulary and smiling went with higher ratings.
- [Basch and Melchers 2024](https://link.springer.com/article/10.1007/s10869-024-09981-4) (abstract) and [Shinya et al. 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11143298/): where off-camera looks cost most.

## Licence

MIT, see [LICENSE](LICENSE). Bundled parts keep their own licences, see [THIRD_PARTY.md](THIRD_PARTY.md).

Take One is independent and is not affiliated with or endorsed by HireVue or Anthropic.
