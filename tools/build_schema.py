"""Генерує relational-schema.drawio (draw.io) та relational-schema.svg з одного опису схеми."""
import html

ROW, HEAD, W = 26, 34, 400
# назва: (x, y, колір, [(стовпець, тип, ключ)])
T = {
    "category": (1000, 60, "#e1d5e7", [
        ("code", "VARCHAR(10)", "PK"), ("name", "VARCHAR(100)", "UQ, NN"),
        ("parent_code", "VARCHAR(10)", "FK")]),
    "book": (1000, 330, "#d5e8d4", [
        ("isbn", "CHAR(13)", "PK"), ("title", "VARCHAR(200)", "NN"), ("pub_year", "SMALLINT", "NN"),
        ("publisher", "VARCHAR(100)", "NN"), ("pages", "INTEGER", ""), ("language", "CHAR(2)", "NN"),
        ("category_code", "VARCHAR(10)", "FK, NN")]),
    "book_author": (1520, 330, "#fff2cc", [
        ("isbn", "CHAR(13)", "PK, FK"), ("author_id", "INTEGER", "PK, FK"),
        ("author_order", "SMALLINT", "NN")]),
    "author": (1520, 60, "#d5e8d4", [
        ("author_id", "INTEGER", "PK"), ("full_name", "VARCHAR(150)", "NN"), ("birth_year", "SMALLINT", "")]),
    "copy": (1000, 720, "#d5e8d4", [
        ("inv_no", "VARCHAR(12)", "PK"), ("isbn", "CHAR(13)", "FK, NN"), ("received_on", "DATE", "NN"),
        ("shelf", "VARCHAR(20)", "NN"), ("state", "VARCHAR(12)", "NN")]),
    "reader": (40, 470, "#dae8fc", [
        ("card_no", "VARCHAR(10)", "PK"), ("full_name", "VARCHAR(150)", "NN"), ("category", "VARCHAR(10)", "NN"),
        ("group_or_dept", "VARCHAR(50)", "NN"), ("phone", "VARCHAR(13)", ""), ("email", "VARCHAR(100)", "UQ, NN"),
        ("registered_on", "DATE", "NN"), ("status", "VARCHAR(12)", "NN")]),
    "reservation": (520, 120, "#fff2cc", [
        ("res_id", "INTEGER", "PK"), ("isbn", "CHAR(13)", "FK, NN"), ("card_no", "VARCHAR(10)", "FK, NN"),
        ("created_at", "TIMESTAMP", "NN"), ("status", "VARCHAR(10)", "NN"), ("held_inv_no", "VARCHAR(12)", "FK")]),
    "loan": (520, 720, "#fff2cc", [
        ("loan_id", "INTEGER", "PK"), ("inv_no", "VARCHAR(12)", "FK, NN"), ("card_no", "VARCHAR(10)", "FK, NN"),
        ("issued_on", "DATE", "NN"), ("due_on", "DATE", "NN"), ("returned_on", "DATE", ""),
        ("fine_amount", "NUMERIC(8,2)", ""), ("fine_paid_on", "DATE", "")]),
}
# (батьківська, PK-стовпець, дочірня, FK-стовпець, позначка біля батька, біля дочірньої, маршрут)
# позначки: one = 1..1, zero_one = 0..1, zero_many = 0..N, one_many = 1..N
FK = [
    ("category", "code", "book", "category_code", "one", "zero_many", "v"),
    ("category", "code", "category", "parent_code", "zero_one", "zero_many", "self"),
    ("book", "isbn", "book_author", "isbn", "one", "zero_many", "h"),
    ("author", "author_id", "book_author", "author_id", "one", "one_many", "v"),
    ("book", "isbn", "copy", "isbn", "one", "zero_many", "v"),
    ("book", "isbn", "reservation", "isbn", "one", "zero_many", "h"),
    ("reader", "card_no", "reservation", "card_no", "one", "zero_many", "h"),
    ("reader", "card_no", "loan", "card_no", "one", "zero_many", "h"),
    ("copy", "inv_no", "loan", "inv_no", "one", "zero_many", "h"),
    ("copy", "inv_no", "reservation", "held_inv_no", "zero_one", "zero_many", "copy_top"),
]
WIDTH, HEIGHT = 1980, 1100
TITLE = "Бібліотека коледжу — реляційна схема (PostgreSQL, нотація Crow's Foot)"


def height(t):
    return HEAD + ROW * len(T[t][3])


def row_y(t, col):
    x, y, _, cols = T[t]
    i = [c[0] for c in cols].index(col)
    return y + HEAD + ROW * i + ROW / 2


def route(p, pc, c, cc, kind):
    """Повертає ламану (список точок) від батьківської до дочірньої таблиці."""
    px, py, _, _ = T[p]
    cx, cy, _, _ = T[c]
    if kind == "self":
        y1, y2 = row_y(p, pc), row_y(c, cc)
        return [(px + W, y1), (px + W + 40, y1), (px + W + 40, y2), (px + W, y2)]
    if kind == "copy_top":
        y2 = row_y(c, cc)
        return [(px + 50, py), (px + 50, py - 80), (cx + W + 20, py - 80), (cx + W + 20, y2), (cx + W, y2)]
    if kind == "v":
        down = cy > py
        x1 = px + W / 2 if p != "author" else px + W / 2
        x2 = cx + W / 2
        ys = py + height(p) if down else py
        ye = cy if down else cy + height(c)
        if p == "author":
            return [(x1, ys), (x2, ye)]
        mid = (ys + ye) / 2
        return [(x1, ys), (x1, mid), (x2, mid), (x2, ye)]
    y1, y2 = row_y(p, pc), row_y(c, cc)
    if px < cx:
        xs, xe = px + W, cx
    else:
        xs, xe = px, cx + W
    gap = {("book", "reservation"): 0.6,
           ("reader", "reservation"): 0.5, ("reader", "loan"): 0.5,
           ("copy", "loan"): 0.5, ("book", "book_author"): 0.5}[(p, c)]
    mx = xs + (xe - xs) * gap
    return [(xs, y1), (mx, y1), (mx, y2), (xe, y2)]


def marker(x, y, dx, dy, kind):
    """Позначка Crow's Foot у точці (x, y); (dx, dy) — напрямок від таблиці назовні."""
    px, py = -dy, dx   # перпендикуляр
    s = []

    def bar(d):
        bx, by = x + dx * d, y + dy * d
        s.append(f'<line x1="{bx+px*9}" y1="{by+py*9}" x2="{bx-px*9}" y2="{by-py*9}" stroke="#333" stroke-width="1.8"/>')

    def circle(d):
        s.append(f'<circle cx="{x+dx*d}" cy="{y+dy*d}" r="6" fill="white" stroke="#333" stroke-width="1.8"/>')

    def crow():
        tx, ty = x + dx * 14, y + dy * 14
        for k in (-1, 0, 1):
            s.append(f'<line x1="{tx}" y1="{ty}" x2="{x+px*9*k}" y2="{y+py*9*k}" stroke="#333" stroke-width="1.8"/>')

    if kind == "one":
        bar(8); bar(14)
    elif kind == "zero_one":
        bar(8); circle(22)
    elif kind == "zero_many":
        crow(); circle(22)
    elif kind == "one_many":
        crow(); bar(20)
    return "".join(s)


def svg():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
         f'font-family="DejaVu Sans, Arial, sans-serif">',
         f'<rect width="{WIDTH}" height="{HEIGHT}" fill="white"/>',
         f'<text x="{WIDTH/2}" y="36" font-size="24" font-weight="bold" text-anchor="middle">{html.escape(TITLE)}</text>']
    for p, pc, c, cc, mp, mc, kind in FK:
        pts = route(p, pc, c, cc, kind)
        o.append('<polyline points="' + " ".join(f"{a:.0f},{b:.0f}" for a, b in pts) +
                 '" fill="none" stroke="#333" stroke-width="1.6"/>')
        (x0, y0), (x1, y1) = pts[0], pts[1]
        n = max(abs(x1 - x0), abs(y1 - y0))
        o.append(marker(x0, y0, (x1 - x0) / n, (y1 - y0) / n, mp))
        (x0, y0), (x1, y1) = pts[-1], pts[-2]
        n = max(abs(x1 - x0), abs(y1 - y0))
        o.append(marker(x0, y0, (x1 - x0) / n, (y1 - y0) / n, mc))
    for t, (x, y, color, cols) in T.items():
        h = height(t)
        o.append(f'<rect x="{x}" y="{y}" width="{W}" height="{h}" fill="white" stroke="#444" stroke-width="1.6"/>'
                 f'<rect x="{x}" y="{y}" width="{W}" height="{HEAD}" fill="{color}" stroke="#444" stroke-width="1.6"/>'
                 f'<text x="{x+W/2}" y="{y+23}" font-size="17" font-weight="bold" text-anchor="middle">{t}</text>')
        for i, (name, typ, key) in enumerate(cols):
            ry = y + HEAD + ROW * i
            bold = ' font-weight="bold"' if "PK" in key else ""
            und = ' text-decoration="underline"' if "PK" in key else ""
            o.append(f'<line x1="{x}" y1="{ry}" x2="{x+W}" y2="{ry}" stroke="#ddd"/>'
                     f'<text x="{x+10}" y="{ry+18}" font-size="13" fill="#555"{bold}>{html.escape(key)}</text>'
                     f'<text x="{x+80}" y="{ry+18}" font-size="14"{bold}{und}>{name}</text>'
                     f'<text x="{x+W-10}" y="{ry+18}" font-size="13" fill="#555" text-anchor="end">{typ}</text>')
    lx, ly = 1010, 920
    o.append(f'<rect x="{lx-10}" y="{ly-10}" width="900" height="160" fill="none" stroke="#999"/>'
             f'<text x="{lx}" y="{ly+14}" font-size="15" font-weight="bold">Легенда</text>'
             f'<text x="{lx}" y="{ly+40}" font-size="14">PK — первинний ключ (підкреслено), FK — зовнішній ключ, '
             f'UQ — унікальний, NN — NOT NULL</text>')
    items = [("one", "рівно один (1..1)"), ("zero_one", "нуль або один (0..1)"),
             ("zero_many", "нуль або багато (0..N)"), ("one_many", "один або багато (1..N)")]
    for k, (kind, lab) in enumerate(items):
        bx, by = lx + (k % 2) * 430, ly + 75 + (k // 2) * 40
        o.append(f'<line x1="{bx}" y1="{by}" x2="{bx+60}" y2="{by}" stroke="#333" stroke-width="1.6"/>'
                 + marker(bx + 60, by, -1, 0, kind) +
                 f'<text x="{bx+80}" y="{by+5}" font-size="14">{lab}</text>')
    o.append(f'<text x="{lx+0}" y="{ly+150}" font-size="13" fill="#555">Позначка стоїть біля таблиці, '
             f'кількість рядків якої вона описує.</text>')
    o.append("</svg>")
    return "\n".join(o)


def drawio():
    arrow = {"one": "ERmandOne", "zero_one": "ERzeroToOne", "zero_many": "ERzeroToMany", "one_many": "ERoneToMany"}
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>',
             f'<mxCell id="title" value="{html.escape(TITLE)}" style="text;html=1;fontSize=22;fontStyle=1;align=center;" '
             f'vertex="1" parent="1"><mxGeometry x="0" y="10" width="{WIDTH}" height="40" as="geometry"/></mxCell>']
    for t, (x, y, color, cols) in T.items():
        cells.append(f'<mxCell id="{t}" value="{t}" style="shape=table;startSize={HEAD};container=1;collapsible=0;'
                     f'childLayout=tableLayout;fixedRows=1;rowLines=1;fontStyle=1;fontSize=16;align=center;'
                     f'fillColor={color};strokeColor=#444444;html=1;" vertex="1" parent="1">'
                     f'<mxGeometry x="{x}" y="{y}" width="{W}" height="{height(t)}" as="geometry"/></mxCell>')
        for i, (name, typ, key) in enumerate(cols):
            rid = f"{t}.{name}"
            pk = "PK" in key
            cells.append(f'<mxCell id="{rid}" value="" style="shape=tableRow;horizontal=0;startSize=0;swimlaneHead=0;'
                         f'swimlaneBody=0;fillColor=none;collapsible=0;dropTarget=0;points=[[0,0.5],[1,0.5]];'
                         f'portConstraint=eastwest;top=0;left=0;right=0;bottom={1 if pk else 0};html=1;" '
                         f'vertex="1" parent="{t}"><mxGeometry y="{HEAD + ROW*i}" width="{W}" height="{ROW}" as="geometry"/></mxCell>')
            for j, (val, wdt, extra) in enumerate(((key, 70, "fontColor=#555555;"),
                                                   (name, 190, "fontStyle=5;" if pk else ""),
                                                   (typ, 140, "fontColor=#555555;align=right;"))):
                cells.append(f'<mxCell id="{rid}.{j}" value="{html.escape(val)}" style="shape=partialRectangle;'
                             f'connectable=0;fillColor=none;top=0;left=0;bottom=0;right=0;align=left;'
                             f'spacingLeft=6;overflow=hidden;html=1;{extra}" vertex="1" parent="{rid}">'
                             f'<mxGeometry x="{[0, 70, 260][j]}" width="{wdt}" height="{ROW}" as="geometry"/></mxCell>')
    for k, (p, pc, c, cc, mp, mc, kind) in enumerate(FK):
        pts = route(p, pc, c, cc, kind)[1:-1]
        wp = "".join(f'<mxPoint x="{a:.0f}" y="{b:.0f}"/>' for a, b in pts)
        src, extra = (p, "exitX=0.125;exitY=0;exitDx=0;exitDy=0;") if kind == "copy_top" else (f"{p}.{pc}", "")
        cells.append(f'<mxCell id="fk{k}" value="" style="edgeStyle=none;html=1;strokeWidth=1.6;{extra}'
                     f'startArrow={arrow[mp]};endArrow={arrow[mc]};startFill=0;endFill=0;startSize=12;endSize=12;" '
                     f'edge="1" parent="1" source="{src}" target="{c}.{cc}">'
                     f'<mxGeometry relative="1" as="geometry"><Array as="points">{wp}</Array></mxGeometry></mxCell>')
    body = "\n        ".join(cells)
    return f'''<mxfile host="app.diagrams.net" type="device">
  <diagram id="relational-library" name="Реляційна схема">
    <mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" guides="1" page="1" pageScale="1" pageWidth="{WIDTH}" pageHeight="{HEIGHT}" math="0" shadow="0">
      <root>
        {body}
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
'''


if __name__ == "__main__":
    open("relational-schema.svg", "w", encoding="utf-8").write(svg())
    open("relational-schema.drawio", "w", encoding="utf-8").write(drawio())
    print("tables:", len(T), "foreign keys:", len(FK))
