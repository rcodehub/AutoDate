# Changelog

Newest first. The latest entries are copied into the Unraid template (shown in Community Applications) each time an image is published.

### 2027-01-02
- Security: changing `UI_PASSWORD` or `UI_USERNAME` now signs out every browser that was signed in (before, they stayed signed in for up to 30 days). **After this update you need to sign in once again.** The pages also tell browsers not to let other websites show them inside a frame.

### 2027-01-01
- **Update notices and What's New:** the app checks GitHub every 12 hours for a newer build. When there is one, a button next to the build number and a notice at the top say so; **What's new** lists the changes in every build since yours. After you update, a notice offers the changes since the build you had. Settings has a new **Updates** section: Check now, What's new (works without internet) and a switch to turn the checks off. Nothing is ever installed by the app.

### 2026-12-28
- Tailscale: behind *Serve* or *Funnel* (Unraid's *Use Tailscale* on the container) each device now has its own failed-login count and shows up with its own address in the log, instead of all visitors sharing one. The README explains both ways to reach the app over Tailscale.

### 2026-12-22
- Fixed: the container exited right after starting when **Use Tailscale** was turned on in Unraid. Unraid's Tailscale option re-runs the image's start command in a way that broke it; the app now starts from a small script that works with and without Tailscale.

### 2026-12-21
- Security: the image is now built on Python 3.15 (was 3.12) with the latest Debian security updates and the newest Flask/Waitress (and the unused `unzip` tool is no longer installed). pip is removed from the finished image (nothing installs packages at runtime), which clears the pip vulnerabilities that scanners reported.

### 2026-11-30
- **Three new looks** in the Appearance panel (new **Style** chooser at the top): **Console** (industrial control panel: hard borders, block type, numbered tabs, ruled tables), **Cockpit** (side rail, radial progress gauge, LED status, readout counters; a bottom tab bar on phones) and **Editorial** (the morning paper: serif masthead with the date, print tables, log as a column of dispatches). The Archives table, its expanded file list, the filters and the rename / delete previews are styled in each; outdated archives stand out in every look. The colour theme still sets the accent colour, light/dark/auto works in all of them, and **Classic** is unchanged and stays the default. Corners, spacing, font and shadows are set by the style and are greyed out while one of the new looks is on. The sign-in page now follows the saved look on a first visit too (it reads the look from the new open `GET /api/ui/look`, which holds only cosmetic fields).
- **Fixes (all looks):** the "Not running" row in Threads is now removed while a scan is running. Long paths and error messages in **Failed** wrap, so the page no longer scrolls sideways on a phone.

### 2026-11-21
- Folders AutoDate creates in the move folder or the Recycle Bin now take the owner of the folder they are made in (on Unraid nobody:users, 99:100) instead of root, so apps running as 99:100 such as Syncthing don't report permission errors on them. Moved archives keep their own owner.

### 2026-11-06
- **Clear results…** button in Archives empties the list (click twice to confirm). No archive is changed or deleted.
- New setting **Clear results before each scan**: every scan starts fresh and reads every archive again.
- New AutoDate icon in Community Applications and the browser tab.
- Opening an archive's file list no longer makes the page jump; it stays at the archive you opened.
- First release of AutoDate.
- Reads the original dates of the files inside zip, rar, 7z and tar archives (including multi-part sets) without extracting anything.
- Archives tab with the archive date, oldest and newest content dates and age, with sorting, search, type and status filters, and highlighting of outdated archives (contents older than N years).
- Click a row to see every file inside with its date. Archives with encrypted headers or damage are marked instead of hanging the scan.
- Rename archives with the year of their contents (oldest or newest file), across all volumes of a multi-part set, after a preview.
- Delete whole archive sets to the Recycle Bin, a move folder or permanently, after a preview.
- Content dates are exact, including summer time (daylight saving) in the container's time zone, for zip, rar (also multi-volume sets) and 7z.
- Confirming a rename or delete only does what the preview showed; if Settings or names changed in between, the archive is refused and you preview again.
- An index remembers what was read, so unchanged archives are not read again.
- Status page with live progress, per-archive Cancel, a log and a **Scan folder...** button for one-off scans. Settings, History, Stats, themes and a login page.
