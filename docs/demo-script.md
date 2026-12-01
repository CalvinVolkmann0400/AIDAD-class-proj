# Two-minute live demo script

The path: **sign-in screen → "See it as a lead" (the phone: post, chat, booking) → sign in as the
closer (the new call is in Appointments) → sign out → sign in as the owner (Overview).**
You switch views by signing out and signing in as the other demo account. There is no role switch
inside the app. On the hosted copy with Google sign-in, use the owner and closer Google accounts
instead of the demo buttons; the rest is the same.

Typing two answers shows the AI really choosing its questions. Everything after the chat reads
saved leads from the database, so it cannot stall.

## Before class (five minutes)

1. Open a terminal in the project folder and start the app:

   ```bash
   uv run streamlit run app.py
   ```

2. The browser opens at `http://localhost:8501` on the **sign-in screen**.
3. Click **Owner · Maya Coaching**, open **Settings**, and click **Test the AI connection**.
   - "success" means the live chat is safe to try.
   - If it fails or takes more than about 10 seconds, play the lead by tapping the suggested
     replies only (Step 1 still works, it just uses the practice script).
4. Click **Sign out** in the sidebar to get back to the sign-in screen.
5. Make the browser text bigger (Ctrl and +) so the back row can read it.

## The demo

### Step 1 — the lead, live (about 60 seconds)

On the sign-in screen click **See it as a lead**.

**Say:** "A lead never signs in. They see a post from the business on social media and tap the link."

Click **Take the 2-minute chat** on the post. Type a name (for example `Alex Morgan`) and an
email, then click **Start**.

**Say:** "The first message says it's an AI. The bar at the top fills as it learns what the closer
needs, and the buttons are suggested replies, so the lead can tap instead of type."

Type the first answer (or tap a suggestion):

> I lost two big clients this spring and my income has been up and down ever since.

Wait for the reply (the spinner says "AI is thinking", usually 2 to 5 seconds). Then type a
second answer with a question back to the AI:

> I tried an online course last year. How much does your program cost?

**Say:** "It may only answer from the offer file, so the price is the one in the file."

Finish with the suggested replies (the full ones, not "Not sure"). When the chat ends:

**Say:** "Now my code scores the chat and decides whether this lead qualifies. Qualified leads
pick a time right here; everyone else gets a polite 'not the right fit right now'."

Pick a day and a time and click **Confirm call**. Point at **You're booked** and the
confirmation line.

### Step 2 — the closer (about 30 seconds)

Click **Sign in** under the phone, then **Closer · Jordan**.

**Say:** "This is Jordan. Upcoming calls by day, and the lead we just booked is already here."

Click **Open** on the new lead (or on **Sam Rivera**).

**Say:** "Before the call Jordan reads this brief: three lines of summary, the lead's own words,
what's still unknown, and an opening line. The AI gave six scores with a quote for each, and my
code checked that every quote really appears in the chat." Click the **Score** tab to show it.

### Step 3 — the owner (about 30 seconds)

Click **Sign out**, then **Owner · Maya Coaching**.

**Say:** "The owner gets the bird's-eye view: qualified calls booked at the top, then the
rates, and the funnel from link click to closed deal, with the step that loses the most people in
pink."

Scroll to **Does the score predict sales** (the score bands).

**Say:** "This is the honest test of the idea: do higher scores close more? Right now it's
sample data, so it's an illustration. Collecting real results is the next step."

## If something goes wrong

| What you see | What to do | What to say |
|---|---|---|
| The spinner runs longer than about 10 seconds | Click **Restart simulation** and tap the suggested replies, or go to Step 2 | "The free AI tier is busy, so let me show what the closer sees." |
| A red box: "The AI could not finish this step" | Click **Try again** once; if it fails again, go to Step 2 | "This is the failure handling: it tells me honestly instead of making something up." |
| Orange **Practice mode** banner | Carry on: tap the full suggested replies to play a strong lead | "This is the practice script, so the questions are fixed." |
| The lead gets the not-a-fit ending | Say why, then **Restart simulation** and give fuller answers | "Short, unsure answers don't reach the threshold, so no call is booked." |
| The app will not start at all | Use the screenshots in `docs/screenshots/` on the slides (they show the previous build: retake them from the new screens before the demo) | "Here are screenshots from last night's run." |

## Good to know

- The free AI tier allows only a limited number of requests a day. One live chat is fine; do not run five in a row right before class.
- The closer and owner pages never call the AI, so Steps 2 and 3 always work.
- Refreshing the lead's phone carries on with the same lead, because the address bar holds that lead's code. **Restart simulation** starts a new visitor from the post.
- Refreshing a closer or owner page with the demo accounts goes back to the sign-in screen. Just pick the account again.
- The qualify threshold is in **Settings** (60 by default). Raising it is an easy way to show the not-a-fit ending.
- Dashboards show a "Sample data is on" badge. If asked: the sample leads' chats and briefs came from the real AI; their scores were converted by hand and their call results are made up. The **Sample data** switch on the Overview turns them off.
- Worth showing if there is time: **Download brief** on a lead, and **Export to CSV** on **All leads**.

## Rehearse

- Run the whole path twice with a timer. Aim for two minutes.
- Practise the two sentences about the quote check in Step 2. They are the most important part.
- Practise the not-a-fit path once, so it feels normal if it happens live.
