"""
interactive_field_editor.py

Minimal command-line editor to add/edit/delete AcroForm text fields
for an existing PDF. Produces overlay.pdf and merged output.

Usage:
    python interactive_field_editor.py

Workflow:
 - Provide path to base PDF when prompted.
 - Choose a page number (1-based).
 - Use the menu to add/list/edit/delete fields.
 - Save overlay and merge into final PDF.
"""

import json
import io
import os
from typing import List, Dict, Any

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.colors import HexColor, black
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics

from pypdf import PdfReader, PdfWriter

# ---------- Helper utilities ----------


def read_pdf_page_size(path: str, page_index: int = 0):
    """Return (width, height) in points for the given base PDF page."""
    reader = PdfReader(path)
    page = reader.pages[page_index]
    box = page.mediabox
    width = float(box.upper_right[0]) - float(box.lower_left[0])
    height = float(box.upper_right[1]) - float(box.lower_left[1])
    return width, height


PAGE_WIDTH, PAGE_HEIGHT = letter


def mm_to_points(mm: float) -> float:
    return mm * 72.0 / 25.4


def points_to_mm(pt: float) -> float:
    return pt * 25.4 / 72.0


# ---------- Overlay builder using ReportLab ----------


def create_overlay_pdf(
    page_width: float,
    page_height: float,
    fields: List[Dict[str, Any]],
    overlay_path: str,
):
    """
    Create overlay PDF with fields (one page).
    fields is a list of dicts with keys:
      - name, x, y, width, height, fontName, fontSize, borderStyle, borderWidth, textColorHex
    Coordinates are in points, origin lower-left.
    """
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=(page_width, page_height))

    # force creation of the page object to avoid ReportLab 'Page1' KeyError
    c.drawString(0, 0, "")

    form = c.acroForm

    for f in fields:
        # parse color
        color = black
        if f.get("textColorHex"):
            try:
                color = HexColor(f["textColorHex"])
            except Exception:
                color = black

        # ensure sensible defaults
        kwargs = dict(
            name=f.get("name", "field"),
            x=float(f.get("x", 0)),
            y=float(f.get("y", 0)),
            width=float(f.get("width", 100)),
            height=float(f.get("height", 20)),
            fontName=f.get("fontName", "Helvetica"),
            fontSize=float(f.get("fontSize", 11)),
            borderStyle=f.get("borderStyle", "solid"),
            borderWidth=float(f.get("borderWidth", 0.5)),
            textColor=color,
            value=f.get("value", ""),
        )

        # ReportLab textfield call
        form.textfield(**kwargs)

    c.save()
    packet.seek(0)
    with open(overlay_path, "wb") as f_out:
        f_out.write(packet.read())


def input_float(prompt: str, default: float = 0.0) -> float:
    while True:
        s = input(f"{prompt} [{default}]: ").strip()
        if s == "":
            return default
        try:
            return float(s)
        except ValueError:
            print("Please enter a number.")


def input_str(prompt: str, default: str = "") -> str:
    s = input(f"{prompt} [{default}]: ").strip()
    return s if s != "" else default


def show_fields(fields: List[Dict[str, Any]]):
    if not fields:
        print("No fields defined.")
        return
    print("Defined fields:")
    for idx, f in enumerate(fields):
        print(
            f" {idx}: name='{f['name']}', x={int(f['x'])}, y={int(f['y'])}, w={int(f['width'])}, h={int(f['height'])}, font={f['fontName']}@{f['fontSize']}"
        )


def add_field_interactive(next_index: int) -> Dict[str, Any]:
    print("Adding new field (enter to accept default shown in brackets).")
    name = input_str("Field name", f"field{next_index}")
    x = mm_to_points(input_float("x (mm, origin lower-left)", 100.0))
    y = mm_to_points(input_float("y (mm, origin lower-left)", 100.0))
    width = mm_to_points(input_float("width (mm)", 40))
    height = mm_to_points(input_float("height (mm)", 10))
    fontName = input_str("fontName (e.g., Helvetica)", "Helvetica")
    fontSize = input_float("fontSize", 11.0)
    borderStyle = input_str("borderStyle (solid / underlined / beveled)", "solid")
    borderWidth = input_float("borderWidth", 0.5)
    textColorHex = input_str("textColorHex (e.g., #000000)", "#000000")
    value = input_str("initial value (leave empty)", "")

    return dict(
        name=name,
        x=x,
        y=y,
        width=width,
        height=height,
        fontName=fontName,
        fontSize=fontSize,
        borderStyle=borderStyle,
        borderWidth=borderWidth,
        textColorHex=textColorHex,
        value=value,
    )


def edit_field_interactive(f: Dict[str, Any]) -> Dict[str, Any]:
    print(f"Editing field '{f['name']}' (enter to keep current value).")
    f["name"] = input_str("Field name", f["name"])
    f["x"] = mm_to_points(input_float("x (mm))", f["x"]))
    f["y"] = mm_to_points(input_float("y (mm)", f["y"]))
    f["width"] = mm_to_points(input_float("width (mm)", f["width"]))
    f["height"] = mm_to_points(input_float("height (mm)", f["height"]))
    f["fontName"] = input_str("fontName", f["fontName"])
    f["fontSize"] = input_float("fontSize", f["fontSize"])
    f["borderStyle"] = input_str("borderStyle", f["borderStyle"])
    f["borderWidth"] = input_float("borderWidth", f["borderWidth"])
    f["textColorHex"] = input_str("textColorHex", f.get("textColorHex", "#000000"))
    f["value"] = input_str("initial value", f.get("value", ""))
    return f


def save_fields_to_json(path: str, fields: List[Dict[str, Any]]):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(fields, f, indent=2)
    print(f"Saved fields definition to {path}")


def load_fields_from_json(path: str) -> List[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def run_cli():
    print("Interactive fillable field editor (CLI)")

    fields: List[Dict[str, Any]] = []

    while True:
        print(
            "\nMenu: (a)dd, (l)ist, (e)dit, (d)elete, (s)ave overlay, (savef) save field file, (loadf) load field file, (q)uit"
        )
        cmd = input("Choose: ").strip().lower()
        if cmd in ("a", "add"):
            f = add_field_interactive(len(fields) + 1)
            fields.append(f)
        elif cmd in ("l", "list"):
            show_fields(fields)
        elif cmd in ("e", "edit"):
            show_fields(fields)
            if fields:
                idx = int(input_str("Index to edit", "0"))
                if 0 <= idx < len(fields):
                    fields[idx] = edit_field_interactive(fields[idx])
                else:
                    print("Invalid index")
        elif cmd in ("d", "delete"):
            show_fields(fields)
            if fields:
                idx = int(input_str("Index to delete", "0"))
                if 0 <= idx < len(fields):
                    removed = fields.pop(idx)
                    print(f"Removed {removed['name']}")
                else:
                    print("Invalid index")
        elif cmd in ("s", "save"):
            overlay_path = input_str("Overlay output filename", "overlay.pdf")
            # create overlay and merge
            create_overlay_pdf(PAGE_WIDTH, PAGE_HEIGHT, fields, overlay_path)
            print("Done. You may open the resulting PDF to inspect fields.")
        elif cmd in ("savef", "savefields"):
            path = input_str("Path to save fields JSON", "fields.json")
            save_fields_to_json(path, fields)
        elif cmd in ("loadf", "loadfields"):
            path = input_str("Path to load fields JSON", "fields.json")
            if os.path.exists(path):
                fields = load_fields_from_json(path)
                print("Loaded fields", len(fields))
            else:
                print("File not found.")
        elif cmd in ("q", "quit", "exit"):
            print("Exiting.")
            break
        else:
            print("Unknown command. Try again.")


if __name__ == "__main__":
    run_cli()
