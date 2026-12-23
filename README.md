# FusionTimeTracker

Automatic time tracking add-in for Autodesk Fusion 360.

**Current version:** 1.3.7

## Features
- Automatic tracking of active document time
- Separates Design and Manufacture workspace time
- Basic idle detection (60 seconds default)
- Data stored in the document attributes so it syncs across workstations when the file is saved
- Local JSON cache as secondary backup
- Formatted summary dialog with **Export CSV** and **Summarize Folder** buttons on the same dialog
- **Export CSV** opens a save dialog so you can choose the file name and location
- **Summarize Folder** lets you pick a folder from the **Autodesk cloud** (Data Panel). It opens each file **in the background** (not visible in the UI), reads the Time Tracker metadata stored in the document, shows live progress in the Status area, then displays totals, a per-document breakdown, and any errors with full detail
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
3. A summary dialog appears for the **current document**.
4. Click **Export CSV** to export (a save dialog opens).
5. Click **Summarize Folder** to pick a cloud folder from the Data Panel. The add-in walks that folder and its subfolders, opens each file in the background, reads the Time Tracker attributes, and shows progress (e.g. `[3/12] Opening MyPart in background...`) in the Status area. When finished it shows totals, a per-document list, and any errors with full traceback detail.

### Exporting Data
Click **Export CSV** on the summary dialog. A file save dialog lets you choose where to store the CSV. The default name is `FusionTimeTracker_export.csv`.

### Summarizing a Cloud Folder
Click **Summarize Folder**, choose a folder in the Autodesk cloud (Data Panel). Progress is shown live in the Status area. Files are opened invisibly so your current view does not change. The final result shows:
- Files scanned
- Documents with time data
- Errors (with file name, id, exception type, message, and traceback)
- Total Design Active / Idle
- Total Manufacture Active / Idle
- Total sessions
- A list of matched documents and their times

### Multi-workstation Sync
Time data is stored inside the Fusion document attributes.
1. Work and save the document on one machine.
2. Open the same document on another workstation.
3. The add-in reads the stored times automatically.

## Notes
- Idle detection is time-based (default 60 seconds of no activity).
- Always save the document for time data to sync to the cloud and other workstations.
- Folder summary opens each cloud file in the background to read the stored metadata. Documents that have never been opened with the add-in running will not have metadata.
- Opening many files can take a while; progress is shown in the Status area.
- If the background open is not supported in your Fusion version, the error will appear with full detail in the Status area.
- After a Stop → Run (or an update via Master Loader), the Time Tracker button is recreated cleanly so it continues to work.
- After updating the code, re-run **Git To Fusion** with the same repo URL, then Stop → Run the add-in.
