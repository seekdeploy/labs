"""Makes three test pages as PDFs, with the ground truth written next to them.

Every word on every page is placed by this script, so the true reading order and the
true table cells are known exactly. Text is invented; no real document is used.
Usage: python make_pages.py <out dir>
"""
import json, sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase.pdfmetrics import stringWidth

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
W, H = A4
FONT, SIZE, LEAD = 'Helvetica', 10.5, 14

COL_A = ("Warehouse robots move shelves to the people who pick orders. Each robot follows "
         "a grid of floor markers and reports its position many times a second. When two "
         "robots want the same square, the scheduler decides who waits. Most delays come "
         "from these small decisions, not from the robots themselves.").split()
COL_B = ("Batteries are the other limit. A robot that stops to charge leaves a gap in the "
         "flow, so charging is planned like any other job. The best schedules charge "
         "robots in short bursts during quiet minutes. That keeps the fleet moving through "
         "the busy hours of the afternoon.").split()

def wrap(words, width):
    lines, cur = [], []
    for w in words:
        if cur and stringWidth(' '.join(cur + [w]), FONT, SIZE) > width:
            lines.append(cur); cur = []
        cur.append(w)
    return lines + [cur]

def two_column():
    c = canvas.Canvas(str(out / 'two-column.pdf'), pagesize=A4)
    order = []
    c.setFont(FONT, 9); c.drawString(60, H - 40, 'Field Notes on Logistics'); order += 'Field Notes on Logistics'.split()
    c.setFont('Helvetica-Bold', 16); c.drawString(60, H - 80, 'How the robots share a floor'); order += 'How the robots share a floor'.split()
    c.setFont(FONT, SIZE)
    for x, words in ((60, COL_A), (W / 2 + 15, COL_B)):
        y = H - 120
        for line in wrap(words, W / 2 - 75):
            c.drawString(x, y, ' '.join(line)); y -= LEAD; order += line
    c.setFont(FONT, 9); c.drawString(W / 2 - 10, 40, 'Page 7'); order += ['Page', '7']
    c.save()
    return {'reading_order': order}

def table():
    c = canvas.Canvas(str(out / 'table.pdf'), pagesize=A4)
    c.setFont('Helvetica-Bold', 14); c.drawString(60, H - 80, 'Quarterly shipments by region')
    rows = [['Region', 'Q1', 'Q2', 'Change'],
            ['North', '1,204', '1,388', '+15%'],
            ['South', '987', '912', '-8%'],
            ['East coast', '2,410', '2,655', '+10%'],
            ['West', '1,032', '1,040', '+1%'],
            ['Total', '5,633', '5,995', '+6%']]
    xs, right = [60, 260, 360, 470], [False, True, True, True]
    y = H - 130
    for i, row in enumerate(rows):
        c.setFont('Helvetica-Bold' if i in (0, len(rows) - 1) else FONT, SIZE)
        for x, cell, r in zip(xs, row, right):
            (c.drawRightString if r else c.drawString)(x + (70 if r else 0), y, cell)
        y -= 22
    c.setFont(FONT, 9); c.drawString(60, y - 10, 'Figures are invented for this test.')
    c.save()
    return {'cells': rows}

def sidebar():
    c = canvas.Canvas(str(out / 'sidebar.pdf'), pagesize=A4)
    order = []
    c.setFont(FONT, SIZE)
    main = ("The new depot opened in March. It holds twice the stock of the old site and "
            "ships most orders within a day. Staff moved over in two groups so that the old "
            "site could keep running until the last week.").split()
    side = "Key dates: lease signed in October, fit-out finished in February, first orders in March.".split()
    y = H - 100
    for line in wrap(main, 300):
        c.drawString(60, y, ' '.join(line)); y -= LEAD; order += line
    c.rect(400, H - 190, 140, 100)
    y = H - 110
    for line in wrap(side, 125):
        c.drawString(408, y, ' '.join(line)); y -= LEAD
    c.save()
    return {'main': main, 'side': side}

truth = {'two-column': two_column(), 'table': table(), 'sidebar': sidebar()}
(out / 'truth.json').write_text(json.dumps(truth, indent=1))
print('wrote', sorted(p.name for p in out.iterdir()))
