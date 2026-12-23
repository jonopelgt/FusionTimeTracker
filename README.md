# FusionTimeTracker

Automatic time tracking add-in for Autodesk Fusion 360.

## Features
- Automatic tracking of active document time
- Separates Design and Manufacture workspace time
- Basic idle detection (60 seconds default)
- Data stored in the document attributes so it syncs across workstations when the file is saved
- Local JSON cache as secondary backup
- Simple summary dialog and CSV export

## Installation
1. Clone this repository or download the files
2. Copy the folder containing `FusionTimeTracker.py` and `FusionTimeTracker.manifest` into your Fusion Add-Ins directory:
   - Windows: `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\`
   - Mac: `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns/`
3. In Fusion: **Utilities → Scripts and Add-Ins → Add-Ins** tab → select **FusionTimeTracker** → **Run**
4. Optionally check **Run on Startup** so it loads automatically

## How to Operate

### Starting the Add-in
After installation, the add-in adds a **Time Tracker** button to the Scripts and Add-Ins panel in the Design workspace.

When the add-in starts you will see a confirmation message that it is loaded and that time data is stored in the document.

### Viewing Time Data
1. Click the **Time Tracker** button in the toolbar.
2. A summary dialog appears showing:
   - Current document name and stable key
   - Design Active / Idle time
   - Manufacture Active / Idle time
   - Total sessions
   - Last updated timestamp
   - Whether the data came from the document attributes or only the local cache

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

### Toolbar Button
The **Time Tracker** button appears in the Design workspace Scripts/Add-Ins panel. Click it to open the summary.

![Time Tracker toolbar button](images/toolbar_button.jpg)

### Summary Dialog
The dialog shows a clear breakdown of Design vs Manufacture time, idle time, session count, and last update. It also indicates the data source (document or local cache).

![Time Tracker summary dialog](images/summary_dialog.jpg)

## Notes
- This is a functional prototype.
- Idle detection is time-based (default 60 seconds of no activity).
- Always save the document for time data to sync to the cloud and other workstations.
