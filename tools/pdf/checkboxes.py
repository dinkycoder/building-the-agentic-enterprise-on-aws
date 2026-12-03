"""Make every checklist box in an exported PDF clickable, and prove it.

The Docs export draws each checklist item as an empty rounded square. `make` finds those squares on
every page, lays a standard AcroForm checkbox exactly over each one, names it from the text beside it,
and writes a new PDF. `verify` checks that every drawn square has a checkbox on top of it and then
clicks each one through PDFium, the PDF engine inside Chrome and Edge, so a revision whose boxes
cannot be ticked fails loudly instead of shipping.

    python3 -I tools/pdf/checkboxes.py make  export.pdf docs/plan/lab-plan.pdf
    python3 -I tools/pdf/checkboxes.py verify docs/plan/lab-plan.pdf

Needs pypdf, pdfplumber and pypdfium2 (tools/pdf/requirements.txt).
"""
import argparse
import ctypes
import re
import sys

import pdfplumber
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (ArrayObject, DictionaryObject, FloatObject, NameObject, NumberObject,
                           StreamObject, TextStringObject)

TICK_RGB = "0.13 0.35 0.75"  # the blue used for ticks in the plan


def drawn_boxes(path):
    """Return {page_index: [(x0, top, x1, bottom, label), ...]} for every checklist square."""
    found = {}
    with pdfplumber.open(path) as pdf:
        for pi, page in enumerate(pdf.pages):
            shapes = list(page.curves) + list(page.rects)
            squares = [s for s in shapes
                       if 8 < s["x1"] - s["x0"] < 16 and abs((s["x1"] - s["x0"]) - (s["bottom"] - s["top"])) < 0.5]
            if not squares:
                continue
            words = page.extract_words()
            boxes = []
            for s in sorted(squares, key=lambda s: (s["top"], s["x0"])):
                # The label is the first line of text to the right of the square
                line = [w for w in words if w["x0"] > s["x1"] and abs((w["top"] + w["bottom"]) / 2
                                                                     - (s["top"] + s["bottom"]) / 2) < 4]
                label = " ".join(w["text"] for w in sorted(line, key=lambda w: w["x0"]))[:120]
                boxes.append((s["x0"], s["top"], s["x1"], s["bottom"], label))
            found[pi] = boxes
    return found


def field_name(label, used):
    base = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")[:40].strip("-") or "check"
    name, n = base, 2
    while name in used:
        name, n = f"{base}-{n}", n + 1
    used.add(name)
    return name


def _stream(writer, content, w, h):
    s = StreamObject()
    s._data = content.encode()
    s.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Form"),
              NameObject("/BBox"): ArrayObject([FloatObject(0), FloatObject(0), FloatObject(w), FloatObject(h)])})
    return writer._add_object(s)


def make(src, dst):
    reader = PdfReader(src)
    if "/AcroForm" in reader.trailer["/Root"]:
        sys.exit(f"{src} already has form fields; run make on the raw export, not on a processed file")
    boxes = drawn_boxes(src)
    if not boxes:
        sys.exit(f"no checklist boxes found in {src}; the export changed shape, so check it before shipping")

    writer = PdfWriter(clone_from=reader)
    fields, used = ArrayObject(), set()
    for pi, page_boxes in boxes.items():
        page = writer.pages[pi]
        page_h = float(page.mediabox.height)
        annots = page.get("/Annots")
        if annots is None:
            annots = ArrayObject()
            page[NameObject("/Annots")] = annots
        else:
            annots = annots.get_object()
        for x0, top, x1, bottom, label in page_boxes:
            y0, y1 = page_h - bottom, page_h - top
            w, h = x1 - x0, y1 - y0
            # The On state draws a tick; the Off state draws nothing, so the printed box shows through
            tick = (f"q {TICK_RGB} RG 1.6 w 1 J 1 j {w * 0.22:.2f} {h * 0.52:.2f} m "
                    f"{w * 0.42:.2f} {h * 0.28:.2f} l {w * 0.80:.2f} {h * 0.78:.2f} l S Q")
            on, off = _stream(writer, tick, w, h), _stream(writer, "", w, h)
            widget = DictionaryObject({
                NameObject("/Type"): NameObject("/Annot"),
                NameObject("/Subtype"): NameObject("/Widget"),
                NameObject("/FT"): NameObject("/Btn"),
                NameObject("/T"): TextStringObject(field_name(label, used)),
                NameObject("/TU"): TextStringObject(label),
                NameObject("/Rect"): ArrayObject([FloatObject(x0), FloatObject(y0), FloatObject(x1), FloatObject(y1)]),
                NameObject("/F"): NumberObject(4),
                NameObject("/V"): NameObject("/Off"),
                NameObject("/AS"): NameObject("/Off"),
                NameObject("/DA"): TextStringObject(f"/ZaDb 0 Tf {TICK_RGB} rg"),
                NameObject("/MK"): DictionaryObject({NameObject("/CA"): TextStringObject("4")}),
                NameObject("/AP"): DictionaryObject({
                    NameObject("/N"): DictionaryObject({NameObject("/Yes"): on, NameObject("/Off"): off}),
                    NameObject("/D"): DictionaryObject({NameObject("/Yes"): on, NameObject("/Off"): off}),
                }),
                NameObject("/P"): page.indirect_reference,
            })
            ref = writer._add_object(widget)
            annots.append(ref)
            fields.append(ref)

    zadb = writer._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/ZapfDingbats")}))
    writer._root_object[NameObject("/AcroForm")] = DictionaryObject({
        NameObject("/Fields"): fields,
        NameObject("/DR"): DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/ZaDb"): zadb})}),
        NameObject("/DA"): TextStringObject("/ZaDb 0 Tf 0 g"),
    })
    with open(dst, "wb") as f:
        writer.write(f)
    for pi, page_boxes in boxes.items():
        print(f"page {pi + 1}: {len(page_boxes)} checkbox(es)")
    print(f"wrote {dst} with {len(fields)} clickable checkbox(es)")


def _pdfium_click_test(path):
    """Click each checkbox twice through PDFium; return (total, toggled_correctly, failures)."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as raw

    pdf = pdfium.PdfDocument(path)
    pdf.init_forms()
    if pdf.formenv is None:  # no form at all, so nothing can be clicked
        return 0, 0, []
    form = pdf.formenv.raw

    def click(page, x, y):
        raw.FORM_OnMouseMove(form, page.raw, 0, x, y)
        raw.FORM_OnLButtonDown(form, page.raw, 0, x, y)
        raw.FORM_OnLButtonUp(form, page.raw, 0, x, y)

    def checked(page, idx):
        a = raw.FPDFPage_GetAnnot(page.raw, idx)
        v = bool(raw.FPDFAnnot_IsChecked(form, a))
        raw.FPDFPage_CloseAnnot(a)
        return v

    total, good, failures = 0, 0, []
    for pi in range(len(pdf)):
        page = pdf[pi]
        raw.FORM_OnAfterLoadPage(page.raw, form)
        for idx in range(raw.FPDFPage_GetAnnotCount(page.raw)):
            a = raw.FPDFPage_GetAnnot(page.raw, idx)
            is_box = raw.FPDFAnnot_GetFormFieldType(form, a) == raw.FPDF_FORMFIELD_CHECKBOX
            r = raw.FS_RECTF()
            raw.FPDFAnnot_GetRect(a, r)
            buf = ctypes.create_string_buffer(512)
            n = raw.FPDFAnnot_GetFormFieldName(form, a, ctypes.cast(buf, ctypes.POINTER(raw.FPDF_WCHAR)), 512)
            name = buf.raw[: max(n - 2, 0)].decode("utf-16-le")
            raw.FPDFPage_CloseAnnot(a)
            if not is_box:
                continue
            total += 1
            x, y = (r.left + r.right) / 2, (r.top + r.bottom) / 2
            click(page, x, y)
            ticked = checked(page, idx)
            click(page, x, y)
            unticked = not checked(page, idx)
            if ticked and unticked:
                good += 1
            else:
                failures.append(f"page {pi + 1} {name}: ticks={ticked} unticks={unticked}")
        raw.FORM_OnBeforeClosePage(page.raw, form)
    return total, good, failures


def verify(paths):
    ok = True
    for path in paths:
        drawn = sum(len(v) for v in drawn_boxes(path).values())
        widgets = []
        for pi, page in enumerate(PdfReader(path).pages):
            for a in page.get("/Annots") or []:
                a = a.get_object()
                if a.get("/FT") == "/Btn":
                    widgets.append((pi, str(a.get("/T"))))
        total, good, failures = _pdfium_click_test(path)
        problems = []
        if drawn == 0:
            problems.append("no checklist boxes drawn")
        if len(widgets) != drawn:
            problems.append(f"{drawn} drawn box(es) but {len(widgets)} checkbox field(s); rerun make on the export")
        if total != drawn or good != total:
            problems.append(f"only {good} of {drawn} box(es) toggle with a click in PDFium")
        problems += failures
        if problems:
            ok = False
            print(f"FAIL {path}")
            for p in problems:
                print(f"  {p}")
        else:
            print(f"ok   {path}: {good} of {drawn} checkbox(es) tick and untick with a click")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make", help="add clickable checkboxes over the drawn ones")
    m.add_argument("src")
    m.add_argument("dst")
    v = sub.add_parser("verify", help="fail unless every drawn box is a working checkbox")
    v.add_argument("pdf", nargs="+")
    args = ap.parse_args()
    if args.cmd == "make":
        make(args.src, args.dst)
        sys.exit(0 if verify([args.dst]) else 1)
    sys.exit(0 if verify(args.pdf) else 1)


if __name__ == "__main__":
    main()
