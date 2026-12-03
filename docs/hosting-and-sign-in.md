# Hosting the app and turning on sign-in

Three separate jobs, all free. Do Part 1 first; the other two build on it and can be done in either order.

- **Part 1** puts the app on the internet (Streamlit Community Cloud), so a lead can open the chat on their phone.
- **Part 2** makes the closer and the owner sign in with Google. Leads never sign in.
- **Part 3** gives the hosted app a permanent database (Supabase), so leads are kept when the app restarts.

Part 1 is done and working. Parts 2 and 3 have not been tested on the real services yet. Their code
paths are covered by tests on this laptop; the first real connection is the test.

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

- **The hosted database is temporary until Part 3 is done.** When the app restarts or is redeployed,
  real leads are wiped and the sample data loads again. Until then, use **All leads →
  Export to CSV** after a test session to keep the results.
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
2. Replace the contents with this, filling in your own values. If you already did Part 3, keep
   your `DATABASE_URL` line as well, above `[auth]`:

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

---

## Part 3 — A permanent database on Supabase (about 10 minutes)

Supabase is a free hosted database (Postgres). Once the hosted app knows its address, every lead,
link click, setting and offer edit is saved there and kept when the app restarts. Your laptop
keeps using its own local file, so nothing you try on the laptop touches the real data.

### 3a. Create the Supabase project

1. Go to **supabase.com**, click **Start your project** and sign in with your GitHub account.
2. Click **New project**. If it asks for an organization first, create one on the **Free** plan.
3. Fill in:
   - **Project name:** `sunsettr-class`
   - **Database password:** click **Generate a password**, then **Copy**, and keep it somewhere
     safe for step 3b. If you type your own instead, use letters and digits only: symbols such as
     `@`, `#` or `/` break the address in the next step.
   - **Region:** choose **East US (North Virginia)**. It is the closest to where the app runs,
     which keeps the pages fast.
4. Click **Create new project** and wait a minute or two until it is ready.

You do not need to create any tables. The app creates them the first time it connects.

### 3b. Copy the database address

1. At the top of the Supabase project page, click **Connect**.
2. Find the section called **Session pooler** and copy its connection string. It looks like this:

   ```
   postgresql://postgres.abcdefghijklmnop:[YOUR-PASSWORD]@aws-0-us-east-1.pooler.supabase.com:5432/postgres
   ```

   Take the **Session pooler** one (it ends in `:5432/postgres` and its host contains `pooler`).
   The one called "Direct connection" does not work from the host.
3. Paste it into a text editor and make two changes:
   - Replace `[YOUR-PASSWORD]`, square brackets included, with the password from step 3a.
   - Add `?sslmode=require` at the very end.

   The result looks like
   `postgresql://postgres.abcdefghijklmnop:Xy12ab34Cd56@aws-0-us-east-1.pooler.supabase.com:5432/postgres?sslmode=require`.

Treat this line like a password: anyone who has it can read and change the database. Do not paste
it into a chat, an email or a file in the project folder.

### 3c. Give the address to the hosted app

1. On **share.streamlit.io**, open your app's menu (⋮) → **Settings** → **Secrets**.
2. Add this line directly under the `GEMINI_API_KEY` line (and above `[auth]`, if you have that
   section), with your own address between the quotes:

   ```toml
   DATABASE_URL = "paste-the-address-from-step-3b"
   ```

3. Click **Save**. The app restarts.

### 3d. Check it

1. Open the app, sign in as the owner and open **Settings**. The **Database** section should say
   **Supabase** and show how many leads are saved.
2. Open the lead simulation link, go through a chat, and check that the new lead appears under
   **All leads**.
3. On **share.streamlit.io**, open the app's menu (⋮) → **Reboot**. When it is back, the lead from
   step 2 should still be there. That is the proof the data is permanent.
4. In Supabase, **Table Editor** now shows three tables: `leads`, `clicks` and `notes`.

### Good to know

- **Your laptop still uses the local file** (`sunsettr.db`), because the address is only in the
  hosted app's secrets. Keep it that way: do not add `DATABASE_URL` to the `.env` file, or practice
  runs on the laptop would write into the real database.
- **Supabase pauses a free project after about a week without use.** Open the app the day before
  a demo. If it shows "The app could not reach its database", open the project on supabase.com
  and click **Restore**.
- **The sample leads live in the same database**, marked as samples, and are refreshed once a day
  so their dates stay around today. Real leads are never touched by that refresh.
  The **Reset the workspace to sample data** button in Settings still wipes real leads too, now permanently.
- **Supabase shows a note that the tables have "row level security" on with no policies.** That is
  on purpose: it closes Supabase's public web API for these tables. The app is not affected, because
  it connects with the database password.
- **Forgot the password?** In Supabase, click **Database** in the left sidebar, then **Settings** → **Reset database
  password**, then update the address in the app's secrets.

### If something goes wrong

| What you see | Likely cause |
|---|---|
| "The app could not reach its database" | A wrong password, the brackets around the password were left in, the wrong connection string (not Session pooler), or the Supabase project is paused |
| Settings → Database still says "Local file" | The `DATABASE_URL` line is missing, misspelled, or sits below `[auth]` or `[roles]` in the secrets box (it must be above them) |
| The app shows an error right after saving secrets | A missing quote mark around the address |

To see the exact reason, open the app's **Manage app** panel (bottom right of the hosted app when
you are signed in to Streamlit) and read the last lines of the log.
