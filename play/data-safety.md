# Play Console answers

What to enter in Play Console for Take One, and why each answer is true. Check each one against the build you upload.

## Data safety

Google counts data as **collected** only when it is sent off the device, and as **shared** only when it goes to
another company. Data handled on the device alone is neither.

| Question | Answer | Why |
|---|---|---|
| Does your app collect or share any of the required user data types? | **No** | Video, audio, transcripts, questions and scores never leave the phone. The manifest has no `INTERNET` permission, so the app cannot send anything. |
| Is all of the user data collected by your app encrypted in transit? | Not asked once you answer No | |
| Do you provide a way for users to request that their data is deleted? | Not asked once you answer No | Takes can still be deleted in the app, and uninstalling removes everything. |

About marking with an AI chat: the app puts text on the clipboard and opens a chat website in the browser. The user
pastes and sends it there themselves, and the app is not involved in the sending. That is not collection or sharing
by the app. The privacy policy says so plainly.

Before each release, confirm these still hold:

- `android/app/src/main/AndroidManifest.xml` still has no `INTERNET` permission.
- No analytics, crash reporting or ads library has been added.

## App content

| Item | Answer |
|---|---|
| Privacy policy | The URL of `PRIVACY.md` on GitHub, for example `https://github.com/OWNER/take-one/blob/main/PRIVACY.md`. Replace `CONTACT_LINK` in it first. The app also shows the same policy under Privacy. |
| Ads | No ads |
| App access | All functionality is available without special access (no login) |
| Content rating (IARC questionnaire) | Category: Utility, Productivity, Communication or Other. Answer No to violence, sexuality, language, controlled substances, gambling, user-to-user interaction, sharing location and digital purchases. Expect Everyone / PEGI 3. |
| Target audience | 18 and over only. It is for job interview practice and is not designed for children. |
| News app | No |
| Health apps | No, it is not a health app |
| Financial features | None |
| Government app | No |
| Data safety | As above |
| Advertising ID | Not used. The app declares no `AD_ID` permission. |

## Permissions

Camera and microphone are ordinary runtime permissions and need no declaration form. Android asks the first time you
open the recording room.

## Store settings

| Item | Suggestion |
|---|---|
| App category | Education |
| Tags | Interview practice, Education |
| Contact email | Required and shown publicly. Use one you are happy to publish. |
| Website | The GitHub repository |
