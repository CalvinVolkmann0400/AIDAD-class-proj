# Hosting the app and turning on sign-in

Two separate jobs, both free. Do Part 1 first; Part 2 needs the web address that Part 1 gives you.

- **Part 1** puts the app on the internet (Streamlit Community Cloud), so a lead can open the chat on their phone.
- **Part 2** makes the closer and the owner sign in with Google. Leads never sign in.

Neither part has been tested on the real services yet. The code paths are covered by tests on this
laptop; the first real deploy is the test.

---

## Part 1 — Host it on Streamlit Community Cloud (about 10 minutes)

### Before you start

- The code must be on GitHub (it is: `AIDAD-class-proj`, branch `master`).
- Have your Gemini API key ready to paste (from Google AI Studio, project `demoproject`).

### Steps

1. Go to **share.streamlit.io** and sign in with your GitHub account.
2. Click **Create app** (top right), then **Yup, I have an app**.
3. Fill in:
   - **Repository:** `CalvinVolkmann0400/AIDAD-class-proj`
   - **Branch:** `master`
   - **Main file path:** `app.py`
4. In **App URL**, choose a short name, for example `sunsettr-demo`. Your address becomes
   `https://sunsettr-demo.streamlit.app`. Write it down; Part 2 needs it.
5. Click **Advanced settings**.
   - **Python version:** choose **3.13**.
   - **Secrets:** paste this one line, with your real key between the quotes:

     ```toml
     GEMINI_API_KEY = "paste-your-key-here"
     ```

6. Click **Save**, then deploy. The first start takes a few minutes while it installs the packages
   (it reads them from `uv.lock`).
7. Open your address. You should see the sign-in screen. Click the **Owner** demo account, open **Settings** and click
   **Test the AI connection**. "success" means the hosted copy can reach the AI.

### Good to know

- **The hosted database is temporary.** When the app restarts or is redeployed, real leads are
  wiped and the sample data loads again. After a test session, use **All leads →
  Export to CSV** to keep the results.
- **It may go to sleep** when nobody uses it for a while. Open it a few minutes before a demo.
- **Every push to `master` redeploys it** automatically.
- Until Part 2 is done, the sign-in screen offers the two demo accounts (Owner and Closer), so anyone
  with the address can open the owner's and the closer's views. Once Google sign-in is set up, the demo
  accounts disappear and each Google address gets the owner's view, the closer's view, or no access.

---

## Part 2 — Google sign-in for the closer and the owner (about 15 minutes)

### 2a. Create the Google sign-in credentials

Use a **new** Google Cloud project with no billing. Do **not** use the `sunsettr` project.

1. Go to **console.cloud.google.com**. In the project picker at the top, click **New project**,
   name it `sunsettr-class-login`, and create it. Make sure it is selected.
2. Go to **console.cloud.google.com/auth/overview** and click **Get started**.
3. **Branding:** enter an app name (`Sunsettr`) and your email as the support email.
   If it asks for an authorized domain, use `example.com`. Click **Save**.
4. **Audience:** leave it on *Testing*. Under **Test users**, click **Add users** and add every Google
   address that should be able to sign in (yours, and whoever plays the closer). Click **Save**.
5. **Clients:** click **Create client**.
   - **Application type:** Web application
   - **Name:** `Sunsettr web`
   - Skip "Authorized JavaScript origins".
   - Under **Authorized redirect URIs**, click **Add URI** twice and enter both:
     - `http://localhost:8501/oauth2callback`
     - `https://YOUR-APP-NAME.streamlit.app/oauth2callback` (your address from Part 1)
6. Click **Create**. Copy the **Client ID** and the **Client secret** somewhere safe for the next step.

### 2b. Make a cookie secret

In a terminal in the project folder, run:

```bash
uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Copy the line it prints. It is a random password the app uses to protect the sign-in cookie.

### 2c. Add the secrets to the hosted app

1. On **share.streamlit.io**, open your app's menu (⋮) → **Settings** → **Secrets**.
2. Replace the contents with this, filling in your own values:

   ```toml
   GEMINI_API_KEY = "paste-your-key-here"

   [auth]
   redirect_uri = "https://YOUR-APP-NAME.streamlit.app/oauth2callback"
   cookie_secret = "paste-the-random-line-from-step-2b"
   client_id = "paste-the-client-id"
   client_secret = "paste-the-client-secret"
   server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"

   [roles]
   owner_emails = ["your-google-address@gmail.com"]
   closer_emails = ["the-closers-google-address@gmail.com"]
   ```

3. Click **Save**. The app restarts.

### 2d. Check it

1. Open your address. The sign-in screen now shows **Sign in with Google** instead of the two
   demo accounts.
2. Sign in with the owner address. You should land on the owner's **Overview**, and
   **Settings → Sign-in** should say "Google sign-in".
3. In a private browser window, open `https://YOUR-APP-NAME.streamlit.app/?lead=new`.
   The lead simulation should open with no sign-in.
4. Sign in with an address that is on neither list. You should see "No access".

### How it behaves once sign-in is on

- **Owner:** gets only the owner's pages (Overview, All leads, Lead file, Offer, Settings).
- **Closer:** gets only Appointments and the lead file.
- **Lead:** opens the simulation link, never signs in, and never sees anything else.
- **Sign out** in the sidebar goes back to the sign-in screen. There is no role switch inside the
  app; to show another view, sign in with the other account.
- **Anyone else:** "No access".

### Sign-in on your laptop too (optional)

Create a file `.streamlit/secrets.toml` in the project folder with the same contents as step 2c,
but with `redirect_uri = "http://localhost:8501/oauth2callback"`. That file is git-ignored, so it
is never committed. Without it, the laptop copy uses the two demo accounts on the sign-in
screen (Owner and Closer), which need no password.

### If something goes wrong

| What you see | Likely cause |
|---|---|
| Google says "redirect_uri_mismatch" | The address in **Authorized redirect URIs** does not exactly match `redirect_uri` in the secrets |
| Google says "Access blocked" | The address you signed in with is not in **Test users** |
| "No access" after signing in | The address is not in `owner_emails` or `closer_emails` |
| The app shows an error right after saving secrets | A typo in the secrets box: check every quote mark and square bracket |
