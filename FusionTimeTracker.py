# FusionTimeTracker.py
# Multi-workstation time tracker for Fusion 360
# Primary storage: document attributes (travels with the cloud document)
# Secondary: local JSON cache keyed by stable document ID

import adsk.core
import adsk.fusion
import traceback
import json
import os
import time
from datetime import datetime, timedelta

VERSION = "1.3.6"
GROUP_NAME = "FusionTimeTracker"
ATTR_NAME = "timeData"
IDLE_THRESHOLD_SECONDS = 60
DATA_FILE = os.path.join(os.path.expanduser("~"), ".fusion_timetracker.json")

app = None
ui = None
handlers = []
current_doc = None
current_doc_key = None
session_start = None
last_activity = None
workspace_type = "Design"

def run(context):
    global app, ui, handlers
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        handlers = []  # clear any previous handlers

        # Document events
        on_doc_activated = DocumentActivatedHandler()
        app.documentActivated.add(on_doc_activated)
        handlers.append(on_doc_activated)

        on_doc_deactivated = DocumentDeactivatedHandler()
        app.documentDeactivated.add(on_doc_deactivated)
        handlers.append(on_doc_deactivated)

        on_doc_saving = DocumentSavingHandler()
        app.documentSaving.add(on_doc_saving)
        handlers.append(on_doc_saving)

        # Workspace
        on_workspace = WorkspaceActivatedHandler()
        ui.workspaceActivated.add(on_workspace)
        handlers.append(on_workspace)

        # UI button with stopwatch icon on ADD-INS panel — always recreate cleanly
        script_dir = os.path.dirname(os.path.abspath(__file__))
        icon_path = os.path.join(script_dir, 'resources')

        # Delete any leftover command definition
        old_cmd = ui.commandDefinitions.itemById('TimeTrackerCmd')
        if old_cmd:
            old_cmd.deleteMe()

        cmd_def = ui.commandDefinitions.addButtonDefinition(
            'TimeTrackerCmd',
            'Time Tracker',
            'View time spent on the current document',
            icon_path
        )
        on_cmd_created = CommandCreatedHandler()
        cmd_def.commandCreated.add(on_cmd_created)
        handlers.append(on_cmd_created)

        # Place on UTILITIES tab → ADD-INS panel — remove old control first
        try:
            design_ws = ui.workspaces.itemById('FusionSolidEnvironment')
            if design_ws:
                utilities_tab = None
                for i in range(design_ws.toolbarTabs.count):
                    tab = design_ws.toolbarTabs.item(i)
                    if tab and 'UTILITIES' in (tab.name or '').upper():
                        utilities_tab = tab
                        break
                if utilities_tab:
                    panel = None
                    for i in range(utilities_tab.toolbarPanels.count):
                        p = utilities_tab.toolbarPanels.item(i)
                        if p and 'ADD-INS' in (p.name or '').upper():
                            panel = p
                            break
                    if panel:
                        # Remove any existing control so we get a fresh binding
                        existing = panel.controls.itemById('TimeTrackerCmd')
                        if existing:
                            existing.deleteMe()
                        ctrl = panel.controls.addCommand(cmd_def)
                        if ctrl:
                            try:
                                ctrl.isPromoted = True
                                ctrl.isPromotedByDefault = True
                            except:
                                pass
        except:
            pass

        if app.activeDocument:
            start_session(app.activeDocument)

        # Silent startup — no popup

    except:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))

def stop(context):
    global handlers
    try:
        if current_doc and session_start:
            end_session()
    except:
        pass
    try:
        # Remove toolbar control
        design_ws = ui.workspaces.itemById('FusionSolidEnvironment')
        if design_ws:
            for i in range(design_ws.toolbarTabs.count):
                tab = design_ws.toolbarTabs.item(i)
                if tab and 'UTILITIES' in (tab.name or '').upper():
                    for j in range(tab.toolbarPanels.count):
                        p = tab.toolbarPanels.item(j)
                        if p:
                            ctrl = p.controls.itemById('TimeTrackerCmd')
                            if ctrl:
                                ctrl.deleteMe()
                    break
        # Remove command definition
        cmd_def = ui.commandDefinitions.itemById('TimeTrackerCmd')
        if cmd_def:
            cmd_def.deleteMe()
    except:
        pass
    handlers = []

def get_stable_doc_key(doc):
    """Return a key that is stable across machines when possible."""
    if not doc:
        return None
    try:
        # Prefer cloud DataFile ID (stable across workstations)
        if hasattr(doc, 'dataFile') and doc.dataFile and doc.dataFile.id:
            return "df:" + doc.dataFile.id
        # Fallback to creation ID if available
        if hasattr(doc, 'creationId') and doc.creationId:
            return "cid:" + doc.creationId
    except:
        pass
    # Last resort: name (less reliable across machines)
    return "name:" + (doc.name or "Untitled")

def load_from_document(doc):
    """Load time data from the document's attributes (primary source)."""
    try:
        design = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
        if not design:
            # Try active product
            design = adsk.fusion.Design.cast(app.activeProduct)
        if design:
            attr = design.attributes.itemByName(GROUP_NAME, ATTR_NAME)
            if attr and attr.value:
                return json.loads(attr.value)
    except:
        pass
    return {}

def save_to_document(doc, data):
    """Save time data into the document attributes."""
    try:
        design = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
        if not design:
            design = adsk.fusion.Design.cast(app.activeProduct)
        if design:
            design.attributes.add(GROUP_NAME, ATTR_NAME, json.dumps(data))
            return True
    except:
        pass
    return False

def load_local_cache(key):
    if not os.path.exists(DATA_FILE):
        return {}
    try:
        with open(DATA_FILE, 'r') as f:
            all_data = json.load(f)
        return all_data.get(key, {})
    except:
        return {}

def save_local_cache(key, data):
    all_data = {}
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                all_data = json.load(f)
        except:
            pass
    all_data[key] = data
    try:
        with open(DATA_FILE, 'w') as f:
            json.dump(all_data, f, indent=2)
    except:
        pass

def merge_data(doc_data, cache_data):
    """Prefer the data with the more recent last_updated timestamp."""
    if not cache_data:
        return doc_data or {}
    if not doc_data:
        return cache_data
    doc_ts = doc_data.get("last_updated", "")
    cache_ts = cache_data.get("last_updated", "")
    if cache_ts > doc_ts:
        return cache_data
    return doc_data

def start_session(doc):
    global current_doc, current_doc_key, session_start, last_activity, workspace_type
    if not doc:
        return
    current_doc = doc
    current_doc_key = get_stable_doc_key(doc)
    session_start = time.time()
    last_activity = time.time()

    try:
        active_ws = ui.activeWorkspace
        if active_ws and ('CAM' in (active_ws.id or '') or 'Manufacture' in (active_ws.name or '')):
            workspace_type = "Manufacture"
        else:
            workspace_type = "Design"
    except:
        workspace_type = "Design"

def end_session():
    global current_doc, current_doc_key, session_start
    if not current_doc or not session_start:
        return

    elapsed = time.time() - session_start
    idle = max(0, time.time() - last_activity - IDLE_THRESHOLD_SECONDS)
    active = max(0, elapsed - idle)

    # Load existing (document first, then merge with cache)
    doc_data = load_from_document(current_doc)
    cache_data = load_local_cache(current_doc_key)
    data = merge_data(doc_data, cache_data)

    key = workspace_type.lower()
    data[key + "_active"] = data.get(key + "_active", 0) + active
    data[key + "_idle"] = data.get(key + "_idle", 0) + idle
    data["total_sessions"] = data.get("total_sessions", 0) + 1
    data["last_updated"] = datetime.now().isoformat()
    data["doc_key"] = current_doc_key

    # Primary: write into the document
    save_to_document(current_doc, data)
    # Secondary: local cache
    save_local_cache(current_doc_key, data)

    current_doc = None
    current_doc_key = None
    session_start = None

def flush_current_session():
    """Save current session progress without ending it (used on documentSaving)."""
    if not current_doc or not session_start:
        return
    # Temporarily end and restart so progress is written
    old_start = session_start
    end_session()
    # Restart with the same document if still active
    if app.activeDocument:
        start_session(app.activeDocument)
        # Adjust so we don't double-count the time we just flushed
        # (simple approach: just let the new session start from now)

# Event Handlers
class DocumentActivatedHandler(adsk.core.DocumentEventHandler):
    def notify(self, args):
        try:
            end_session()
            start_session(args.document)
        except:
            pass

class DocumentDeactivatedHandler(adsk.core.DocumentEventHandler):
    def notify(self, args):
        try:
            end_session()
        except:
            pass

class DocumentSavingHandler(adsk.core.DocumentEventHandler):
    def notify(self, args):
        try:
            # Ensure latest time is written into the document before it is saved
            if current_doc and args.document == current_doc:
                flush_current_session()
        except:
            pass

class WorkspaceActivatedHandler(adsk.core.WorkspaceEventHandler):
    def notify(self, args):
        global workspace_type, last_activity
        try:
            last_activity = time.time()
            ws = args.workspace
            if ws and ('CAM' in (ws.id or '') or 'Manufacture' in (ws.name or '')):
                workspace_type = "Manufacture"
            else:
                workspace_type = "Design"
        except:
            pass

class CommandCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        try:
            cmd = args.command
            cmd.isOKButtonVisible = False
            inputs = cmd.commandInputs

            # Build summary text
            lines = [f"Fusion Time Tracker ({VERSION})"]
            doc = app.activeDocument
            if doc:
                key = get_stable_doc_key(doc)
                doc_data = load_from_document(doc)
                cache_data = load_local_cache(key)
                data = merge_data(doc_data, cache_data)

                lines.append(f"Document: {doc.name}")
                lines.append(f"Key: {key}")
                lines.append(f"  Design Active:     {format_time(data.get('design_active', 0))}")
                lines.append(f"  Design Idle:       {format_time(data.get('design_idle', 0))}")
                lines.append(f"  Manufacture Active:{format_time(data.get('manufacture_active', 0))}")
                lines.append(f"  Manufacture Idle:  {format_time(data.get('manufacture_idle', 0))}")
                lines.append(f"  Sessions: {data.get('total_sessions', 0)}")
                lines.append(f"  Last updated: {data.get('last_updated', 'never')}")
                source = "document attributes" if doc_data else "local cache only"
                lines.append(f"(Data source: {source})")
            else:
                lines.append("No active document.")
            lines.append("Local cache: " + DATA_FILE)

            inputs.addTextBoxCommandInput('summary', '', '\n'.join(lines), 12, True)
            inputs.addBoolValueInput('exportBtn', 'Export CSV', False, '', False)
            inputs.addBoolValueInput('folderBtn', 'Summarize Folder', False, '', False)
            inputs.addTextBoxCommandInput('statusBox', 'Status', '', 3, True)

            on_input = TimeTrackerInputHandler()
            cmd.inputChanged.add(on_input)
            handlers.append(on_input)

        except:
            if ui:
                ui.messageBox(traceback.format_exc())

class TimeTrackerInputHandler(adsk.core.InputChangedEventHandler):
    def notify(self, args):
        try:
            changed = args.input
            inputs = args.inputs
            if changed.id == 'exportBtn' and changed.value:
                status = inputs.itemById('statusBox')
                result = export_csv()
                if status:
                    status.text = result
                changed.value = False

            elif changed.id == 'folderBtn' and changed.value:
                status = inputs.itemById('statusBox')
                # Pass the status box so progress can be written live
                result = summarize_folder(status)
                if status:
                    status.text = result
                changed.value = False
        except:
            if ui:
                ui.messageBox(traceback.format_exc())

def format_time(seconds):
    return str(timedelta(seconds=int(seconds)))

def summarize_folder(status_box=None):
    """Pick a cloud folder, open each file, read Time Tracker attributes, and show progress."""
    def set_status(text):
        if status_box:
            try:
                status_box.text = text
            except:
                pass
        try:
            # Allow UI to refresh if available
            adsk.doEvents()
        except:
            pass

    try:
        folder_dlg = ui.createCloudFolderDialog()
        folder_dlg.title = "Select cloud folder to summarize"
        dlg_result = folder_dlg.showDialog()
        if dlg_result != adsk.core.DialogResults.DialogOK:
            return "Folder summary cancelled."

        root_folder = folder_dlg.dataFolder
        if not root_folder:
            return "No cloud folder selected."

        # Collect all DataFiles recursively
        data_files = []
        def collect(folder):
            try:
                for df in folder.dataFiles:
                    if df:
                        data_files.append(df)
            except:
                pass
            try:
                for sub in folder.dataFolders:
                    collect(sub)
            except:
                pass
        collect(root_folder)

        total = len(data_files)
        if total == 0:
            return f"No files found in cloud folder:\n{root_folder.name}"

        set_status(f"Found {total} files in '{root_folder.name}'. Opening and reading metadata...")

        matched = []
        total_design_active = 0
        total_design_idle = 0
        total_manu_active = 0
        total_manu_idle = 0
        total_sessions = 0
        errors = []
        original_active = app.activeDocument

        for idx, df in enumerate(data_files, start=1):
            name = df.name or "(unnamed)"
            df_id = getattr(df, 'id', '?')
            set_status(f"[{idx}/{total}] Opening {name} in background...")
            doc = None
            try:
                # Open invisibly so it does not switch the UI
                doc = app.documents.open(df, False)
                if not doc:
                    errors.append(f"{name} (id={df_id}): open returned None")
                    continue
                # Read Time Tracker attributes
                data = load_from_document(doc)
                if data:
                    matched.append((name, data))
                    total_design_active += data.get('design_active', 0)
                    total_design_idle += data.get('design_idle', 0)
                    total_manu_active += data.get('manufacture_active', 0)
                    total_manu_idle += data.get('manufacture_idle', 0)
                    total_sessions += data.get('total_sessions', 0)
            except Exception as e:
                err_detail = traceback.format_exc()
                errors.append(f"{name} (id={df_id}): {type(e).__name__}: {str(e)}\n{err_detail}")
            finally:
                # Close the document if we opened it and it is not the original active one
                try:
                    if doc and doc != original_active:
                        doc.close(False)  # False = don't save
                except Exception as close_err:
                    errors.append(f"{name} (id={df_id}): close failed: {str(close_err)}")

        if not matched and not errors:
            return (f"No Time Tracker metadata found in {total} files in '{root_folder.name}'.")

        lines = [f"Cloud folder summary: {root_folder.name}",
                 f"Files scanned: {total}",
                 f"Documents with time data: {len(matched)}",
                 f"Errors: {len(errors)}",
                 "",
                 f"Total Design Active:     {format_time(total_design_active)}",
                 f"Total Design Idle:       {format_time(total_design_idle)}",
                 f"Total Manufacture Active:{format_time(total_manu_active)}",
                 f"Total Manufacture Idle:  {format_time(total_manu_idle)}",
                 f"Total Sessions: {total_sessions}",
                 "",
                 "Documents:"]
        for name, d in sorted(matched, key=lambda x: str(x[0]).lower()):
            lines.append(f"  {name}  —  Design {format_time(d.get('design_active',0))} / Mfg {format_time(d.get('manufacture_active',0))}")

        if errors:
            lines.append("")
            lines.append("Errors:")
            for err in errors:
                lines.append(f"  {err}")

        return '\n'.join(lines)
    except Exception as e:
        return f"Folder summary failed: {str(e)}"
    """Export local cache to CSV. Opens a save dialog so the user can choose the location."""
    try:
        if not os.path.exists(DATA_FILE):
            return "No local cache data to export yet."
        with open(DATA_FILE, 'r') as f:
            all_data = json.load(f)

        # File save dialog
        file_dlg = ui.createFileDialog()
        file_dlg.isMultiSelectEnabled = False
        file_dlg.title = "Export Time Tracker CSV"
        file_dlg.filter = "CSV Files (*.csv);;All Files (*.*)"
        file_dlg.initialFilename = "FusionTimeTracker_export.csv"
        file_dlg.initialDirectory = os.path.expanduser("~")
        dlg_result = file_dlg.showSave()
        if dlg_result != adsk.core.DialogResults.DialogOK:
            return "Export cancelled."

        csv_path = file_dlg.filename
        with open(csv_path, 'w') as f:
            f.write("DocKey,Design Active (s),Design Idle (s),Manufacture Active (s),Manufacture Idle (s),Sessions,Last Updated\n")
            for k, d in all_data.items():
                f.write(f'"{k}",{d.get("design_active",0)},{d.get("design_idle",0)},'
                        f'{d.get("manufacture_active",0)},{d.get("manufacture_idle",0)},'
                        f'{d.get("total_sessions",0)},{d.get("last_updated","")}\n')
        return f"Exported to:\n{csv_path}"
    except Exception as e:
        return f"Export failed: {str(e)}"
