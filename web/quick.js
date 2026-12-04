/* "Type it, we'll make it": turns a line like "BBQ at mine Saturday 4pm, $20 for meat"
   into the create form's fields. Plain rules, runs on the phone, nothing is sent anywhere. */
(function (root) {
  const THEME_WORDS = [
    ["cup", /\b(melbourne cup|cup day|the cup|races|sweep)\b/i],
    ["footy", /\b(footy|grand final|gf|afl|nrl|state of origin|origin)\b/i],
    ["chrissy", /\b(chrissy|christmas|xmas)\b/i],
    ["bday", /\b(birthday|bday|b'day|\d{1,2}(st|nd|rd|th) birthday|\d{2}(st|nd|rd|th)\b)/i],
    ["beach", /\b(beach|swim|surf)\b/i],
    ["knockoffs", /\b(knock-?offs?|after work|friday drinks|work drinks)\b/i],
    ["bbq", /\b(bbq|barbie|barbecue|snags?)\b/i],
    ["house", /\b(house party|housewarming|party|drinks)\b/i]
  ];
  const DAYS = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"];
  const MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
  const pad = n => String(n).padStart(2, "0");
  const ymd = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

  // The next date (today or later) with this month and day.
  function upcoming(now, m, d) {
    const t = new Date(now.getFullYear(), m, d);
    if (t < new Date(now.getFullYear(), now.getMonth(), now.getDate())) t.setFullYear(t.getFullYear() + 1);
    return t;
  }
  function firstTuesdayOfNov(y) { const d = new Date(y, 10, 1); d.setDate(1 + ((2 - d.getDay() + 7) % 7)); return d; }

  function findDate(s, now) {
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const add = n => { const d = new Date(today); d.setDate(d.getDate() + n); return d; };
    if (/\b(today|tonight|this arvo)\b/i.test(s)) return today;
    if (/\b(tomorrow|tmrw|tmr)\b/i.test(s)) return add(1);
    if (/\b(new year'?s eve|nye)\b/i.test(s)) return upcoming(now, 11, 31);
    if (/\bboxing day\b/i.test(s)) return upcoming(now, 11, 26);
    if (/\bchristmas (day|lunch)\b/i.test(s)) return upcoming(now, 11, 25);
    if (/\baustralia day\b/i.test(s)) return upcoming(now, 0, 26);
    if (/\b(melbourne cup|cup day)\b/i.test(s) && !/\d/.test(s.replace(/\d{1,2}(:\d{2})?\s*(am|pm)/gi, ""))) {
      let d = firstTuesdayOfNov(now.getFullYear()); if (d < today) d = firstTuesdayOfNov(now.getFullYear() + 1); return d;
    }
    let m;
    // 26/1, 26/01/2027, 26-1
    if ((m = s.match(/\b(\d{1,2})[\/.-](\d{1,2})(?:[\/.-](\d{2,4}))?\b/))) {
      const d = +m[1], mo = +m[2] - 1; let y = m[3] ? +m[3] : null; if (y && y < 100) y += 2000;
      if (d >= 1 && d <= 31 && mo >= 0 && mo <= 11) return y ? new Date(y, mo, d) : upcoming(now, mo, d);
    }
    // 26 Jan, 26th of January, Jan 26
    const mon = "(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*";
    if ((m = s.match(new RegExp(`\\b(\\d{1,2})(?:st|nd|rd|th)?(?: of)? ${mon}\\b`, "i")))) return upcoming(now, MONTHS.indexOf(m[2].slice(0, 3).toLowerCase()), +m[1]);
    if ((m = s.match(new RegExp(`\\b${mon} (\\d{1,2})(?:st|nd|rd|th)?\\b`, "i")))) return upcoming(now, MONTHS.indexOf(m[1].slice(0, 3).toLowerCase()), +m[2]);
    // (this|next) saturday / sat. "Next Saturday" is taken as the coming one, as most people mean it.
    if ((m = s.match(/\b(this |next )?(sun|mon|tue|tues|wed|thu|thur|thurs|fri|sat)(?:day|urday|nesday|sday|rsday)?\b/i))) {
      const want = DAYS.findIndex(d => d.startsWith(m[2].slice(0, 3).toLowerCase()));
      let n = (want - today.getDay() + 7) % 7;
      if (n === 0 && !/this/i.test(m[1] || "")) n = 7;
      return add(n);
    }
    if (/\bweekend\b/i.test(s)) return add((6 - today.getDay() + 7) % 7 || 7);
    return null;
  }

  function findTime(s) {
    let m;
    if ((m = s.match(/\b(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)\b/i))) {
      let h = +m[1] % 12; if (/pm/i.test(m[3])) h += 12;
      return `${pad(h)}:${m[2] || "00"}`;
    }
    if ((m = s.match(/\b([01]?\d|2[0-3]):([0-5]\d)\b/))) return `${pad(+m[1])}:${m[2]}`;
    if (/\bnoon|midday\b/i.test(s)) return "12:00";
    if (/\b(brekkie|breakfast|brunch)\b/i.test(s)) return /brunch/i.test(s) ? "10:30" : "09:00";
    if (/\blunch\b/i.test(s)) return "12:30";
    if (/\b(arvo|afternoon)\b/i.test(s)) return "15:00";
    if (/\b(dinner|tea)\b/i.test(s)) return "18:30";
    if (/\b(tonight|evening|drinks|knock-?offs?)\b/i.test(s)) return "18:00";
    return null;
  }

  // "at Glenelg Beach", "@ the Royal Hotel". "at mine" / "at my place" stay out of the address.
  function findPlace(s) {
    const m = s.match(/(?:\bat|@)\s+(.+?)(?=\s*(?:,|;|\bon\b|\bfrom\b|\bthis\b|\bnext\b|\btomorrow\b|\btonight\b|\btoday\b|\b\d{1,2}([:.]\d{2})?\s*(am|pm)\b|\b(?:sun|mon|tue|wed|thu|fri|sat)[a-z]*\b|\$|$))/i);
    if (!m) return "";
    const p = m[1].trim();
    if (/^(mine|my (place|house|joint)|home|ours|our (place|house)|\d)/i.test(p)) return "";
    return p.replace(/\s+/g, " ").slice(0, 160);
  }

  function findChip(s) {
    const m = s.match(/\$\s?(\d+(?:\.\d{2})?)(\s*(?:each|pp|a head|per person|for [a-z &]+))?/i);
    return m ? `$${m[1]}${m[2] ? " " + m[2].trim() : " each"}` : "";
  }

  // "Sam's 30th", "Mia's birthday", "Grand Final Day": a short title in the text, if there is one.
  function findTitle(s, theme, themes) {
    let m;
    if ((m = s.match(/\b([A-Z][a-z]+(?:'s|’s) (?:\d{1,2}(?:st|nd|rd|th)|birthday|bday|engagement|farewell|housewarming|send-?off)(?: (?:party|drinks|bbq|lunch|dinner))?)/))) return m[1].replace("’", "'");
    if ((m = s.match(/\b(housewarming|farewell|engagement party|baby shower|send-?off|reunion|trivia night|games night)\b/i))) return m[1][0].toUpperCase() + m[1].slice(1).toLowerCase();
    return (themes[theme] && themes[theme].title) || "";
  }

  function parse(text, now = new Date(), themes = (root.LK && root.LK.THEMES) || {}) {
    const s = String(text || "").slice(0, 300);
    const theme = (THEME_WORDS.find(([, re]) => re.test(s)) || ["bbq"])[0];
    const date = findDate(s, now), time = findTime(s);
    return {
      theme, title: findTitle(s, theme, themes),
      date: date ? ymd(date) : null, time,
      location: findPlace(s), chip_in: findChip(s),
      sweep: theme === "cup"
    };
  }

  root.LKQuick = { parse };
  if (typeof module !== "undefined") module.exports = { parse };
})(typeof window !== "undefined" ? window : globalThis);
