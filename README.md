# FusionTimeTracker

Automatic time tracking add-in for Autodesk Fusion 360.

**Current version:** 1.2.1

## Features
- Automatic tracking of active document time
- Separates Design and Manufacture workspace time
- Basic idle detection (60 seconds default)
- Data stored in the document attributes so it syncs across workstations when the file is saved
- Local JSON cache as secondary backup
- Formatted summary dialog and CSV export
- Button placed on the **UTILITIES** tab → **ADD-INS** panel
- Silent startup (no popup when auto-started)
- Version number shown in parentheses in the summary dialog title bar

## Installation
1. Clone this repository or download the files
2. Copy the folder containing `FusionTimeTracker.py` and `FusionTimeTracker.manifest` into your Fusion Add-Ins directory:
   - Windows: `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\`
   - Mac: `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns/`
3. In Fusion: **Utilities → Scripts and Add-Ins → Add-Ins** tab → select **FusionTimeTracker** → **Run**
4. Optionally check **Run on Startup** so it loads automatically

Or use **Git To Fusion** and paste the repo URL:
`https://github.com/jonopelgt/FusionTimeTracker`

## How to Operate

### Starting the Add-in
The add-in loads silently (no confirmation popup), including when set to **Run on Startup**.

A **Time Tracker** button is added to the **UTILITIES** tab in the Design workspace, inside the **ADD-INS** panel. It is promoted so it appears directly on the ribbon.

### Viewing Time Data
1. Go to the **UTILITIES** tab in the Design workspace.
2. Look in the **ADD-INS** panel for the **Time Tracker** button.
3. Click it.
4. A clean, formatted summary dialog appears. The **title bar** shows the version in parentheses (e.g. `Fusion Time Tracker (1.2.1)`).
   The dialog shows:
   - Document name and stable key
   - Design Active / Idle time
   - Manufacture Active / Idle time
   - Total sessions
   - Last updated timestamp (formatted)
   - Data source (document attributes or local cache only)

### Exporting Data
In the summary dialog, choose **Yes** when asked to export. A CSV file is written to your home folder:
`~/FusionTimeTracker_export.csv`

### Multi-workstation Sync
Time data is stored inside the Fusion document attributes.
1. Work and save the document on one machine.
2. Open the same document on another workstation (same Autodesk account or shared project).
3. The add-in reads the stored times automatically.

**Note:** The add-in code itself must still be installed on each computer. Concurrent editing of the same document by multiple people can cause the last save to overwrite the time attributes.

## UI Controls

### Toolbar Button (UTILITIES tab → ADD-INS panel)
The **Time Tracker** button appears on the **UTILITIES** tab in the Design workspace, in the ADD-INS panel. It is promoted so it shows directly on the ribbon.

![Time Tracker toolbar button](images/toolbar_button.jpg)

### Summary Dialog
The dialog shows a clean, sectioned breakdown of Design vs Manufacture time, idle time, session count, and last update. The window title includes the version in parentheses.

![Time Tracker summary dialog](images/summary_dialog.jpg)

## Notes
- This is a functional prototype.
- Idle detection is time-based (default 60 seconds of no activity).
- Always save the document for time data to sync to the cloud and other workstations.
- After updating the code, re-run **Git To Fusion** with the same repo URL to refresh the add-in.
- The add-in starts silently with no popup.
- Current version is displayed in parentheses in the summary dialog title bar.
