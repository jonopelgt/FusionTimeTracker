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
4. Click the **Time Tracker** button to view times

## Multi-workstation use
Time data is stored inside the Fusion document attributes. Save the document on one machine, then open the same document on another workstation (same Autodesk account or shared project). The times will be available.

The add-in code itself must be installed separately on each computer.

## Notes
- This is a functional prototype.
- Idle detection is time-based.
- Concurrent editing of the same document by multiple people can cause the last save to overwrite the time attributes.
- Make sure to save the document for the data to sync to the cloud.
