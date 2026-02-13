# -*- coding: utf-8 -*-
#
###################################################################
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
###################################################################
#
#           TimelineCreator - Timeline Project utility
#           Copyright (C) 2026 Joshua Breckeen
#               contact: josh@alta-arts.com
#
#
#   This is a simple utility for use with "The Timeline Project" files.
#   It will create a new .timeline by duplicating a previous timeline's events
#
#   https://thetimelineproj.sourceforge.net/
#
###################################################################



import os
import sys
import copy
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, Any
import xml.etree.ElementTree as ET
import tkinter as tk
from tkinter import filedialog, messagebox


#   Date Formatting Constants
FMT = "%Y-%m-%d %H:%M:%S"
DATE_FMT = "%m-%d-%Y"


#   Simple Console Log Printer
def log(text: str, level: str = "STATUS") -> None:
    '''Simple Logger that prints to console'''

    print(f"[{level}]  {text}")


# ----------------------------
# TOOLTIPS
# ----------------------------
class ToolTip:
    def __init__(self, widget: tk.Widget, text: str) -> None:
        self.widget = widget
        self.text = text
        self.tip: Optional[tk.Toplevel] = None
        widget.bind("<Enter>", self.show)
        widget.bind("<Leave>", self.hide)


    def show(self, event: Optional[tk.Event] = None) -> None:
        if self.tip or not self.text:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        label = tk.Label(
            self.tip,
            text=self.text,
            background="#ffffe0",
            relief="solid",
            borderwidth=1,
            font=("Segoe UI", 9)
            )
        label.pack(ipadx=6, ipady=3)

    def hide(self, event: Optional[tk.Event] = None) -> None:
        if self.tip:
            self.tip.destroy()
            self.tip = None


# ----------------------------
# MAIN EXECUTION
# ----------------------------
def main() -> None:
    #   Get Data from UI
    src_file, src_anchor, dst_file, dst_anchor = getUserInput()
    if not src_file or not src_anchor or not dst_file or not dst_anchor:
        log("Cancelled by user", "WARNING")
        return

    #   Log Inputs
    log(f"Source file: {src_file}")
    log(f"Destination file: {dst_file}")
    log(f"Source anchor: {src_anchor}")
    log(f"Destination anchor: {dst_anchor}")

    #   Calculate Number of Days to Shift
    shift: timedelta = dst_anchor - src_anchor
    log(f"Time shift: {shift.days} days")

    #   Read In Timeline XML Data File
    try:
        log("Parsing source timeline XML...")
        src_tree = ET.parse(src_file)
        src_root = src_tree.getroot()
    except Exception as e:
        log(f"Failed to parse source file: {e}", "ERROR")
        messagebox.showerror("ERROR", f"Failed to parse source file:\n{e}")
        return

    #   Get the Events Section
    src_eventsContainer = src_root.find(".//events")
    if src_eventsContainer is None:
        log("Could not find <events> container.", "ERROR")
        messagebox.showerror("ERROR", "Could not find <events> container.")
        return

    #   Create New XML Data
    new_root = copy.deepcopy(src_root)
    new_eventsContainer = new_root.find(".//events")
    if new_eventsContainer is None:
        log("Could not find <events> container in new tree.", "ERROR")
        messagebox.showerror("ERROR", "Could not find <events> container in new tree.")
        return

    #   Clear Old Events
    for event in list(new_eventsContainer):
        new_eventsContainer.remove(event)

    copied_count = 0
    failed_count = 0

    log("Processing events...")

    #   Duplicate and Modify Events to New XML
    for idx, event in enumerate(src_eventsContainer.findall("event"), start=1):
        try:
            #   Make Copy of Event
            e = copy.deepcopy(event)

            #   Get Start and End Times
            start_el = e.find("start")
            end_el = e.find("end")

            if start_el is None or end_el is None or not start_el.text or not end_el.text:
                raise ValueError("Missing <start> or <end> element")

            #   Convert Times
            start_dt = parseDT(start_el.text)
            end_dt = parseDT(end_el.text)

            #   Shift Times
            start_el.text = (start_dt + shift).strftime(FMT)
            end_el.text = (end_dt + shift).strftime(FMT)

            #   Reset Progress to 0
            progress_el = e.find("progress")
            if progress_el is not None:
                progress_el.text = "0"

            #   Add Modified Event
            new_eventsContainer.append(e)
            copied_count += 1
            log(f"Event {idx} cloned successfully")

        except Exception as e:
            failed_count += 1
            log(f"Event {idx} failed: {e}", "ERROR")

    log(f"Finished cloning events: {copied_count} succeeded, {failed_count} failed")

    #   Configure Destination Filepath and Create if Needed
    dst_dir = os.path.dirname(dst_file)
    if dst_dir:
        try:
            os.makedirs(dst_dir, exist_ok=True)
            log(f"Ensured destination folder exists: {dst_dir}")

        except Exception as e:
            log(f"Could not create destination folder: {e}", "ERROR")
            messagebox.showerror("ERROR", f"Could not create destination folder:\n{e}")
            return

    #   Write XML to New File
    try:
        ET.ElementTree(new_root).write(dst_file, encoding="utf-8", xml_declaration=True)
        log(f"Timeline written successfully: {dst_file}")

    except Exception as e:
        log(f"Failed to write destination file: {e}", "ERROR")
        messagebox.showerror("ERROR", f"Failed to write destination file:\n{e}")
        return

    #   Log Result
    messagebox.showinfo(
        "Done!",
        f"Timeline created!\n\n"
        f"Source:\n{src_file}\n\n"
        f"Target:\n{dst_file}\n\n"
        f"Events cloned: {copied_count}\n"
        f"Events failed: {failed_count}"
        )



# ----------------------------
# Helpers
# ----------------------------


#   Parse a full timeline datetime string into a datetime object
def parseDT(text: str) -> datetime:
    '''Parse a full timeline datetime string into a datetime object'''

    return datetime.strptime(text, FMT)


#   Returns the directory the app is running from
def getAppBaseDir() -> str:
    '''Returns the directory the app is running from.'''

    # Running as Compiled EXE
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(os.path.dirname(sys.executable))

    # Running as Python Script
    else:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    return base_dir



#   Validate and parse a user-entered date string in multiple formats
def parseUserDate(text: str, label: str) -> datetime:
    '''Validate and parse a user-entered date string in multiple formats'''

    text = text.strip()

    #   Handles Various Date Input Formats
    formats = [
        "%m-%d-%Y",  # 01-28-2027
        "%m/%d/%Y",  # 01/28/2027
        "%m-%d-%y",  # 01-28-27
        "%m/%d/%y",  # 01/28/27
        ]

    for fmt in formats:
        try:
            dt = datetime.strptime(text, fmt)
            break 
        except ValueError:
            #   Try Next Format
            continue  
    else:
        raise ValueError(f"{label} must be MM-DD-YYYY, MM/DD/YYYY, MM-DD-YY, or MM/DD/YY")

    #   Checks if Year Makes Sense
    if dt.year < 2000 or dt.year > 3000:
        raise ValueError(f"{label} year looks invalid")

    return dt


# ----------------------------
# UI
# ----------------------------

#   Return User Entered Input from UI
def getUserInput() -> Tuple[Optional[str], Optional[datetime], Optional[str], Optional[datetime]]:
    '''Return User Entered Input from UI'''

    result: Dict[str, Any] = {
        "src_file": None,
        "src_anchor": None,
        "dst_file": None,
        "dst_anchor": None,
        }

    #   Open File Explorer for Source File
    def browse_src() -> None:
        '''Open File Explorer for Source File'''

        path = filedialog.askopenfilename(
            title="Select Source Timeline File",
            initialdir=getAppBaseDir(),
            filetypes=[("Timeline Files", "*.timeline"), ("All Files", "*.*")]
            )
        if path:
            src_entry.delete(0, tk.END)
            src_entry.insert(0, path)


    #   Open File Explorer for Destination File
    def browse_dst() -> None:
        '''Open File Explorer for Destination File'''

        path = filedialog.asksaveasfilename(
            title="Select Destination Timeline File",
            initialdir=getAppBaseDir(),
            defaultextension=".timeline",
            filetypes=[("Timeline Files", "*.timeline"), ("All Files", "*.*")]
            )
        if path:
            dst_entry.delete(0, tk.END)
            dst_entry.insert(0, path)


    #   Create Destination Filepath from Source Name and Dest Year
    def autoBuildDstName() -> None:
        '''Create Destination Filepath from Source Name and Dest Year'''

        #   Get Data
        src_path = src_entry.get().strip()
        dst_date_text = dst_anchor_entry.get().strip()

        if not os.path.exists(src_path):
            return

        #   Parse Destination Year String
        try:
            dst_anchor = parseUserDate(dst_date_text, "Destination Anchor Date")
            dst_year = str(dst_anchor.year)
        except ValueError:
            return

        #   Build Destination Name
        base = os.path.basename(src_path)
        parts = base.split("_")
        if len(parts) >= 2 and parts[-1].split(".")[0].isdigit():
            parts[-1] = dst_year + ".timeline"
            new_name = "_".join(parts)

        else:
            name, ext = os.path.splitext(base)
            new_name = f"{name}_{dst_year}{ext}"

        dst_path = os.path.join(getAppBaseDir(), dst_year, new_name)
        dst_entry.delete(0, tk.END)
        dst_entry.insert(0, dst_path)


    #   Ensure Date Formatting
    def validateDateEntry(entry: tk.Entry) -> None:
        '''Ensure date formatting is valid'''
        
        text = entry.get().strip()
        if not text:
            entry.config(bg="white")
            return
        try:
            parseUserDate(text, "Date")
            entry.config(bg="white")
        except ValueError:
            entry.config(bg="#ffd6d6")


    #   Execute Duplication
    def submit() -> None:
        '''Execute Duplication'''

        src_file = src_entry.get().strip()
        dst_file = dst_entry.get().strip()

        if not os.path.exists(src_file):
            messagebox.showerror("ERROR", "Source file does not exist.")
            return

        if not dst_file:
            messagebox.showerror("ERROR", "Please choose a destination file.")
            return

        try:
            src_anchor = parseUserDate(src_anchor_entry.get(), "Source anchor date")
            dst_anchor = parseUserDate(dst_anchor_entry.get(), "Destination anchor date")
        except ValueError as e:
            messagebox.showerror("ERROR", str(e))
            return

        dst_dir = os.path.dirname(dst_file)
        if dst_dir and not os.path.exists(dst_dir):
            try:
                os.makedirs(dst_dir, exist_ok=True)
            except Exception as e:
                messagebox.showerror("ERROR", f"Could not create destination folder:\n{e}")
                return

        if os.path.exists(dst_file):
            if not messagebox.askyesno("Overwrite?", f"File already exists:\n\n{dst_file}\n\nOverwrite it?"):
                return

        result["src_file"] = src_file
        result["src_anchor"] = src_anchor
        result["dst_file"] = dst_file
        result["dst_anchor"] = dst_anchor
        root.destroy()

    #   Create UI Window
    root = tk.Tk()
    root.title("Timeline Creator")
    root.resizable(False, False)

    #   Source Filepath UI Line
    tk.Label(root, text="Source Timeline File:").grid(row=0, column=0, sticky="w", padx=8, pady=6)
    src_entry = tk.Entry(root, width=50)
    src_entry.grid(row=0, column=1, padx=8)

    #   Source Browse Button
    b_src_browse = tk.Button(root, text="Browse...", command=browse_src)
    b_src_browse.grid(row=0, column=2, padx=6)

    #   Source Date UI Line
    tk.Label(root, text="Source Anchor Date (MM-DD-YYYY):").grid(row=1, column=0, sticky="w", padx=8)
    src_anchor_entry = tk.Entry(root, width=20)
    src_anchor_entry.grid(row=1, column=1, sticky="w", padx=8)

    #   Destination Date UI Line
    tk.Label(root, text="Destination Anchor Date (MM-DD-YYYY):").grid(row=2, column=0, sticky="w", padx=8)
    dst_anchor_entry = tk.Entry(root, width=20)
    dst_anchor_entry.grid(row=2, column=1, sticky="w", padx=8)

    #   Autoname Button
    b_rename = tk.Button(root, text="Auto Name From Source", command=autoBuildDstName)
    b_rename.grid(row=2, column=2, padx=6)

    #   Destination Filepath UI Line
    tk.Label(root, text="Destination Timeline File:").grid(row=3, column=0, sticky="w", padx=8)
    dst_entry = tk.Entry(root, width=50)
    dst_entry.grid(row=3, column=1, padx=8)

    #   Destination Browse Button
    b_dst_browse = tk.Button(root, text="Browse...", command=browse_dst)
    b_dst_browse.grid(row=3, column=2, padx=6)

    #   Create UI Button
    b_create = tk.Button(root, text="Create Timeline", command=submit)
    b_create.grid(row=4, column=0, columnspan=3, pady=12)

    #   Add Tooltips
    ToolTip(src_entry, "Timeline file to clone from (.timeline)")
    ToolTip(b_src_browse, "Open File Explorer to choose Source Timeline File")
    ToolTip(src_anchor_entry, "Anchor date used in the source timeline")
    ToolTip(dst_anchor_entry, "New Anchor Date to shift all events to")
    ToolTip(b_rename, "Automatically create filepath based on new date")
    ToolTip(dst_entry, "Filepath of New Timeline")
    ToolTip(b_dst_browse, "Open File Explorer to choose filepath to save new Timeline")
    ToolTip(b_create, "Create new timeline")

    #   Add Connections
    src_anchor_entry.bind("<KeyRelease>", lambda e: validateDateEntry(src_anchor_entry))
    dst_anchor_entry.bind("<KeyRelease>", lambda e: validateDateEntry(dst_anchor_entry))

    #   Launch UI
    root.mainloop()
    return result["src_file"], result["src_anchor"], result["dst_file"], result["dst_anchor"]


# ------------------------------
# EXECUTION FROM COMMAND LINE
# ------------------------------
if __name__ == "__main__":
    log("Starting Script")
    log(f"App Base Dir: {getAppBaseDir()}")

    main()