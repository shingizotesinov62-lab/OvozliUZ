# Ovozli UZ

Uzbek-language voice assistant prototype for Android, built with Kodular.

## Current prototype

- App title: OVOZLI UZ
- Main action: 🎙️ BOSHLASH
- Speech recognition component: `SpeechRecognizer1`
- Recognized speech is displayed in `Label2`

## Kodular setup

1. Create a project named **Ovozli UZ**.
2. Add a full-screen `Vertical Arrangement`.
3. Add a title label, a start button, and a status/result label.
4. Add the non-visible **Speech Recognizer** component.
5. In Blocks:
   - On `Button1.Click`, call `SpeechRecognizer1.GetText`.
   - On `SpeechRecognizer1.AfterGettingText(result)`, set `Label2.Text` to `result`.

## Important limitations

- Uzbek speech recognition depends on the speech service installed on the Android device; `uz-UZ` may not be supported on every device.
- A normal Kodular app cannot control every part of Android. System-wide actions need Android permissions and, for some features, an Accessibility Service.
- Do not put private API keys, bot tokens, or passwords in the app or this repository.
- Cloud AI features should use a secure backend so the API key stays server-side.

## Next development steps

1. Test speech recognition on the phone.
2. Add a clear listening/result state and error handling.
3. Add a small set of safe voice commands that open supported app screens or show information.
4. Export the Kodular project as an `.aia` backup and keep it separately from this text-based repository.
5. Build and test the APK on the phone.

## Project status

Prototype setup in progress. No APK is included yet.
