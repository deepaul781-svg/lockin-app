// Checks web/quick.js ("type it, we'll make it"). Run: node tests/quick_test.js
const { parse } = require("../web/quick.js");
const THEMES = { bbq: { title: "Arvo BBQ at mine" }, footy: { title: "Grand Final Day" }, cup: { title: "Melbourne Cup Lunch" }, chrissy: { title: "Chrissy Drinks" },
  beach: { title: "Beach Day" }, house: { title: "House Party" }, knockoffs: { title: "Friday Knock-offs" }, bday: { title: "Birthday Drinks" } };
const NOW = new Date(2026, 11, 4, 10, 0); // Friday 4 Dec 2026
let pass = 0, fail = 0;
function check(text, want) {
  const got = parse(text, NOW, THEMES);
  const bad = Object.entries(want).filter(([k, v]) => got[k] !== v);
  if (bad.length) { fail++; console.log("FAIL", JSON.stringify(text), bad.map(([k, v]) => `${k}: want ${JSON.stringify(v)} got ${JSON.stringify(got[k])}`).join("; ")); }
  else { pass++; console.log("PASS", JSON.stringify(text)); }
}
check("BBQ at mine Saturday 4pm, $20 for meat", { theme: "bbq", date: "2026-12-05", time: "16:00", location: "", chip_in: "$20 for meat", title: "Arvo BBQ at mine" });
check("Sam's 30th at the Royal Hotel, Glenelg on 26/1 7:30pm", { theme: "bday", title: "Sam's 30th", date: "2027-01-26", time: "19:30", location: "the Royal Hotel" });
check("Grand final at Dave's place next sat arvo", { theme: "footy", date: "2026-12-05", time: "15:00", location: "Dave's place" });
check("Melbourne Cup lunch", { theme: "cup", date: "2027-11-02", time: "12:30", sweep: true });
check("chrissy drinks friday 6pm @ Bondi Icebergs", { theme: "chrissy", date: "2026-12-11", time: "18:00", location: "Bondi Icebergs" });
check("Christmas lunch at ours", { theme: "chrissy", date: "2026-12-25", time: "12:30", location: "" });
check("beach day tomorrow 10am at Cottesloe", { theme: "beach", date: "2026-12-05", time: "10:00", location: "Cottesloe" });
check("Friday knock-offs at the pub", { theme: "knockoffs", date: "2026-12-11", time: "18:00", location: "the pub" });
check("housewarming 12 Jan 5pm", { theme: "house", title: "Housewarming", date: "2027-01-12", time: "17:00" });
check("NYE party at mine", { theme: "house", date: "2026-12-31" });
check("bbq today 17:30, $15 each", { date: "2026-12-04", time: "17:30", chip_in: "$15 each" });
check("just a hang", { theme: "bbq", date: null, time: null, location: "" });
console.log(`quick: ${pass}/${pass + fail} passed`); process.exit(fail ? 1 : 0);
