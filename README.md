# FusionTimeTracker

Automatic time tracking add-in for Autodesk Fusion 360.

**Current version:** 1.3.2

## Features
- Automatic tracking of active document time
- Separates Design and Manufacture workspace time
- Basic idle detection (60 seconds default)
- Data stored in the document attributes so it syncs across workstations when the file is saved
- Local JSON cache as secondary backup
- Formatted summary dialog with an **Export CSV** button on the same dialog (no separate export prompt)
- **Stopwatch icon** button on the **UTILITIES** tab → **ADD-INS** panel
- Silent startup (no popup when auto-started)
- Version number shown in the dialog title area
- **Clean restart**: the toolbar button and command definition are fully removed and recreated on every start

## Installation
Use **Git To Fusion** and paste:

```
https://github.com/jonopelgt/FusionTimeTracker
```

Or place the folder in your Fusion AddIns directory and run it from Scripts and Add-Ins.

## How to Operate

### Starting the Add-in
The add-in loads silently (no confirmation popup), including when set to **Run on Startup**.

A **stopwatch icon** button is added to the **UTILITIES** tab in the Design workspace, inside the **ADD-INS** panel. It is promoted so it appears directly on the ribbon.

### Viewing Time Data
1. Go to the **UTILITIES** tab in the Design workspace.
2. Click the **stopwatch icon** (Time Tracker) in the ADD-INS panel.
3. A summary dialog appears for the **current document**. It shows:
   - Document name and stable key
   - Design Active / Idle time
   - Manufacture Active / Idle time
   - Total sessions
   - Last updated timestamp
   - Data source (document attributes or local cache only)
4. Click the **Export CSV** button on the same dialog to export. The result appears in the Status area at the bottom (no extra dialog).

### Exporting Data
Click **Export CSV** on the summary dialog. A CSV file is written to your home folder:
`~/FusionTimeTracker_export.csv`

### Multi-workstation Sync
Time data is stored inside the Fusion document attributes.
1. Work and save the document on one machine.
2. Open the same document on another workstation.
3. The add-in reads the stored times automatically.

## Notes
- Idle detection is time-based (default 60 seconds of no activity).
- Always save the document for time data to sync to the cloud and other workstations.
- After a Stop → Run (or an update via Master Loader), the Time Tracker button is recreated cleanly so it continues to work.
- After updating the code, re-run **Git To Fusion** with the same repo URL, then Stop → Run the add-in.
