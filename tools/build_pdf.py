"""Render the submission Markdown files to A4 PDFs (headings, paragraphs, lists, tables, bold).

python tools/build_pdf.py                      -> submission/NOTE.pdf, submission/STRATEGY.pdf
python tools/build_pdf.py --fill "not run"     -> Plan A: replace every {{LIVE: ...}} placeholder with this text
"""
import glob, os, re, sys

from pypdf import PdfReader
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRAND, INK, MUTED, TINT, LINE = HexColor("#A8331B"), HexColor("#212529"), HexColor("#5C636A"), HexColor("#FFEAE5"), HexColor("#E3DFDB")
S = {
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=15, leading=19, textColor=INK, spaceAfter=3),
    "by": ParagraphStyle("by", fontName="Helvetica", fontSize=8.5, leading=11, textColor=MUTED, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11.5, leading=14, textColor=BRAND, spaceBefore=6, spaceAfter=3),
    "p": ParagraphStyle("p", fontName="Helvetica", fontSize=11, leading=13.8, textColor=INK, spaceAfter=4),
    "li": ParagraphStyle("li", fontName="Helvetica", fontSize=11, leading=13.8, textColor=INK),
    "td": ParagraphStyle("td", fontName="Helvetica", fontSize=9, leading=11, textColor=INK),
    "th": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=9, leading=11, textColor=INK),
}


def inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"`(.+?)`", r'<font face="Courier">\1</font>', t)


def table(rows, width):
    cells = [[Paragraph(inline(c), S["th" if i == 0 else "td"]) for c in r] for i, r in enumerate(rows)]
    n = len(rows[0])
    first = 0.34 if n == 2 else 0.30 if n == 3 else 0.22
    widths = [width * first] + [width * (1 - first) / (n - 1)] * (n - 1)
    t = Table(cells, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), TINT), ("GRID", (0, 0), (-1, -1), 0.4, LINE),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
    return t


def build(md_path, fill=None):
    text = open(md_path).read()
    if fill is not None:
        text = re.sub(r"\{\{LIVE:[^}]*\}\}", fill, text)
    left = re.findall(r"\{\{LIVE:[^}]*\}\}", text)
    out = md_path[:-3] + ".pdf"
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=1.7 * cm, rightMargin=1.7 * cm, topMargin=1.5 * cm,
                            bottomMargin=1.5 * cm, title=os.path.basename(md_path)[:-3], author="Dicky Haarits Zairul")
    flow, para, items, rows = [], [], [], []

    def flush():
        if para:
            flow.append(Paragraph(inline(" ".join(para)), S["p"])); para.clear()
        if items:
            kind, lines = items[0][0], [x[1] for x in items]
            flow.append(ListFlowable([ListItem(Paragraph(inline(x), S["li"]), leftIndent=12) for x in lines],
                                     bulletType="1" if kind == "ol" else "bullet", start="1" if kind == "ol" else None,
                                     leftIndent=12, bulletFontSize=9, spaceAfter=4))
            items.clear()
        if rows:
            flow.append(table(rows, doc.width)); flow.append(Spacer(1, 5)); rows.clear()

    first_line = True
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("|"):
            if para or items:
                flush()
            if not re.match(r"^\|[\s:|-]+\|$", s):
                rows.append([c.strip() for c in s.strip("|").split("|")])
            continue
        if rows:
            flush()
        if not s:
            flush(); continue
        if s.startswith("# "):
            flush(); flow.append(Paragraph(inline(s[2:]), S["h1"])); first_line = True; continue
        if s.startswith("## "):
            flush(); flow.append(Paragraph(inline(s[3:]), S["h2"])); continue
        if first_line and flow and not para:
            flow.append(Paragraph(inline(s), S["by"])); first_line = False; continue
        m = re.match(r"^(\d+)\.\s+(.*)", s)
        if s.startswith("- ") or m:
            if para:
                flush()
            items.append(("ol", m.group(2)) if m else ("ul", s[2:]))
            continue
        para.append(s)
    flush()

    def footer(c, d):
        c.setFont("Helvetica", 7.5); c.setFillColor(MUTED)
        c.drawString(1.7 * cm, 0.9 * cm, "MEKAR Credit Copilot · Dicky Haarits Zairul · all data in the prototype is dummy")
        c.drawRightString(A4[0] - 1.7 * cm, 0.9 * cm, f"{d.page}")

    doc.build(flow, onFirstPage=footer, onLaterPages=footer)
    pages = len(PdfReader(out).pages)
    print(f"{os.path.relpath(out, ROOT)}: {pages} page(s)" + (f", {len(left)} LIVE placeholder(s) left" if left else ""))
    return pages


if __name__ == "__main__":
    fill = sys.argv[sys.argv.index("--fill") + 1] if "--fill" in sys.argv else None
    for p in sorted(glob.glob(os.path.join(ROOT, "submission", "*.md"))):
        build(p, fill)
