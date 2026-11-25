# Take One

Practise recorded video interviews. Answer a question on camera, then see the three things to fix first.

Everything runs on your own computer. Your recordings never leave it.

![Results page](docs/review.png)

## Get it

**Windows:** download `TakeOne-windows.zip` from [Releases](../../releases), unzip it, and double-click `TakeOne.exe`.
Nothing to install. It opens in your browser and works offline. Windows may warn that the app is from an unknown
publisher, because it is not signed: choose More info, then Run anyway.

**Mac, Linux, or from source:** you need Python 3.10 to 3.13. Download this repository, then run `./start.sh`, or
`start.bat` on Windows. The first run downloads about 160 MB of models. Mac and Linux have not been tested yet.

Use a recent Chrome or Edge.

## What it looks at

Most important first. HireVue says its AI scores only the words; people also notice the delivery.

1. **What you said.** Whether you covered what that kind of question needs, specifics, clarity and length.
2. **How you said it.** Ums and ahs, long or mid-sentence pauses, tone and pace.
3. **How you looked.** Eyes on the lens, signs of reading, expression.

It knows past-experience, situational, technical, unfamiliar-task, risk and ethics, opinion, market, why this firm, why this
role, why you, about you, case and pitch questions. It works for any company. Paste a list to save many at once.

## Marking with Claude

The scores above cannot tell a good answer from a fluent one. Claude can.

- **Claude Code:** open the Take One folder and say "Review my latest answer" or "Research Acme for my interview". Claude marks
  the content, checks company and market claims against sources, and the review appears in the app.
- **Any other AI:** press "Copy for any AI chat" on a result.

Only the text you choose to have reviewed is shared.

## Good to know

- These are practice scores with hand-set thresholds, not any employer's.
- Eye contact is measured against a quick calibration. A narrow teleprompter right beside the lens is not caught.
- Speech recognition is English only, and can mishear names and figures.
- Vocal emotion is an optional 610 MB add-on under Options. Its licence allows non-commercial use only.
- Your takes are in the `data` folder. Delete the folder to delete them.

## What it is based on

- [HireVue 2025 AI explainability statement](https://www.hirevue.com/wp-content/uploads/2025/10/HV_2025_AI-Explainability-Statement.pdf) and
  [assessment science paper](https://www.hirevue.com/wp-content/uploads/2023/01/2021_10_HireVue_Assessment_Science_white_paper-FINAL.pdf): transcript-only AI scoring, competencies, five levels.
- [Naim et al. 2015](https://arxiv.org/abs/1504.03425): fluency, fewer fillers, varied vocabulary and smiling went with higher ratings.
- [Basch and Melchers 2024](https://link.springer.com/article/10.1007/s10869-024-09981-4) (abstract) and [Shinya et al. 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11143298/): where off-camera looks cost most.

## Licence

MIT, see [LICENSE](LICENSE). Bundled parts keep their own licences, see [THIRD_PARTY.md](THIRD_PARTY.md).

Take One is independent and is not affiliated with or endorsed by HireVue or Anthropic.
