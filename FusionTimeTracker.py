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

# Constants
GROUP_NAME = "FusionTimeTracker"
ATTR_NAME = "timeData"
IDLE_THRESHOLD_SECONDS = 60
DATA_FILE = os.path.join(os.path.expanduser("~"), ".fusion_timetracker.json")
VERSION = "1.2.0"

app = None
ui = None
handlers = []
current_doc = None
current_doc_key = None
session_start = None
last_activity = None
workspace_type = "Design"

def run(context):
    global app, ui
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface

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

        # UI button — place on UTILITIES tab, ADD-INS panel
        try:
            cmd_def = ui.commandDefinitions.itemById('TimeTrackerCmd')
            if not cmd_def:
                cmd_def = ui.commandDefinitions.addButtonDefinition(
                    'TimeTrackerCmd',
                    'Time Tracker',
                    'View time spent (synced via document)',
                    ''
                )
            if cmd_def:
                on_cmd_created = CommandCreatedHandler()
                cmd_def.commandCreated.add(on_cmd_created)
                handlers.append(on_cmd_created)

                design_ws = ui.workspaces.itemById('FusionSolidEnvironment')
                if design_ws:
                    # Explicitly look for the UTILITIES tab
                    utilities_tab = None
                    for i in range(design_ws.toolbarTabs.count):
                        tab = design_ws.toolbarTabs.item(i)
                        if tab and 'UTILITIES' in (tab.name or '').upper():
                            utilities_tab = tab
                            break

                    if utilities_tab:
                        # Look for the ADD-INS panel on that tab
                        addins_panel = None
                        for i in range(utilities_tab.toolbarPanels.count):
                            p = utilities_tab.toolbarPanels.item(i)
                            if p and 'ADD-INS' in (p.name or '').upper():
                                addins_panel = p
                                break
                        # Fallback: any panel containing ADD or SCRIPT
                        if not addins_panel:
                            for i in range(utilities_tab.toolbarPanels.count):
                                p = utilities_tab.toolbarPanels.item(i)
                                if p and ('ADD' in (p.name or '').upper() or 'SCRIPT' in (p.name or '').upper()):
                                    addins_panel = p
                                    break
                        if not addins_panel:
                            addins_panel = utilities_tab.toolbarPanels.add('TimeTrackerPanel', 'Time Tracker')

                        if addins_panel:
                            existing = addins_panel.controls.itemById('TimeTrackerCmd')
                            if not existing:
                                control = addins_panel.controls.addCommand(cmd_def)
                                if control:
                                    try:
                                        control.isPromoted = True
                                        control.isPromotedByDefault = True
                                    except:
                                        pass
                    else:
                        # Fallback to classic panel
                        panel = design_ws.toolbarPanels.itemById('SolidScriptsAddinsPanel')
                        if panel:
                            existing = panel.controls.itemById('TimeTrackerCmd')
                            if not existing:
                                panel.controls.addCommand(cmd_def)
        except:
            pass

        if app.activeDocument:
            start_session(app.activeDocument)

        # Silent startup — no message box when auto-started

    except:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))

def stop(context):
    try:
        if current_doc and session_start:
            end_session()
    except:
        pass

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
            on_execute = CommandExecuteHandler()
            cmd.execute.add(on_execute)
            handlers.append(on_execute)
        except:
            pass

class CommandExecuteHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            show_summary()
        except:
            if ui:
                ui.messageBox(traceback.format_exc())

def format_time(seconds):
    return str(timedelta(seconds=int(seconds)))

def show_summary():
    lines = []
    lines.append("FUSION TIME TRACKER")
    lines.append("====================")
    doc = app.activeDocument
    if doc:
        key = get_stable_doc_key(doc)
        doc_data = load_from_document(doc)
        cache_data = load_local_cache(key)
        data = merge_data(doc_data, cache_data)

        lines.append("")
        lines.append(f"Document : {doc.name}")
        lines.append(f"Key      : {key}")
        lines.append("")
        lines.append("DESIGN")
        lines.append(f"  Active   {format_time(data.get('design_active', 0))}")
        lines.append(f"  Idle     {format_time(data.get('design_idle', 0))}")
        lines.append("")
        lines.append("MANUFACTURE")
        lines.append(f"  Active   {format_time(data.get('manufacture_active', 0))}")
        lines.append(f"  Idle     {format_time(data.get('manufacture_idle', 0))}")
        lines.append("")
        lines.append(f"Sessions     : {data.get('total_sessions', 0)}")
        last = data.get('last_updated', 'never')
        if last != 'never':
            try:
                last = datetime.fromisoformat(last).strftime("%Y-%m-%d %H:%M")
            except:
                pass
        lines.append(f"Last updated : {last}")
        lines.append("")

        source = "document (cloud-synced)" if doc_data else "local cache only"
        lines.append(f"Data source  : {source}")
        lines.append("")
        lines.append("Time is stored in the document and syncs when the file is saved and opened on another workstation.")
    else:
        lines.append("")
        lines.append("No document is currently open.")

    lines.append("")
    lines.append(f"Local cache : {DATA_FILE}")

    ui.messageBox('\n'.join(lines), f"Fusion Time Tracker ({VERSION})")

    if ui.messageBox("Export all local cache data to CSV?", "Export",
                     adsk.core.MessageBoxButtonTypes.YesNoButtonType) == adsk.core.DialogResults.DialogYes:
        export_csv()

def export_csv():
    try:
        if not os.path.exists(DATA_FILE):
            ui.messageBox("No local cache data to export yet.")
            return
        with open(DATA_FILE, 'r') as f:
            all_data = json.load(f)
        csv_path = os.path.join(os.path.expanduser("~"), "FusionTimeTracker_export.csv")
        with open(csv_path, 'w') as f:
            f.write("DocKey,Design Active (s),Design Idle (s),Manufacture Active (s),Manufacture Idle (s),Sessions,Last Updated\n")
            for k, d in all_data.items():
                f.write(f'"{k}",{d.get("design_active",0)},{d.get("design_idle",0)},'
                        f'{d.get("manufacture_active",0)},{d.get("manufacture_idle",0)},'
                        f'{d.get("total_sessions",0)},{d.get("last_updated","")}\n')
        ui.messageBox(f"Exported to:\n{csv_path}")
    except Exception as e:
        ui.messageBox(f"Export failed: {str(e)}")
