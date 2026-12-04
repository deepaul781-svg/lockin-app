# LockIn: App Store Connect listing (draft, not submitted)

Paste these into App Store Connect → LockIn → App Information / version page.
Everything here matches what build 1.0.0 actually does. The app has no in-app purchases yet,
so the listing doesn't mention Party Pass, Host+ or SMS top-ups; add them when those ship.

## App Information
- **Name (30 max):** LockIn: Party Invites
- **Subtitle (30 max):** Aussie invites. RSVP, no app.
- **Category:** Primary: Social Networking (matches the build's LSApplicationCategoryType). Secondary: Lifestyle.
- **Content rights:** Does not contain, show or access third-party content.
- **Age rating:** all questionnaire answers "None" / "No", except **User-generated content: Yes** (guests post first names and hype-wall messages that others can read). Expected rating: 12+ under the current questionnaire. The app has no unrestricted web access, gambling, or contests with prizes (the Cup sweep is a name draw; money stays offline).
- **Privacy Policy URL:** `<site>/privacy.html` (the website's privacy page, once main is deployed)
- **Support URL:** ⚠️ needed. Apple requires a page with a way to contact you. See "Open items" below.

## Version 1.0.0
**Promotional text (170 max)**
Arvo BBQ, Grand Final, Cup Day, Chrissy drinks. Make the invite in 30 seconds, drop the link in the group chat, and watch everyone lock in.

**Description**
Invites that actually get replies.

Make a party invite in 30 seconds, share one link in the group chat, and your mates RSVP in a tap on any phone, iPhone or Android, with no app and no login.

MADE FOR AUSSIE PARTIES
• Themes for backyard BBQs, footy finals, Melbourne Cup, Chrissy drinks, beach days, birthdays and knock-offs
• "Lock it in / Nah yeah, maybe / Yeah nah" replies, or classic Going / Maybe / Can't go
• Shows the party's local time, so the mate in Perth doesn't turn up 2½ hours early

EVERYONE CAN RSVP
• Guests just tap your link. No app, no account, no phone number
• Guests can change their reply any time, even from another device, without double-counting
• See who's coming and the head count update as replies roll in

SORT THE DETAILS
• Who's bringing what: guests claim items so you don't end up with 12 bags of chips and no ice
• Chip in: tell everyone what to pay you, paid straight from their banking app
• Cup-style sweep: draw a horse for everyone who's locked in
• Hype wall for the group's banter

SHARE IT YOUR WAY
• One tap to WhatsApp, Messages or anywhere
• Invitation cards sized for Instagram Stories and posts
• Guests add it to their calendar in a tap

PRIVATE BY DESIGN
No accounts, no ads, no phone numbers. Only the first names guests type are shown. Your private host link lets you manage the event from any device.

Works on iPhone and iPad.

An aulxapps app.

**Keywords (100 max, comma-separated, no spaces after commas)**
party,invite,rsvp,bbq,birthday,footy,melbourne cup,christmas,event,guest list,group chat,australia

(98 characters. "LockIn" and words already in the name/subtitle aren't repeated.)

**What's New**
First release.

## App Privacy ("nutrition label")
- **Tracking:** No. No ads, no analytics SDKs, no data shared with data brokers.
- **Data collected, not linked to the user** (there are no accounts):
  - Contact Info → **Name**: the first name a host or guest types. Purpose: App Functionality.
  - User Content → **Other User Content**: event details, BYO items, hype-wall messages. Purpose: App Functionality.
- **Not collected:** location, contacts, phone numbers, email, identifiers, usage data, diagnostics, payments.
- The app talks to Supabase (Sydney region) for invites. A random code per invite is stored on the device to recognise your own reply.

## Export compliance
`ITSAppUsesNonExemptEncryption = false` is already in Info.plist (HTTPS only), so no questions on upload.

## Screenshots
Already generated: `appstore/screenshots/iphone-6.9/` and `appstore/screenshots/ipad-13/`.

## Open items before submitting for review (need Prabhdeep)
1. **Support URL with a contact method.** The site has no contact page and no support email is set up. Choose an address (a free alias on a domain you own, or a free email account) and a support page can be added to the site in a few minutes. Not created here because it would publish a contact address you haven't chosen.
2. **Merge develop → main** to deploy the website and database changes the app relies on (time zone column, host reply keyed to the host link). Earlier TestFlight builds keep working after the migration (they never read the host's own reply).
3. **App Review notes:** "No login needed. Tap + to make an invite; the share link opens a web page where guests RSVP. Use any name." No demo account required.
