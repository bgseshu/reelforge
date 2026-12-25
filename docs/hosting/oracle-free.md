# Free server on Oracle Cloud (recommended)

Oracle's **Always Free** plan includes a powerful ARM server (up to 4 processors and 24 GB memory) at no cost, with no time limit.

**What you need:** an email address, a phone number, and a credit/debit card (identity check only; Always Free resources are never charged), plus a Windows or Mac computer for the setup.
**How long it takes:** about 30 minutes.

## Part 1: Create the account

1. Go to **[oracle.com/cloud/free](https://www.oracle.com/cloud/free/)** and click **Start for free**.
2. Fill in your country, name and email, and verify the email.
3. Choose a password and a **Cloud Account Name** (any name, e.g. `myreels`).
4. **Home Region:** pick the one closest to you. *This can't be changed later.*
5. Enter your address and card details for verification (you may see a small temporary hold that's released).
6. Wait for the "account is ready" email (usually a few minutes), then sign in at **cloud.oracle.com**.

## Part 2: Create the server

1. In the menu (☰, top left) open **Compute → Instances** and click **Create instance**.
2. **Name:** `reelforge`.
3. **Image and shape** → click **Edit**:
    - **Change image** → choose **Ubuntu** → **Canonical Ubuntu 24.04** → **Select image**.
    - **Change shape** → **Ampere** → tick **VM.Standard.A1.Flex** → set **OCPUs: 4** and **Memory: 24 GB** → **Select shape**. It shows the *Always Free-eligible* label.
4. **Networking:** keep "Create new virtual cloud network" and make sure **Assign a public IPv4 address** is on.
5. **Add SSH keys:** choose **Generate a key pair for me** and click **Save private key**. Keep this file safe; it's the key to your server.
6. Click **Create**. After 1–2 minutes the status turns green: **Running**. Copy the **Public IP address** (e.g. `141.145.10.20`).

!!! warning ""Out of capacity" error?"
    Free ARM servers are popular. Try again later, choose a different *Availability domain* in step 4, or use **2 OCPUs / 12 GB** (still plenty).

## Part 3: Open the web ports

1. On the instance page, click the **Virtual cloud network** link → **Security** (or **Security Lists**) → the **Default Security List**.
2. Click **Add Ingress Rules** and enter:
    - **Source CIDR:** `0.0.0.0/0`
    - **IP Protocol:** TCP
    - **Destination Port Range:** `80,443`
3. Click **Add Ingress Rules**.

## Part 4: Install ReelForge (one command)

**Connect to the server:**

=== "Mac"
    1. Open **Terminal** (Applications → Utilities).
    2. Type the following, replacing the file name and IP with yours (drag the key file into the window to fill in its path):
       ```
       chmod 600 ~/Downloads/ssh-key-*.key
       ssh -i ~/Downloads/ssh-key-*.key ubuntu@YOUR.IP.ADDRESS
       ```
    3. Type `yes` when asked.

=== "Windows"
    1. Open **PowerShell** (Start menu → type "PowerShell").
    2. Type, replacing the file name and IP with yours:
       ```
       ssh -i $HOME\Downloads\ssh-key-2026-12-25.key ubuntu@YOUR.IP.ADDRESS
       ```
    3. Type `yes` when asked.

**Then copy-paste this one line** into the same window and press Enter:

```
curl -fsSL https://raw.githubusercontent.com/YOUR-GITHUB-NAME/reelforge/main/deploy/install.sh | REELFORGE_REPO=https://github.com/YOUR-GITHUB-NAME/reelforge.git bash
```

*(Replace `YOUR-GITHUB-NAME` with the GitHub account that has the ReelForge code.)*

It installs everything automatically (5–10 minutes). When asked for a domain, just press **Enter** to get a free automatic address.

At the end you'll see:

```
  ReelForge server is running!
  Server address:  https://141.145.10.20.sslip.io
  Access token:    Xy7…
```

**Write both down.** You need them to connect phones. (To see them again later: `cat ~/reelforge/deploy/.env`.)

## Part 5: Add your free keys to the server

Easiest: open the ReelForge app on a phone or computer, connect to the server ([Connect a phone](connect-phone.md)), then go to **Settings** and add keys there. They're saved on the server.

**Next:** [Put the phone app online](mobile-app.md)
