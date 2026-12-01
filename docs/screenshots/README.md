# Screenshots

> **All of these show the previous build and need retaking.** The app was rebuilt on 1 December:
> the start screen is now a sign-in screen, the lead simulation opens on a social post inside a
> phone, the closer has **Appointments** and **Lead file**, and the owner has **Overview**,
> **All leads**, **Lead file**, **Offer** and **Settings**. The files are kept until the new ones
> replace them; do not put them on a slide as they are.

Full-page screenshots taken from the running app with the sample data loaded. They are tall, so
crop them to fit a slide. Slide-shaped crops of the main ones are in `slides/`.

| File | Screen | Taken |
|---|---|---|
| `0-start.png` | Start screen in local mode: open the lead chat, the closer workspace or the owner workspace | 30 Nov |
| `1-lead-chat.png` | What the lead sees: only the chat, ending with the confirmed call time | 30 Nov |
| `1b-lead-pick-time.png` | The lead picking their own call time after the chat | 30 Nov |
| `2-closer-dashboard.png` | Closer: numbers, upcoming calls with links, needs attention | 30 Nov |
| `3-closer-calendar.png` | Closer: upcoming calls by day and call history | 30 Nov |
| `4-lead-brief.png` | A lead's file: the pre-call brief with the score beside it, and the download button | 30 Nov |
| `5-lead-score.png` | A lead's file: six score cards with short, checked quotes | 30 Nov |
| `6-owner-funnel.png` | Owner: the funnel level by level, biggest leak, results by score band | **17 Nov, out of date** |
| `7-owner-leads.png` | Owner: every lead in one table | **17 Nov, out of date** |
| `8-offer-file.png` | Owner: the offer file the AI answers from | **17 Nov, out of date** |
| `9-settings.png` | Owner: lead chat link, AI connection, sample data | **17 Nov, out of date** |

The "Taken" dates are from the previous build; every row above needs retaking from the new screens.

## How to take one yourself

1. Start the app: `uv run streamlit run app.py`
2. Sign in with a demo account (or open **See it as a lead**) and open the page you want.
3. Press **Windows + Shift + S**, drag a box around the browser window, and the picture is copied.
4. Paste it straight into PowerPoint (Ctrl + V), or open Paint, paste, and save it into this folder.
