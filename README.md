# Take One

Practise for HireVue and other one-way video interviews, so the real interview isn't your first take. Answer a question on camera, then see the three
things to fix first.

![Results page](docs/review.png)

## Get it

**Android:** Take One is available at Google Play. The APK is not yet available on [Releases](../../releases). The app does not need the internet permission and works offline. The speech recognition is done locally, so a long answer will take some time to analyze. Android 8 and above with updated Android System WebView.

**Windows:** download `TakeOne-windows.zip` from [Releases](../../releases), extract it and double click on `TakeOne.exe`. No installation needed. The app works offline. You might get the warning about running an app from an untrusted source, since the app is not signed: just select More Info and then Run anyway. Use the latest version of Chrome or Edge.

**Mac (macOS 14 and above):** execute the following command in the terminal. It detects the OS version you have and installs the correct application from [Releases](../../releases) into the Applications directory and starts it. To update the app run the same command again.

```
curl -fsSL https://raw.githubusercontent.com/mbotan18/Take-One/main/install-mac.sh | sh
```

Or, download the ZIP package from [Releases](../../releases) yourself: `TakeOne-mac-apple-silicon.zip` for an Apple Silicon-based Mac (Apple menu > About This Mac > Overview, look for Chip), `TakeOne-mac-intel.zip` for an Intel-based Mac. Extract it and move Take One to Applications folder. Take One is not signed by Apple, so the first time you run it, macOS will say that it cannot verify the app; and on macOS 15, Control-click it, select Open to get around this. Select Done, then go to System Settings > Privacy & Security, scroll down and select Open Anyway next to Take One. You need to do it only once. In Terminal:
`xattr -dr com.apple.quarantine "/Applications/Take One.app"`.

Take One opens in your web browser and does not have any window of its own. It automatically stops itself 10 minutes after you close the web page. To stop it immediately, force quit TakeOne in Activity Monitor. Use latest Chrome or Edge browser; Safari browser is not supported yet. If your browser cannot access the camera, let it in System Settings > Privacy & Security > Camera.

**Linux, or from source:** you need Python 3.11 to 3.13. Download this repository, then run `./start.sh`, or
`start.bat` on Windows. The first run downloads about 160 MB of models. Linux has not been tested yet.

**Building the apps:** `build.ps1` makes the Windows zip and `build_mac.sh` the Mac zip, on a Mac. For Android, run `python setup_models.py --phone` once,
then `./gradlew bundleRelease assembleRelease` in `android/`. `python android/serve.py` previews the phone app in a desktop
browser. [play/README.md](play/README.md) covers signing and publishing. The version number is in `VERSION`.

## What it looks at

More important things first. HireVue's AI scoring system only grades the words; human beings pay attention to the delivery as well.

1. **What you said.** Whether you managed to talk about what such a question requires, details, clarity, and length.
2. **How you said it.** "Ums" and "ahs," lengthy or mid-sentence pauses, intonation and pace.
3. **How you looked.** Your eyes on the camera, any indications of reading, facial expressions.

It recognizes past experience, situational, technical, unknown task, risk and ethics, opinion, market, reasons why this company, this job, you specifically, about you, case and pitch questions. It applies to any company. Copy-paste your list of questions and answer them one after another in one session, or keep them for the future.

## Scoring With an AI

The scores listed above cannot distinguish between a good answer and a fluent one. But AI can; the free ChatGPT, Gemini, or Claude will be sufficient:

1. Click on the result. The take will be duplicated on one single page, and the chat window opens.
2. Paste and send.
3. Duplicate the entire response by pressing Ctrl V (Cmd V for a Mac). All the necessary marks, corrections and verified claims will be inserted.

Alternatively, save the take as a `.md` file and attach it. If using Claude Code, navigate to the Take One folder and tell it “Review my latest answer” or “Research Acme for my interview”.

Only your query, your text, and any company information you saved are included in that file. Video and voice skills scores are not.
Privacy policy of the chat applies to pasted texts. Make sure to check a source before referencing, since chats may use pages that do not prove their claims.

## Good to know

-Scores are practice scores with manually configured thresholds; there is nothing proprietary here.
- Eye contact is scored relative to the fast calibration done at your first thinking time, and maintained as you sit at the same location. A narrow teleprompter just next to the camera lens is not detected.
- Speech recognition works only with English, and can mistake names and numbers.
- Vocal emotion is an optionally purchased 610 MB add-on under the Options tab. The license of vocal emotion is valid for noncommercial purposes only.
- When on the desktop, your takes reside in the `data` folder next to `TakeOne.exe`, or inside your copy of this repository. The Mac app stores takes in `~/Library/Application Support/Take One/data` (Finder > Go > Go to Folder). Deleting the folder will erase them. On Android, delete a take from its result page, or uninstall the app.
- The Android app doesn’t have the vocal emotion add-on, and its speech recognition selects the most probable word one at a time, so its punctuation, and with it its mid-sentence pauses, will be slightly different from that of the desktop version.
- [Privacy policy](PRIVACY.md).
## What it is based on

- [HireVue 2025 AI explainability statement](https://www.hirevue.com/wp-content/uploads/2025/10/HV_2025_AI-Explainability-Statement.pdf) and
  [assessment science paper](https://www.hirevue.com/wp-content/uploads/2023/01/2021_10_HireVue_Assessment_Science_white_paper-FINAL.pdf): transcript-only AI scoring, competencies, five levels.
- [Naim et al. 2015](https://arxiv.org/abs/1504.03425): fluency, fewer fillers, varied vocabulary and smiling went with higher ratings.
- [Basch and Melchers 2024](https://link.springer.com/article/10.1007/s10869-024-09981-4) (abstract) and [Shinya et al. 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11143298/): where off-camera looks cost most.

## Licence

MIT, see [LICENSE](LICENSE). Bundled parts keep their own licences, see [THIRD_PARTY.md](THIRD_PARTY.md).

Take One is independent and is not affiliated with or endorsed by HireVue or Anthropic.
