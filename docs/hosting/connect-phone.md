# Connect a phone

A phone needs two things: your **server address** and **access token** (both shown at the end of the server install).

## Option A: QR code (easiest)

1. On a computer, open your phone-app address (e.g. `https://reelforge.pages.dev`) in a browser.
2. Go to **Settings → Connection**, enter the server address and token, and tap **Save & connect**. You'll see "Connected".
3. Scroll to **Pair a phone** → **Show QR code**.
4. On the phone, point the camera at the code and tap the link.
5. The app opens and says **"Phone connected to your ReelForge server"**. Now [install it to the home screen](../user-guide/install-android.md) ([iPhone](../user-guide/install-iphone.md)).

!!! warning
    The QR code contains your access token. Only share it with people you trust. To lock everyone out, change `REELFORGE_API_TOKEN` on the server ([maintenance](maintenance.md)).

## Option B: type it in

1. Open the phone-app address on the phone.
2. Go to **Settings → Connection**.
3. Enter the **Server address** (e.g. `https://141.145.10.20.sslip.io`) and the **Access token**.
4. Tap **Save & connect**. You should see "Connected".
