# LockIn — party invites, Aussie style

Hosts make an invite in 30 seconds, drop the link in the group chat, and mates RSVP from any phone (iPhone or Android) without an app or login.

| Folder | What it is |
|---|---|
| `web/` | The website. Anyone can create invites and RSVP here, on any phone. Plain HTML/JS with no build step. Published to GitHub Pages by `.github/workflows/pages.yml`. |
| `ios/` | The iPhone app (SwiftUI, Xcode 26+, iOS 17+). Built in the cloud by `.github/workflows/ios.yml`, so no Mac is needed. |
| `supabase/schema.sql` | The database: tables and all the rules. Paste it into Supabase once. |

## Version 1 features
- 8 Aussie themes (BBQ, Footy Finals, Cup Day, Chrissy Drinks, Beach Day, House Party, Knock-offs, Birthday)
- RSVP buttons: "Lock it in 🔒 / Nah yeah, maybe / Yeah nah", or plain ones
- Zero-login web RSVP with +1s
- Live guest list (first names only)
- "Who's bringing what" list that guests claim
- Hype wall comments
- Cup-style sweep draw (no money involved)
- "Chip in" note, e.g. a PayID (the app never handles money)
- Weather forecast on the invite for events within 14 days
- Add-to-calendar
- Invitation card images for Instagram Stories (9:16) and posts (4:5)
- WhatsApp, share-sheet and copy-link sharing
- A private host link to manage the event from any device

**Coming next:** Party Pass and Host+ payments, SMS reminders, shared photo roll, link previews that show each event's own details, footy tipping comp, and AI "type it, we'll make it" invites.

## Setup (one time)
1. **Database:** create a free project at supabase.com. Open SQL Editor, paste all of `supabase/schema.sql` and press Run. Then go to Project Settings → API and copy the Project URL and the anon/publishable key.
2. **Connect it:** put both values in `web/config.js` and `ios/LockIn/Core/Config.swift`. The publishable key is designed to be public; never use the `service_role` key here. Until this is done, both the website and the app run in demo mode, where data stays on that one device.
3. **Website live:** this repo must be public for free GitHub Pages. Go to Settings → Pages → Source: "GitHub Actions". Every push to `web/` then publishes to `https://<user>.github.io/<repo>/`.
4. **iPhone builds:** the same secrets as your other apps (`ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8`, `APPLE_TEAM_ID`). Then run the iOS workflow with "upload to TestFlight" ticked.

## Changing the name
Change `APP_NAME` in `web/config.js` and `appName` in `ios/LockIn/Core/Config.swift`. For the App Store, also change `CFBundleDisplayName` in `ios/project.yml`.

## How privacy works
There are no accounts, phone numbers or emails. The database tables are locked; the website and app can only call the functions in `schema.sql`. Those functions return first names only and never return tokens. Hosts are identified by a secret host token, and guests by a random token kept on their device (only hashes are stored).

## Notes
- The weather comes from Open-Meteo. Their free tier is for non-commercial use, so take a paid plan or switch provider once you're earning money.
- Every shared link currently shows the same generic preview card. Previews that show each event's own title need a small server (e.g. Vercel), which is planned for version 2.
