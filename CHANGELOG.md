# What's new

## 3.4.0
- **See your JIRA connection.** ⚙ Settings has a new **JIRA** box. It shows who your app is signed in to JIRA as, with a **Test** button, or how to set it up in three steps if it isn't connected yet. If the token stops working, it tells you how to make a new one.
- JIRA is only needed for the **Change Log** and for syncing **Feature Testing**. Everyone else sees what that person's app saves to the sheet.
- If JIRA hasn't been set up on your Mac and Feature Testing hasn't been synced yet, the JIRA line at the bottom of the sidebar says so. Click it to set it up.

## 3.3.0
- **Better filters for dashboard charts.** In ✎ Edit chart → *Only where*:
  - **is any of / is none of**: tick several values from a list that shows how many rows have each. A cell like "P0, P1" counts as both P0 and P1, so "VER Priority is any of P0, P1" picks it up. No SQL needed.
  - **Match all or any**: once a chart has two or more filters, choose whether rows must match all of them or just one.
  - **doesn't contain**, **is more than / after**, **is less than / before**, and **is in the last … days** for dates.
  - Charts you already made keep the same numbers.
- In SQL, `HAS_ANY("VER Priority", 'P0', 'P1')` does the same "any of" match.

## 3.2.4
- **Blanks in charts you write in SQL.** The *Blanks* box now sits under *Show as*, so it's there on the SQL tab too. Give empty cells a name (like "No QA status"), or untick *Show blanks* to leave them out of the chart.

## 3.2.3
- **Blanks in a split bar chart get their own name.** In a bar chart grouped by one column and split by another (e.g. *VER Priority* split by *QA Testing Status*), empty cells in both columns were called the same thing, e.g. *(blank)*. The split column's blanks now have their own name, under *Blanks* → *…and blank QA Testing Status as* (e.g. *To Be Reviewed*). By default it's *No status* for a status column.

## 3.2.2
- **The release sheet at the top of the sidebar looks like what it is: a menu.** It has a ▾, lights up when you hover over it, and the whole card opens the list of sheets (just below it) when you click anywhere on it. Long sheet names end in "…" instead of being cut off; hover to see the whole name.

## 3.2.1
- **A chart's blank slice takes the colour you pick.** In charts you set up yourself, the slice for empty cells (e.g. *To Be Reviewed*) was always grey, even after you picked a colour for it in *Chart colours* or the card's *Colours*. It now uses your colour, like the other charts do.

## 3.2.0
- **% done in a pie chart.** When you add or edit a chart (✎ Edit → a chart) and show it as a *Pie*, choose what goes *In the middle*: the total (e.g. *178 rows*) or **% done**. With % done, tick the values that count as done (e.g. *Tested* in *QA Testing Status*); the preview updates as you tick, and the chart keeps your choice on the dashboard and in the export. It starts with the values the sheet already counts as done.

## 3.1.1
- **Tiles show every status again on lists with a target date.** The dashboard's *Dates* filtered tabs like the SRS list by their *Target Date*, so *Today* only showed the rows due today (and just two of their statuses). Planned dates (*Target*, *Projected*, *Due*, *Deadline*) no longer count as the date a row happened, so those tabs show all their rows whatever the dates. A chart you set up to filter by one of those dates still does.

## 3.1.0
- **Choose what counts as done.** Right-click a tile on the dashboard → *Choose what counts as done…* to pick the column that says how far along each row is (e.g. *Completion*) and tick the values that mean done (e.g. *Tested*). It shows how many rows that makes done as you tick. The tile's % done, the status charts and the export all follow it, for everyone (admin passcode needed). Values ticked as done turn green.
- A tile showing a number you set up for it can go back to *% done* from the same window.

## 3.0.3
- **Cancelled runs aren't errors.** A run whose Atlantis or Coder status is *Cancelled* no longer counts as a failed run, and it stays out of the Error Analysis (reasons, subsystem at fault, components, resolved) even if a reason is filled in. Cancelled runs still show as *Cancelled* in the run status charts.

## 3.0.2
- **Switching release sheets works again.** The list that opens when you click your release sheet at the top of the sidebar showed up as an empty white box (its names were white on white). The sheet names now show clearly, in light and dark, with the one you're on highlighted, and the list is wide enough for whole names.

## 3.0.1
- **Clicking a chart shows the right rows again.** Clicking a run status that combines two values, like *COMPLETED, RESULTS* (on the Run Status pie, or a bar of *Runs per software version*), opened the table with nothing in it. It now shows exactly those runs, and says *Filtered by Run Status: COMPLETED, RESULTS* above the table.
- A table's filter buttons sit on their own row under the search box and wrap onto a second line, so their names stay readable instead of shrinking to "…".
- The line under the page title showed "&nbsp;" around messages like *Loaded from Google Sheets*; fixed.

## 3.0.0
- **A new look.** Quest Log now has a plum sidebar on the left instead of tabs along the top: your release sheet at the top (click it to switch sheets or add one), then Dashboard, Feature Testing and Change Log, then every tab of the sheet under *Sheet tabs*. Right-click a page in the sidebar to hide it, or to bring back a hidden one. Settings, *Open in Google Sheets* and *What's new* are under *Workspace*. The Google Sheets and JIRA status and the update button sit at the bottom of the sidebar.
- Each page has a big title with when it last synced and today's date, and **Sync** and **Export snapshot** on the right.
- New colours throughout: plum buttons, links and highlights on a warm off-white background, in light and dark. Status colours (green done, red errors, amber in progress) are unchanged.
- The app icon is plum too.

## 2.8.0
- **Test Tracker is now Quest Log.** Same app, new name. Updating replaces *Test Tracker* in Applications with *Quest Log*: find it with **⌘ Space** → `Quest Log`. If you kept Test Tracker in your Dock, drag Quest Log there instead. The old Test Tracker app is removed by itself when you update, so there is only Quest Log. Your settings, sheets and JIRA sign-in carry over, and nothing in the sheet changes.

## 2.7.0
- **Updates come to you.** When a new version is published, Test Tracker downloads it in the background and then asks: *Update now* or *Ask me later*. The pop-up shows what's new in it. *Update now* restarts the app in a few seconds, at the same size and on the same tab, and shows the release notes. *Ask me later* asks again in a few hours. The pop-up waits while you're editing a card or have another window open, so it never interrupts. You can turn it off under Settings → *Versions…*. The *⬆ Update* button in the bottom bar still works too.

## 2.6.3
- **Simpler instrument status in exports.** An instrument whose support requests are all closed now shows as *Functional*, instead of *HW Support Closed*.
- **Functional means Done or Monitored.** A support request that's *In Testing* now still counts as open, so its instrument shows *HW Support Requested* (on the Feature Testing tab, the Instrument Status card and exports). Only Done or Monitored requests count as resolved.

## 2.6.2
- Behind the scenes: the app's code is reorganized into folders (ui, dashboard, data, export, integrations) so it's easier to work on. Nothing changes in how the app looks or works.

## 2.6.1
- **New home on GitHub.** The app now lives at VitalBio/swqa-test-tracking: updates, release notes and the install command use the new address.

## 2.6.0
- **Instrument status from JIRA.** Feature Testing → *JQL…* has a new *Instruments* box with its own JQL. Each `summary ~ "…"` in it is an instrument; by default CHERRY, PROTO-0028 and PROTO-0022's Support Requests in VitalOne Product. Those instruments are always listed under Instruments, with every open support request whose title names them, and are marked *Functional* when none are open. Hardware support requests logged in test sessions still show for any other instrument, as before.
- **Instrument Status card.** On any card (including a new custom card), ✎ Edit → *▦ Add from gallery* → *Instrument Status (from JIRA)*. It shows each instrument's state, its open tickets with their status, and when it was last tested, on the dashboard and in exports.
- The *📅 Dates & filters…* button showed as "Dates_filters…"; fixed.

## 2.5.4
- **Bug creation dates in the export.** The New Bugs section of Export now shows when each bug was opened (e.g. *Opened Nov 26*), next to its status, for both the open and closed lists. It's a tick under New Bugs (*Bug Creation Date*), on by default; untick it to leave dates out.

## 2.5.3
- **New / Closed / In QA side by side.** The bug lists on Bug Statuses (and other side-by-side lists) used to sit in a row only if all of them fitted at full width, otherwise they stacked in one column. Now they share the row in equal columns, wrapping long summaries when space is tight, and only move to a second row when a list would get less than ~260px.

## 2.5.2
- **Change a card's own dates when exporting.** In Export, a card that has its own dates gets a *Dates* choice: keep the card's own (e.g. Since Nov 25), use the export's dates, or pick others (last N days, since, between). It only changes that export and is remembered for next time; the card itself stays as it is.
- **Pies line up.** Cards with several rows of pies (e.g. VT1 Static IS Blood On Disc) now lay them out in equal columns with every ring the same size and position, so an empty pie or a short legend no longer shifts the next one. Legend labels also get more room before being shortened.

## 2.5.1
- **A card's own dates and filters.** ✎ Edit → *📅 Dates & filters…* and tick *Use this card's own dates and filters*. Pick its dates (all dates, the last N days, since a date, or between two dates), add filters (e.g. Module is CC, Build is one of v4.20.3, v4.20.4), and optionally *Only the newest row per …* (e.g. per Test), so a test that was re-run after a fix counts only its latest result. Every chart on the card uses them, on the dashboard and in exports, for everyone; a green note next to the title says so. Cards without it follow the dashboard as before.

## 2.5.0
- **Custom cards.** *+ New card* (top of the dashboard, next to Show ▾) makes a card that isn't tied to one tab. Give it a title and add any charts: the Add chart form can count any tab (Simple), or write your own SQL across tabs. Custom cards come after the sheet's cards, are edited, coloured and hidden like any other card, are saved for everyone (admin passcode), and are in the export ticked. All existing cards stay as they are.

## 2.4.16
- **Tables in dark exports fixed.** Every other row of a card's table (e.g. VT1 Device Recovery) showed as a white bar with unreadable text in the dark export. The stripe, links and text now use the export's dark colours.

## 2.4.15
- **Fixed: the app closing when you add a chart.** Picking a chart from *▦ Add from gallery*, or using a chart's *⋯* menu (Duplicate, Size, Remove, Edit…), rebuilt the dashboard while the menu was still open, and the app crashed. The dashboard now rebuilds after the menu closes.
- **Errors no longer close the app.** If something unexpected goes wrong, you get a message and the app keeps running. Details go to `errors.log` in the app's folder (~/Library/Application Support/TestTracker), so problems can be tracked down.

## 2.4.14
- **Admins no longer undo each other's changes.** Saving cards, colours, views, filters or change logs used to write back this app's whole copy of the shared settings, which put back anything another admin had changed since your last sync (e.g. you save a colour and their card edits vanish). Now only what you changed is saved, on top of the sheet as it is at that moment. Two admins editing different cards of the same tab at the same time both keep their changes too.

## 2.4.13
- **Export sections list fixed.** No more sideways scroll bar: each section's chart ticks wrap to fit the window. And the list no longer shows a second, stale copy of itself behind it after you change something.

## 2.4.12
- **What's new.** A *What's new* link in the bottom-right corner shows what changed in each version. After an update it opens once by itself with just what's new since the version you had.
- **Export any dashboard card.** Every dashboard card is now in the export's list of sections, each with a tick per chart: the VT1 tests, Closed Drawer Tube Check, Hardware Support Tickets and the rest. Cards the built-in sections don't cover start ticked; the end-to-end and Bug Statuses cards are there to tick if you want them as they look on the dashboard. Cards split by product follow the export's VitalOne / Viking choice (side by side or combined).
- **Colours per card.** ✎ Edit on a card → *🎨 Colours…* sets that card's own colours, saved for everyone with Done editing (admin passcode, as before). Nothing changes until you pick: anything a card doesn't set keeps today's colour. When another card already colours the same value, it's offered as a suggestion ("Use colour from …"). The old sheet-wide colours are now *Default chart colours…* in Settings.
- Empty pies in exports no longer pick up a stray fill colour.
- The 2.4.11 Slack webhook step was removed: release announcements come from the GitHub app for Slack.

## 2.4.11
- **Pie charts with nothing in the dates keep their place.** An empty pie shows as a grey "0 rows" ring in its row (on the dashboard and in exports) instead of a line of text that pushed the rest of the row down. A row of pies stays a row.
- **Slack announcement on release.** Stable releases post their notes to a Slack channel once the repo's SLACK_WEBHOOK_URL secret is set. (Replaced in 2.4.12 by the GitHub app for Slack.)

## 2.4.10
- **Hardware support requests In Testing or Monitored no longer count as open.** They've been looked at and fixed, so the instrument isn't shown as HARDWARE SUPPORT REQUESTED (in the app and the export). Open means In Progress, Triage, Diagnosing…

## 2.4.9
- **Hide dashboard cards.** Each card has a Hide link; Show ▾ (top of the dashboard, was Tiles ▾) ticks which tiles and cards show. Only on your computer.
- **Bug Statuses: All / VitalOne / Viking / Split.** A switch on the card: all bugs together, one product, or each in its own section (as before). Remembered on your computer.

## 2.4.8
- **Choose the dashboard's top tiles.** Tiles ▾ (next to “Data as of…”) ticks which tiles show; right-click a tile → Hide tile. Only on your computer.
- **Change a tile's number.** Right-click a tile → Edit tile…: the same Simple form / SQL as charts. Show it as a percent of all (e.g. % failed, % done) or a number, with your own label. The status bar under it stays. “Use the built-in tile” goes back to % done.
- **Breakdown tiles.** Show as Breakdown (or a pasted pie query: label, n) → the total, each value's count (“24 N/A · 8 PASS · 2 FAIL”), and the bar split into those values in the chart's colors.
- **↻ Sync also syncs JIRA** (the Testing tickets for Feature Testing), if you have a JIRA token. The separate “Sync from JIRA” button is gone.

## 2.4.7
- **Cells with several links** (e.g. “PROD-8687 PROD-8688”, each linked in the sheet) now keep every link. Each key is underlined on its own; double-click one to open it, or right-click / Open link to pick from all of them. On the dashboard (including SQL table cards) each key is its own link; the export links each key too.

## 2.4.6
- **Hide Change Log and Feature Testing too** (right-click → Hide). Only the Dashboard always stays.
- **Name your export files.** A File name field in Export (saved with each profile), with fill-ins {sheet}, {date} and {profile} — e.g. “EOD {date}” → EOD 2026-11-17.png / .pdf. Empty keeps the default “{sheet} snapshot {date}”.

## 2.4.5
- **The sheet's data is read-only in the app.** No more Add row or Edit cell; lock your data tabs as you like. The app only writes its own hidden tabs (settings, and the JIRA feature-testing sync).
- **A locked sheet no longer looks offline.** A save Google refuses used to switch the app to “Offline — showing last synced data” with a “share as Editor” message. Now it stays connected and says which hidden tab is locked and how to allow the app to save there.
- Settings saves write over the old rows in one go instead of clearing the tab first, so a refused save can't leave it empty.
- **Hide tabs from the top bar** (right-click a tab → Hide; right-click → Hidden tabs to bring one back). Only on your computer; the sheet isn't changed. Opening a hidden tab from a dashboard card shows it until you leave it.

## 2.4.4
- **Other run trackers get their own export card.** In the export's Sections, a run tracker that isn't an end-to-end one (e.g. New Disc Trays) is no longer lumped in with VitalOne/Viking under End-to-End Runs; it's a section of its own, drawn from its dashboard card, with a tick for each chart on it. Move it up or down like any other section.
- Includes 2.4.3 (Chart colours covers custom charts), which never finished publishing.

## 2.4.3
- **Chart colours covers custom charts.** Columns that a query chart is coloured by (e.g. Disc Pack Insertion, Reused Discs?) now show up in ⚙ → Chart colours, so their values can be recoloured.

## 2.4.2
The Apple-style look, motion and chart changes from the 2.4.0 and 2.4.1 testing builds, for everyone.

## 2.4.1 (testing)
- **Runs per day shows why runs errored.** Each error (and no-results / cancelled) segment gets a narrow strip down its middle, split by *Reason for Error Runs* in the same colours as the reason donut. A second legend line names them, and hovering a segment lists the reasons with counts.
- **A software version timeline above Runs per day.** Each version is a bar from the first day it was run to the last (overlapping versions get a row each), with a dotted line where it starts. Hover one for the full version, its run count and dates; the days outside it fade.
- **Pie chart legends go from most to least**, in the app and in exports (the ring follows the same order).

## 2.4.0 (testing)
- **A new Apple-style look**, light and dark: system neutrals and system blue, rounder cards and tiles, macOS-style buttons, fields, menus and thin scrollbars, and tabs as a segmented control.
- **Motion** on critically damped springs (no bounce):
  - the tab pill glides to the tab you pick;
  - the page slides in from that side as the old one fades;
  - dashboard cards rise in, in reading order, while donuts sweep round and bars grow — when you open the app, change the dates or view, or show/hide empty cards (not on the background sync every minute).
- Every motion can be interrupted mid-way and picks up from where it is. **Reduce Motion** in macOS turns it off.
- Status and category colours, and exports, are unchanged.

## 2.3.8
- **Dashboard hides cards with nothing to show in the dates.**
  - **A run tracker with no runs in the dates:** its cards are hidden, and a line at the top says so (e.g. *No Viking runs in Mon Oct 26*).
  - **An Error Analysis with no errors:** hidden. It stays while an earlier error is still unresolved.
  - **show** on that line brings every card back (to edit one, for example); **hide them** puts them away again. A card being edited is never hidden.

## 2.3.7
- **Export: All Bugs By Status** is now at the top of each product's New Bugs, above the list.
- **Export: What We Tested with All dates** is a summary instead of every session: one line (sessions, efforts, dates, testers, new bugs, HW requests), then each test effort with its number of sessions, testers, dates, new bugs and HW requests. Other date ranges still list each session.

## 2.3.6
- **Export: Instruments shows each instrument used in the dates.**
  - **Functional** (green): no hardware support request logged in these dates and none still open.
  - **HW Support Requested** (amber): with how many requests are open.
  - **HW Support Closed**: a request was logged in these dates but it's closed now.

  Hidden instruments stay hidden. The app's Feature Testing tab still lists only instruments with open requests.

## 2.3.5
- **Fix: Failed Runs in the export said "same day" for a continued error.** A run that continues an earlier one ("Continued from Run#") is now timed from the first run of that error, and counts as fixed only once every failed run in it is resolved — e.g. runs #63 and #64, continuing #20 (Oct 2) and resolved Oct 23, show **fixed in 21 days** and **continued from #20**.

## 2.3.4
- **Instruments** in Feature Testing's Overview: each test instrument (a session's Test System — PROTO-0028, Cherry…) with an open Hardware Support Request (V1P / VKG) is marked **HARDWARE SUPPORT REQUESTED**, with each open ticket's status and title, the test ticket and session it came from, and when the instrument was last tested. Instruments with no open requests aren't listed. A request whose title starts with an instrument ("Proto-0024 - …") counts for that instrument; otherwise for the session's. Spellings like proto-0028 / PROTO-0028 are one instrument. Also in the export — one row per instrument with how many requests are open — with its own checkbox. The admin can **hide** an instrument (e.g. one you don't use) for everyone; hidden ones are listed at the bottom for the admin, with **show** to bring them back.

## 2.3.3
- **A checkbox for every part of the export.** New ones:
  - End-to-End: **Run Counts** (the Runs and Unresolved tiles, apart from the Run Status chart)
  - New Bugs: **Open New Bugs**
  - Feature Testing: **Overview Tiles**, **Bugs From Testing**, **Hardware Support Requests**
  - Change Log: **Category Counts**, **In QA**

  A section with all its boxes unticked is left out of the export. Saved profiles keep their choices; the new boxes start ticked.
- **JIRA sync dot** in the status bar, beside Google Sheets: green **synced HH:MM**, amber while syncing or when the data is over 30 minutes old, red if the last sync failed (the reason in its tooltip). Everyone sees when Feature Testing was last synced; in the admin's app, click it to sync now.
- **Fix: syncing could stop for good.** If the Mac slept or changed networks during a sync, the request to Google could wait forever, and the app skipped every sync after it. Sheet requests now give up after a time limit, and the next sync tries again.

## 2.3.2
- **🧪 Feature Testing** is redesigned in sections like the dashboard: **Overview**, **What We Tested** (grouped by day), **Tested in These Dates**, and **Not Tested in These Dates** (active efforts with no session in the dates — including new tickets with no sessions logged yet, marked **New**).
- The **Dates** filter now shows on the Feature Testing tab too (the same dates as the dashboard).
- Sessions are also read from JIRA's **Test Notes** field (not only the description), with either set of labels: Build or Software Version, Test System or Instrument, TEST NOTES or Details. Unfilled template panels are skipped. Also understands Operator, System, and SW/FW version.
- **New bugs vs seen again**: each PROD **Bug** linked in a session is marked **New Bug** (created in that session) or **Bug Seen Again** (it already existed), from its JIRA created date and the words around the link ("bug ticket made", "still seeing"…). The admin can **change** it if the guess is wrong; the fix is saved for everyone. Shown on each session, in Overview (New bugs · seen again), in the effort tables, in the export (**Bugs From Testing**), and in SQL (`new_bugs`, `seen_bugs`). Documentation and task tickets aren't counted as bugs.
- **Hardware Support Requests**: a V1P- or VKG- ticket linked in a session's notes marks that session as having a Hardware Support Request — shown on the session (with the request's title and status from JIRA), counted in Overview, listed in the export, and in SQL (`test_sessions.hw_requests`).
- **Bigger export charts** again: larger donuts with a legend showing count · % (beside the chart, or under it in a narrow column), and thicker bars. Everything else in the export looks the same.

## 2.3.1
- **🧪 Feature Testing**, from JIRA's Testing tickets (your JQL; the admin can change it with **JQL…**). The app reads every **session panel** testers log in a ticket — date, testers, build, test system, notes, and the PROD bugs linked — and treats clones of one ticket (PT2, PT3…) as one test effort.
  - **🧪 Feature Testing tab**: Efforts tested, Sessions, Testers, Bugs linked, and efforts with **no session in 7+ days**; **What We Tested** (each session in the dashboard's dates, with its notes and bugs); **Test Efforts** — only those with sessions in the dates (status, assignee, sessions, last session, bugs). Filter by product and search.
  - **Export section**: Feature Testing — tiles, What We Tested, Test Efforts.
  - **SQL**: `testing` and `test_sessions` tables.
  - Synced from JIRA by the admin's app every 10 minutes (and with **↻ Sync from JIRA**) into a hidden tab of the sheet, so everyone sees it without a token.


## 2.3.0 (included in 2.3.1)
- **A simpler, cleaner export: Sections.** Pick **End-to-End Runs**, **Error Analysis**, **New Bugs**, and **Change Log**, put them in any order, and choose a few options for each:
  - **End-to-End Runs**: Run Status (donut + Runs and Unresolved), Runs Per Software Version, Failed Runs (reason · subsystem · note, and how long it's been open); optional Pass Rate By Day and Coder vs Atlantis.
  - **Error Analysis**: Reason pie, Subsystem bars; optional Unresolved With Notes.
  - **New Bugs**: the bugs opened in the dates you pick; optional Closed Bugs and All-Bugs Status.
  - **Change Log**: the latest one, with its category counts and what's In QA.
- **Products**: show VitalOne, Viking, or both — **side by side** or **combined** — across every section.
- A cleaner, designed look: small donuts with compact legends, rounded number tiles, thin bars, pill tags. **Light or dark** theme. Statuses show exactly as written in the sheet.
- **Dark mode for the app**: ⚙ Settings → Appearance → Light, Dark, or Match macOS.
- **New Bugs** lists only the new bugs that are still open (not Done or Closed (Won't Do)).
- The card-by-card picker is still there as **Content → Cards (advanced)**. Profiles remember everything.
- Fix: the dashboard's **Per day** charts showed "Couldn't draw this chart".


## 2.2.0
- **📝 Change Log** tab: what changed between two software versions of VitalBio/device-sw — the PRs merged (who, when, hash) and the PROD tickets they touched (summary, type, priority, status, fix version).
  - Tiles for **New features, Improvements, Bug fixes, GUI / UX, Infrastructure & tooling, Release**, and **In QA** (PRs whose JIRA ticket is in QA). Click a tile to filter.
  - **Search** by title, author, PR, PROD key, or hash.
  - A note lists tickets that aren't Done yet, and whether JIRA fix versions match the release.
  - The admin makes change logs (pick From and To — the versions in the sheet, or any git hash); they're saved to the sheet, so everyone sees them with no setup.

## 2.0.1
- **Show blanks** on charts, with a name for them (e.g. *Unassigned*).

## 2.0.0 — the big update

Everything from the 1.2.x test builds, now for everyone.

### Dashboard: edit cards right on the page (1.2.1)
- **✎ Edit** on any card (admin passcode) turns its charts into tiles:
  - **Move** a chart by dragging its ⠿ handle onto another chart.
  - **Resize** a chart by dragging its right edge (or ⋯ → Size).
  - **⋯ menu**: Edit, Duplicate, Start a new row, Show on the dashboard, Include in the export, Remove.
  - **Done editing** saves for everyone; **Cancel** throws the changes away.
- **+ Add chart** with a simple form: *Count* runs / issues / bugs / rows of any tab · *group by* a
  column · *split by* another · *only where* filters · *dates* · *show as* Pie, Bars, Table, or Per day.
  A **live preview** shows the chart before you add it.
- **SQL tab** for anything the form can't do: the whole sheet is a database (a table per tab, plus
  ready-made `runs`, `issues`, `resolutions`, and `bugs` views, and the dashboard's dates as
  `:start` / `:end`). The form writes the SQL for you, so you can start simple and tweak it.
- **Add from gallery** puts back any of the app's own charts in one click.
- **New columns** in the sheet get a note on their card: *add a chart for it?*

### Views (1.2.2)
- **MAIN** is the full dashboard. **+ New view** makes your own page of cards: link cards from MAIN
  (they stay in sync), copy them to change, or start new ones.
- Your views stay on your computer. The admin can **👥 share a view with everyone**.
- Anyone can **make their own copy** of a shared view.

### Export snapshot (1.2.0)
- **Pick what goes in**: tick cards and charts. The defaults match what each card is set to export.
- **Wide layout** (default): cards in balanced columns, landscape-shaped so it shows up large in
  Slack. Columns always end flush, so there are no gaps when you untick something.
- **Arrange the page yourself**: drag cards between columns, drag the dividers to resize, add
  columns, and pick the page width. Your arrangement is remembered.
- **Profiles**: save a whole export setup (dates, layout, view, folder, what's ticked, arrangement)
  and switch between them. **Default** is always there.
- **Export any view**, not only MAIN.
- **Error Analysis**: one combined card for VitalOne + Viking, or split into one per tracker.
- Other layouts: a **Slack summary** (16:9 headline numbers + key charts), **One column**, or
  **One image per card**.
- The PDF matches the page, with clickable runs, bug keys, and notes.

### Error Analysis and bugs
- **Unresolved issues list with notes** under *Unresolved, by subsystem*: run, date, subsystem,
  days open, and the note from the issue's first run. **Click a note** to jump to that cell (in the
  app's table, or in Google Sheets from the PDF).
- **Repeated issues** ("Continued from Run#") now take the **newest** run's diagnosis, including
  *Unknown / TBD* until it's investigated. Notes still come from the first run.
- **Bug Statuses** is split into **VitalOne** and **Viking** sections, in the same card. A bug is
  Viking when its Affects or Fix versions mention Viking.

### Versions
- **⚙ Settings → Versions…** lists every release; pick one to install it (to go back if needed).
- Test builds are published as pre-releases, so they're never offered to everyone automatically.

### Moved or renamed
- *Charts & filters* is now **🔎 Filters** (charts are chosen on each card with ✎ Edit).
- *✎ Customize* is replaced by **✎ Edit** on the card.

---

## 1.1.7 and earlier
See the [GitHub releases](https://github.com/VitalBio/swqa-test-tracking/releases).
