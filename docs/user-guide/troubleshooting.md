# Troubleshooting

Find what you see in the left column.

## Making videos

| What you see | What to do |
|---|---|
| **"Free AI limit: waiting 45s"** or **"Free image service limit"** | Normal without keys. Wait, or add free **Gemini** and **Pollinations** keys ([setup](first-time-setup.md)). |
| Video **stuck at the same %** for over 10 minutes | Check your internet. Open **Library → the project** and tap **Try again**: it continues where it stopped. |
| **"No AI writer is set up"** | Add a free Gemini or Groq key in Settings. |
| **"The free AI services are busy or your keys are invalid"** | Wait a minute and try again. In Settings, tap **Test** on each key. Add a second free key (Groq) as backup. |
| **"Strict fact-check: … must be fixed"** | Open the Fact-check panel and press **Apply fix** or **Remove sentence** on each red claim, or switch the mode to Auto. |
| **No voice / silent video** | Try again. If it keeps happening: Settings → Defaults → Voice engine → try the other option. |
| A scene shows the **same picture as the scene before** | That picture failed on all free services, so a neighbouring picture was reused. Open the scene's **Picture**, tweak the description and re-make. |
| Pictures look **off-topic** | Edit the scene's picture description to be more specific (subject, setting, action). |

## A key doesn't work

| Message after **Test** | Fix |
|---|---|
| "The key was rejected" | Copy the key again from the website. Make sure there are no spaces at the start or end. Some keys are shown only once, so create a new one. |
| "Nothing saved yet" | Paste the key and press **Save & test**. |
| "lacks permission" (Hugging Face) | Create a new token and tick **"Make calls to Inference Providers"**. |
| "hit the free limit" | The key works. You've just used today's free allowance; try again later. |

## Desktop app

| What you see | What to do |
|---|---|
| **Windows: "Windows protected your PC"** | Click **More info → Run anyway** ([details](install-windows.md)). |
| **Mac: "can't be opened"** | Right-click the app → **Open**, or System Settings → Privacy & Security → **Open Anyway**. |
| **"The video engine didn't start"** | Quit ReelForge completely and open it again. The first start can take up to a minute. If it persists, send the log file to your helper: Windows `%APPDATA%\app.reelforge.desktop\logs\engine.log`, Mac `~/Library/Logs/app.reelforge.desktop/engine.log`. |
| On an **office network**, nothing downloads | Your network may block some services. Try a home network or ask IT to allow the sites listed in [Free limits](../technical/limits-and-costs.md). |

## Phone

| What you see | What to do |
|---|---|
| **"Can't reach your ReelForge server"** | Check your internet. The free server may be restarting (wait 2 minutes). Ask the server owner to check it ([maintenance](../hosting/maintenance.md)). |
| **"Missing or wrong access token"** | Scan the pairing QR code again, or re-enter the token in Settings → Connection. |
| No **Install app** button (Android) | Chrome ⋮ menu → **Install app** / **Add to Home screen**. |
| No notifications (iPhone) | They only work when ReelForge was opened from the **Home Screen icon** (iOS 16.4+). Settings app → Notifications → ReelForge → Allow. |
| **Share** only downloads the file | Your browser can't share files directly. Use **Save**, then share from your Photos/Files app. |
