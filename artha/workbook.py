"""An Excel valuation model of one company, built from what the site has collected.

    python -m artha.workbook HAVELLS state.json        (state.json is what the page sends: the reader's choices and the site's own results)

Analysis sheets come first, raw data after. Blue is a figure from a source, black is a formula, red is an assumption the reader can change.
Every formula is worked out here as well, so the file shows its results before Excel is allowed to calculate."""
from datetime import date, datetime
import io, json, re, sys, zipfile
import xlsxwriter
from . import capital, company, dcf, industry, parts, residual
from .workbook_calc import Book, letters
from .workbook_trace import Cell, CRORE

ORANGE, PEACH, SAND, GOLD, INK, GREY, LINE, TEAL = '#FD5F07', '#FFE3D1', '#FFF7F1', '#FFC94D', '#262626', '#7F7F7F', '#D9D9D9', '#1F6F78'
YELLOW, BLUE, RED, ROSE = '#FFFBD6', '#0000FF', '#FF0000', '#FFF0F0'
none = '"–"'
LOOK = dict(
    cr=dict(num_format=f'#,##0;(#,##0);{none}'), cr1=dict(num_format=f'#,##0.0;(#,##0.0);{none}'), cr2=dict(num_format=f'#,##0.00;(#,##0.00);{none}'), pct=dict(num_format=f'0.0%;(0.0%);{none}'), pct2=dict(num_format=f'0.00%;(0.00%);{none}'), move=dict(num_format='+0.0%;-0.0%;0.0%'),
    x=dict(num_format=f'0.0"x";(0.0"x");{none}'), x2=dict(num_format='0.00"x"'), rs=dict(num_format=f'"₹"#,##0.00;("₹"#,##0.00);{none}'), rs0=dict(num_format=f'"₹"#,##0;("₹"#,##0);{none}'), n2=dict(num_format='0.00;(0.00);0.00'), n3=dict(num_format='0.000'), whole=dict(num_format='0'),
    day=dict(num_format='d mmm yyyy', align='right'), year=dict(num_format='mmm-yy"A"', align='right'), ahead=dict(num_format='mmm-yy"E"', align='right'), month=dict(num_format='mmm-yy', align='right'),
    source=dict(font_color=BLUE, bg_color=YELLOW), change=dict(font_color=RED, bg_color=ROSE, bold=True, border=4, border_color=RED), out=dict(bg_color=GOLD, font_color='#000000', bold=True, border=1), use=dict(bold=True, bg_color=PEACH),
    head=dict(bg_color=ORANGE, font_color='#FFFFFF', bold=True, bottom=1, bottom_color='#FFFFFF'), sub=dict(bg_color=PEACH, bold=True, bottom=1, bottom_color=ORANGE), bold=dict(bold=True), note=dict(font_color=GREY, italic=True, font_size=9), faint=dict(font_color=GREY),
    sum=dict(bold=True, top=1), under=dict(bottom=4, bottom_color=LINE), right=dict(align='right'), mid=dict(align='center'), wrap=dict(text_wrap=True, valign='top'), indent=dict(indent=1), italic=dict(italic=True, font_color='#595959'), core=dict(bg_color=ORANGE, font_color='#FFFFFF', bold=True), axis=dict(bg_color=PEACH, bold=True), left=dict(align='left'),
    big=dict(font_size=18, bold=True, font_color=ORANGE, align='center'), box=dict(bg_color=SAND, align='center'), link=dict(font_color=ORANGE, underline=1, bold=True), red=dict(font_color=RED, bold=True), web=dict(font_color=TEAL, underline=1))
TEXTS = {'Ticker', 'Industry', 'Currency', 'What', 'Kind', 'Subject', 'Unit', 'Region'}
RING = [ORANGE, '#404040', TEAL, '#C2410C', '#737373', '#B45309', '#0F4C5C', '#7C2D12', '#A16207', '#595959']
PALETTE = [ORANGE, '#404040', '#FFB27D', TEAL, '#FFC94D', '#A6A6A6', '#C2410C', '#7FB3B8', '#FFD8BF', '#737373']


def words(v):
    """Text from outside. It can never be taken for a formula."""
    v = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', str(v if v is not None else ''))[:32000]
    return ' '+v if v[:1] == '=' else v


def when(v): return date.fromisoformat(v[:10]) if v else 'n.a.'


class Page:
    """One sheet, held in memory until every formula is known."""
    def __init__(self, model, name, title, units, widths, raw=False):
        self.model, self.name, self.cells, self.styles, self.after, self.rows, self.tables, self.widths = model, name, {}, {}, [], {}, [], widths
        self.joins, self.deep = [], 0
        self.raw, self.last, self.freeze, self.title = raw, len(widths), None, title
        model.pages[name] = self
        for r, (v, look) in enumerate([(model.name, dict(font_size=20, bold=True)), (title, dict(font_size=14, bold=True)), (units, dict(font_size=9, italic=True))], 1):
            for c in range(1, self.last+1): self.style(r, c, dict(bg_color=TEAL if raw else ORANGE, font_color='#FFFFFF'))
            self.put(r, 2, v, dict(bg_color=TEAL if raw else ORANGE, font_color='#FFFFFF', valign='vcenter', **look))
        self.rows.update({1: 30, 2: 21, 3: 15, 4: 8})

    def style(self, r, c, *looks):
        held = self.styles.setdefault((r, c), {})
        for x in looks: held.update(LOOK[x] if isinstance(x, str) else x)

    def put(self, r, c, v, *looks):
        if v is not None: self.cells[r, c] = v.replace(self.name+'!', '') if isinstance(v, str) and v.startswith('=') else v
        self.style(r, c, *looks)
        return self.at(r, c)

    def figure(self, r, c, v, p, *looks):
        """A figure from the site's readers: black with its formula when the source line is known, otherwise blue."""
        if v is None: return self.put(r, c, 'n.a.', 'faint', 'right', *looks)
        if isinstance(v, Cell) and v.p == p: return self.put(r, c, '='+v.formula, *looks)
        return self.put(r, c, float(v)/CRORE**p, *looks, 'source')

    def at(self, r, c, lock=True): return f'{self.name}!${letters(c)}${r}' if lock else f'{self.name}!{letters(c)}{r}'
    def span(self, r1, c1, r2, c2): return f'{self.name}!${letters(c1)}${r1}:${letters(c2)}${r2}'

    def band(self, r, c1, c2, text, look='head'):
        more = [dict(bg_color=TEAL)] if self.raw and look == 'head' else []
        for c in range(c1, c2+1): self.style(r, c, look, *more)
        self.put(r, c1, text, look, *more)

    def heads(self, r, c, items, look='sub', left=()):
        """Column headings. `left` names the columns that hold text."""
        if any(isinstance(x, str) and c+i-1 < len(self.widths) and len(x) > self.widths[c+i-1] for i, x in enumerate(items)): self.rows[r] = 30
        for i, x in enumerate(items): self.put(r, c+i, x, look, *(['right'] if i and c+i not in left and x not in TEXTS else []), dict(text_wrap=True, valign='vcenter'))

    def table(self, top, left, down, across, corner, row_input=None, col_input=None):
        """An Excel data table: down x across results, with the inputs to try in the row above and the column to the left."""
        self.tables.append((top, left, down, across, corner, row_input, col_input))

    def chart(self, r, c, kind, series, title, size=(560, 300), sub=None, extra=None, line=None, shift=0, **axes):
        """A native chart, tied to cells. `line` adds line series on top of columns."""
        self.deep = max(self.deep, r+int(size[1]/20)+1)
        def draw(ws, book):
            def build(kind, sub, series):
                ch = book.add_chart(dict(type=kind, **({'subtype': sub} if sub else {})))
                for i, s in enumerate(series):
                    colour = s.pop('colour', PALETTE[i % len(PALETTE)])
                    look = {} if kind in ('doughnut', 'pie') else dict(line=dict(color=colour, width=2.25, **({'dash_type': s.pop('dash')} if 'dash' in s else {}))) if kind == 'line' else {} if kind == 'scatter' else dict(fill=dict(none=True) if colour is None else dict(color=colour), border=dict(none=True))
                    if kind == 'line' and 'marker' in s: s['marker'] = {'fill': dict(color=colour), 'border': dict(color='#FFFFFF'), **s['marker']}
                    ch.add_series({**look, **s})
                return ch
            ch = build(kind, sub, [dict(s) for s in series])
            if line:
                top = build('line', None, [dict(s) for s in line]); ch.combine(top)
                if axes.get('y2'): top.set_y2_axis(dict(num_font=dict(name='Arial', size=8, color='#595959'), line=dict(none=True), **axes['y2']))
            font = dict(name='Arial', size=8, color='#595959')
            ch.set_title(dict(name=title, overlay=False, name_font=dict(name='Arial', size=11, bold=True, color=INK)))
            if kind not in ('doughnut', 'pie'):
                ch.set_x_axis({'num_font': font, 'line': dict(color=LINE), 'name_font': dict(name='Arial', size=9, bold=False, color='#595959'), 'label_position': 'low', **axes.get('x', {})})
                ch.set_y_axis({'num_font': font, 'line': dict(none=True), 'major_gridlines': dict(visible=True, line=dict(color='#EDEDED')), 'name_font': dict(name='Arial', size=9, bold=False, color='#595959'), **axes.get('y', {})})
            ch.set_legend(dict(position='bottom', font=font, **({'delete_series': axes['hide']} if axes.get('hide') else {})) if axes.get('legend', True) else dict(none=True))
            ch.set_chartarea(dict(border=dict(color='#E7E0DB'), fill=dict(color='#FFFFFF'))); ch.set_plotarea(dict(fill=dict(none=True)))
            ch.set_size(dict(width=size[0], height=size[1])); ch.show_blanks_as('gap')
            if extra: extra(ch)
            ws.insert_chart(r-1, c-1, ch, dict(object_position=2, x_offset=4+shift, y_offset=4, description=title))
        self.after.append(draw)

    def choice(self, r, c, options, message): self.after.append(lambda ws, book: ws.data_validation(r-1, c-1, r-1, c-1, dict(validate='list', source=options, input_title='You can change this', input_message=message[:250])))
    def link(self, r, c, where, text, look='link'): self.put(r, c, text, look); self.after.append(lambda ws, book: ws.write_url(r-1, c-1, where, self.model.format(self.styles[r, c]), text))


class Model:
    def __init__(self, name): self.name, self.pages, self.formats, self.order = name, {}, {}, []

    def format(self, look):
        key = json.dumps(look, sort_keys=True)
        if key not in self.formats: self.formats[key] = self.out.add_format({'font_name': 'Arial', 'font_size': 10, 'valign': 'vcenter', **look})
        return self.formats[key]

    def solve(self):
        """Every result. Data tables come first, because other formulas read them."""
        cells = {(n, r, c): v for n, p in self.pages.items() for (r, c), v in p.cells.items()}
        book = Book(cells)
        for n, p in self.pages.items():
            for top, left, down, across, corner, row_input, col_input in p.tables:
                for i in range(down):
                    for j in range(across):
                        change = {(n, *row_input): cells[n, top-1, left+j]} if row_input else {}
                        if col_input: change[n, *col_input] = cells[n, top+i, left-1]
                        v = book.when(change, n, *(corner if row_input and col_input else (top-1, left+j)))
                        p.cells[top+i, left+j] = v
        for n, p in self.pages.items():
            for (r, c), v in p.cells.items(): cells[n, r, c] = v
        self.book = Book(cells)
        self.results = {k: self.book.value(*k) for k, v in cells.items() if isinstance(v, str) and v.startswith('=')}
        self.errors = {k: v for k, v in self.results.items() if isinstance(v, str) and re.fullmatch(r'#[A-Z/0]+[!?]?', v)}
        return self

    def save(self):
        memory = io.BytesIO()
        self.formats, self.out = {}, xlsxwriter.Workbook(memory, dict(in_memory=True))
        self.out.set_properties(dict(title=self.name+' valuation model', subject='Equity valuation', author='Artha', comments='Personal research, not advice'))
        self.out.set_calc_mode('auto')
        for n in self.order:
            p, ws = self.pages[n], self.out.add_worksheet(n)
            ws.hide_gridlines(2); ws.set_tab_color(TEAL if p.raw else ORANGE); ws.set_zoom(85 if not p.raw else 80); ws.set_default_row(15.5)
            for c, w in enumerate(p.widths): ws.set_column(c, c, w, self.format({}), getattr(p, 'folded', {}).get(c+1, {}))
            for r, h in p.rows.items(): ws.set_row(r-1, h)
            for (r, c), look in p.styles.items():
                v, f = p.cells.get((r, c)), self.format(look)
                if v is None: ws.write_blank(r-1, c-1, None, f)
                elif isinstance(v, str) and v.startswith('='): 
                    got = self.results[n, r, c]; ws.write_formula(r-1, c-1, v, f, got)
                elif isinstance(v, (date, datetime)): ws.write_datetime(r-1, c-1, datetime(v.year, v.month, v.day), f)
                elif isinstance(v, bool): ws.write_boolean(r-1, c-1, v, f)
                elif isinstance(v, (int, float)): ws.write_number(r-1, c-1, float(v), f)
                else: ws.write_string(r-1, c-1, v, f)
            for work in p.after: work(ws, self.out)
            if p.freeze: ws.freeze_panes(*p.freeze)
            ws.print_area(0, 0, max(p.deep, *(r for r, _ in p.styles)), p.last-1); ws.set_landscape(); ws.set_paper(9); ws.fit_to_pages(1, 0); ws.set_margins(.4, .4, .5, .5); ws.set_footer('&L&8Artha · personal research, not advice&C&8&A&R&8Page &P of &N')
            if not p.raw: ws.ignore_errors(dict(formula_differs='A1:XFD1048576', empty_cell_reference='A1:XFD1048576'))
        self.pages[self.order[0]]; self.out.get_worksheet_by_name(self.order[0]).activate(); self.out.close()
        return self.tabled(memory.getvalue())

    def tabled(self, body):
        """xlsxwriter has no data tables. Excel keeps one as a mark on its first cell, which is added here to the finished file."""
        wanted = {f'xl/worksheets/sheet{i}.xml': self.pages[n].tables for i, n in enumerate(self.order, 1) if self.pages[n].tables}
        out = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(body)) as old, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as new:
            for item in old.infolist():
                data = old.read(item)
                if item.filename in wanted:
                    xml = data.decode('utf8')
                    for top, left, down, across, corner, row_input, col_input in wanted[item.filename]:
                        spot = lambda x: letters(x[1])+str(x[0])
                        kind = f'dt2D="1" dtr="1" r1="{spot(row_input)}" r2="{spot(col_input)}"' if row_input and col_input else f'dt2D="0" dtr="{int(bool(row_input))}" r1="{spot(row_input or col_input)}"'
                        mark = f'<f t="dataTable" ref="{letters(left)}{top}:{letters(left+across-1)}{top+down-1}" {kind}/>'
                        xml, n = re.subn(rf'(<c r="{letters(left)}{top}"[^>]*>)(<v>)', lambda m: m[1]+mark+m[2], xml)
                        if n != 1: raise ValueError('A data table could not be placed')
                    data = xml.encode('utf8')
                new.writestr(item, data)
        return out.getvalue()


# ---- Raw data ----
MONEY = {'marketCap', 'enterpriseValue', 'totalDebt', 'totalCash', 'totalRevenue', 'ebitda', 'sharesOutstanding', 'floatShares'}


def filed_page(m, name, title, sheets):
    """Filed statements, oldest year on the left. Returns the same tables with every figure tied to its cell."""
    n = max((len(t['cols']) for _, t in sheets), default=0)
    p = Page(m, name, title, '₹ crore, except figures per share · as filed with NSE, line by line · blue figures are from the source', [2, 58, 11]+[12.5]*n, raw=True)
    r, out = 5, []
    for text, t in sheets:
        k = len(t['cols'])
        p.band(r, 2, 3+k, text); p.heads(r+1, 2, ['Line as filed', 'Unit']); rows = []
        for i, c in enumerate(t['cols']): p.put(r+1, 3+k-i, when(c['end']), 'sub', 'month')
        r += 2
        for row in t['rows']:
            share = 'share' in (row['unit'] or ''); values = []
            looks = ['bold'] if row['role'] in ('heading', 'total') else []
            p.put(r, 2, words(row['label']), dict(indent=min(6, row['level'])), *looks, *(['under'] if row['role'] != 'heading' else []))
            if row['role'] != 'heading': p.put(r, 3, '₹ a share' if share else '₹ crore', 'faint', 'under')
            for i, v in enumerate(row['values']):
                if v is None or row['role'] == 'heading': values.append(v); continue
                q = 0 if share else 1
                values.append(Cell(v, p.put(r, 3+k-i, v/CRORE**q, 'cr2' if share else 'cr1', 'source', *looks), q))
            rows.append(dict(row, values=values)); r += 1
        out.append(dict(t, rows=rows)); r += 1
    p.freeze = (4, 3)
    return out


def yahoo_page(m, vendor):
    held = [(k, title, vendor[k]['annual']) for k, title in (('income', 'Income statement'), ('balance', 'Balance sheet'), ('cash', 'Cash flow')) if (vendor.get(k) or {}).get('annual')]
    if not held: return vendor
    n = max(len(t['cols']) for *_, t in held)
    p, r, out = Page(m, 'Yahoo_Accounts', 'Yearly statements from Yahoo Finance', 'Crore of the reporting currency, except per share and number of shares (crore) · kept apart from NSE filings', [2, 58, 11]+[13]*n, raw=True), 5, dict(vendor)
    for k, title, t in held:
        p.band(r, 2, 3+len(t['cols']), title); p.heads(r+1, 2, ['Line', 'Unit']); rows = []
        for i, c in enumerate(t['cols']): p.put(r+1, 2+len(t['cols'])-i+1, when(c), 'sub', 'month')
        r += 2
        for row in t['rows']:
            small = re.search(r'EPS|Per Share|Rate', row[1]); q = 0 if small else 1; new = list(row[:2])
            p.put(r, 2, words(row[0]), 'under'); p.put(r, 3, 'as given' if small else 'crore', 'faint', 'under')
            for i, v in enumerate(row[2:]): new.append(v if v is None else Cell(v, p.put(r, 2+len(t['cols'])-i+1, v/CRORE**q, 'cr2' if small else 'cr1', 'source'), q))
            rows.append(new); r += 1
        out[k] = dict(vendor[k], annual=dict(t, rows=rows)); r += 1
    p.freeze = (4, 3)
    return out


def market_page(m, data, common):
    """Prices, rates, forecasts and the credit table. Returns (addresses, the data with its figures tied to cells)."""
    p = Page(m, 'Market_Data', 'Market prices, rates and forecasts', '₹ crore unless stated · sources beside each figure', [2, 36, 14, 14, 14, 14, 14, 34, 3, 12, 12, 12, 12, 12, 3, 14, 12, 13], raw=True)
    a, info, out = {}, dict(data.get('profile') or {}), dict(data)
    days, r = data['prices']['days'], 6
    p.band(5, 2, 8, 'Share and company')
    def line(key, text, v, look, source, q=0):
        nonlocal r
        p.put(r, 2, text, 'under'); a[key] = p.put(r, 3, 'n.a.' if v is None else v/CRORE**q if isinstance(v, (int, float)) else v, look, 'source' if v is not None else 'faint', 'right'); p.put(r, 4, source, 'note'); r += 1
    line('price', 'Share price (₹)', days[-1][1], 'rs', 'Yahoo Finance close'); line('priced', 'Price date', when(days[-1][0]), 'day', 'Yahoo Finance')
    for k, text, look in (('marketCap', 'Market value', 'cr'), ('sharesOutstanding', 'Shares, Yahoo’s count (crore)', 'cr2'), ('fiftyTwoWeekHigh', '52-week high (₹)', 'rs'), ('fiftyTwoWeekLow', '52-week low (₹)', 'rs'), ('totalRevenue', 'Sales, last 12 months', 'cr'), ('ebitda', 'EBITDA, last 12 months', 'cr'), ('totalDebt', 'Total debt', 'cr'), ('totalCash', 'Cash and short-term investments', 'cr'), ('trailingEps', 'Earnings per share, last 12 months (₹)', 'rs'), ('bookValue', 'Book value per share (₹)', 'rs'), ('returnOnEquity', 'Return on equity', 'pct'), ('ebitdaMargins', 'EBITDA margin', 'pct')):
        v, q = info.get(k), int(k in MONEY)
        line(k, text, v, look, 'Yahoo Finance', q)
        if v is not None: info[k] = Cell(v, a[k], q)
    r += 1; p.band(r, 2, 8, 'Rates'); r += 1
    bond, land = common.get('bond') or {}, common.get('country') or {}
    line('bond', '10-year government bond', bond.get('rate'), 'pct2', f"RBI, {bond.get('name')}, {bond.get('date')}")
    line('spread', 'India default spread', land.get('spread'), 'pct2', f"Damodaran, {land.get('rating')}, {land.get('updated')}"); line('erp', 'Equity risk premium for India', land.get('erp'), 'pct2', f"Damodaran, {land.get('updated')}"); line('dollar', 'Rupees for one US dollar', common.get('dollar'), 'n2', 'RBI')
    r += 1; p.band(r, 2, 8, 'Analysts’ forecasts, average'); p.heads(r+1, 2, ['', 'Year to', 'Average', 'Lowest', 'Highest', 'Year before', 'Analysts']); r += 2
    est = dict(data.get('estimates') or {}); a['told'] = {}
    for k, text, q in (('revenue', 'Sales', 1), ('eps', 'Earnings per share (₹)', 0)):
        rows = []
        for i, f in enumerate((est.get(k) or [])[:2]):
            p.put(r, 2, f'{text}, year {i+1}', 'under'); a['told'][k, i, 'end'] = p.put(r, 3, when(f.get('end')), 'source', 'day'); new = dict(f)
            for c, n in enumerate(('average', 'low', 'high', 'before'), 4):
                v = f.get(n); at = p.put(r, c, 'n.a.' if v is None else v/CRORE**q, 'cr' if q else 'rs', 'source' if v is not None else 'faint', 'right'); a['told'][k, i, n] = at
                if v is not None: new[n] = Cell(v, at, q)
            p.put(r, 8, f.get('analysts') or 'n.a.', 'source', 'whole', 'right'); rows.append(new); r += 1
        est[k] = rows
    aim = est.get('target') or {}
    p.put(r, 2, 'Share price target (₹)', 'under'); a['target'] = [p.put(r, c, aim.get(n) if aim.get(n) is not None else 'n.a.', 'rs', 'source', 'right') for c, n in ((5, 'low'), (4, 'mean'), (6, 'high'))]; r += 2
    p.band(r, 2, 8, 'Borrowing margin by interest cover'); p.heads(r+1, 2, ['Interest cover, at least', 'Rating', 'Margin']); r += 2
    first, table = r, common.get('ratings') or []
    for low, grade, margin in table: p.put(r, 2, low, 'source', 'n2', 'left'); p.put(r, 3, grade, 'source', 'right'); p.put(r, 4, margin, 'source', 'pct2'); r += 1
    if table: a['cover'], a['grade'], a['margin'] = (p.span(first, c, r-1, c) for c in (2, 3, 4)); p.put(r, 2, f"Damodaran, {common.get('ratings_date')}, companies {'above' if common.get('size') == 'large' else 'below'} US$5 billion", 'note')
    # Month ends, as the site measures beta. The unfinished month is left out.
    nifty = capital.load().get('index', {}).get(capital.MAIN, {})
    ends = [{d[:7]: (d, v) for d, v in sorted(s.items()) if v and v > 0} for s in ({d[0]: d[1] for d in days}, nifty)]
    both = [k for k in sorted(ends[0].keys() & ends[1].keys()) if k != date.today().isoformat()[:7]][-61:]
    p.band(5, 10, 14, 'Month-end prices, for beta'); p.heads(6, 10, ['Month', 'Share (₹)', 'Nifty 50', 'Share moved', 'Nifty moved'])
    for i, k in enumerate(both):
        q = 7+i; p.put(q, 10, when(ends[0][k][0]), 'source', 'month'); p.put(q, 11, ends[0][k][1], 'source', 'cr2'); p.put(q, 12, ends[1][k][1], 'source', 'cr2')
        if i:
            for c in (13, 14): p.put(q, c, f'={letters(c-2)}{q}/{letters(c-2)}{q-1}-1', 'pct')
    n = len(both)
    if n > 24: a.update(months=n-1, moved=p.span(8, 13, 6+n, 13), index=p.span(8, 14, 6+n, 14))
    weeks = list({'%d-%02d' % date.fromisoformat(d[0]).isocalendar()[:2]: d for d in days if d[0] >= f'{int(days[-1][0][:4])-5}{days[-1][0][4:]}'}.values())
    p.band(5, 16, 18, 'Weekly closing price'); p.heads(6, 16, ['Week to', 'Close (₹)', 'Value today'])
    for i, d in enumerate(weeks): p.put(7+i, 16, when(d[0]), 'source', 'day'); p.put(7+i, 17, d[1], 'source', 'cr2'); p.put(7+i, 18, '=Summary!$C$6', 'cr2')
    a.update(weeks=p.span(7, 16, 6+len(weeks), 16), closes=p.span(7, 17, 6+len(weeks), 17), level=p.span(7, 18, 6+len(weeks), 18))
    p.freeze = (4, 0)
    out.update(profile=info, estimates=est)
    return a, out


def peers_page(m, data, a):
    """The company and its peers, as Yahoo gives them."""
    rows, mine = (data.get('peers') or {}).get('rows') or [], dict(data.get('profile') or {}, symbol=data['symbol'], longName=data['name'], eps=(data.get('estimates') or {}).get('eps'))
    p = Page(m, 'Peers_Data', 'Peer company figures', 'Crore of the reporting currency, except per share · Yahoo Finance · betas measured by this site on NSE prices', [2, 34, 13, 26, 9, 9, 11, 13, 12, 12, 12, 12, 11, 11, 11, 11, 10, 10, 9, 9, 10], raw=True)
    p.band(5, 2, 21, 'The company, then its peers'); p.heads(6, 2, ['Company', 'Ticker', 'Industry', 'Currency', '₹ for one', 'Price (₹)', 'Market value (₹)', 'Total debt', 'Cash', 'Sales, 12 months', 'EBITDA, 12 months', 'EPS, 12 months', 'EPS, this year', 'EPS, next year', 'Book value a share', 'EBITDA margin', 'Return on equity', 'Beta', 'Months', 'Debt / equity']); p.rows[6] = 30
    out = []
    for i, x in enumerate([mine]+rows):
        r, cash = 7+i, x.get('financialCurrency'); eps = x.get('eps') or []
        same = lambda j: eps[j]['average'] if len(eps) > j and eps[j].get('average') is not None and (not mine['eps'] or len(mine['eps']) <= j or not mine['eps'][j].get('end') or not eps[j].get('end') or abs((when(eps[j]['end'])-when(mine['eps'][j]['end'])).days) < 46) else None
        for c, v in ((2, x.get('longName') or x['symbol']), (3, x['symbol']), (4, x.get('industry') or 'n.a.'), (5, cash or 'n.a.')): p.put(r, c, words(v), 'source', 'under')
        p.put(r, 6, 1 if cash == 'INR' else '='+a['dollar'] if cash == 'USD' and data['capital'].get('dollar') else 'n.a.', 'n2', 'right')
        spot = dict(row=r)
        for c, k, v, look in ((7, 'price', x.get('currentPrice'), 'cr2'), (8, 'cap', x.get('marketCap'), 'cr'), (9, 'debt', x.get('totalDebt'), 'cr'), (10, 'cash', x.get('totalCash'), 'cr'), (11, 'sales', x.get('totalRevenue'), 'cr'), (12, 'ebitda', x.get('ebitda'), 'cr'), (13, 'pe', x.get('trailingEps'), 'cr2'), (14, 'pe1', same(0), 'cr2'), (15, 'pe2', same(1), 'cr2'), (16, 'pb', x.get('bookValue'), 'cr2'), (17, 'margin', x.get('ebitdaMargins'), 'pct'), (18, 'roe', x.get('returnOnEquity'), 'pct'), (19, 'beta', x.get('beta') if i else None, 'n2'), (20, 'months', x.get('beta_months'), 'whole')):
            q = int(c in (8, 9, 10, 11, 12))
            spot[k] = p.put(r, c, 'n.a.' if v is None else '='+v.formula if isinstance(v, Cell) else v/CRORE**q, look, 'right', 'under', *(['source'] if v is not None and not isinstance(v, Cell) else ['faint'] if v is None else []))
        f = lambda c: letters(c)+str(r)
        spot['rate'] = p.at(r, 6); spot['gear'] = p.put(r, 21, f'=IFERROR({f(9)}*{f(6)}/{f(8)},"n.a.")', 'pct', 'right', 'under'); spot.update(name=p.at(r, 2), symbol=x['symbol'], ticker=p.at(r, 3))
        out.append(spot)
    p.freeze = (6, 2)
    return out


def industry_page(m, names, his):
    """Damodaran's averages for the industries this company touches. {(industry, region): {measure: address}}"""
    p = Page(m, 'Industry_Data', 'Industry averages', 'Aswath Damodaran, NYU Stern · '+str((his or {}).get('updated') or ''), [2, 40, 14, 11, 12, 12, 12, 12, 14], raw=True)
    p.band(5, 2, 9, 'Averages used in this workbook'); p.heads(6, 2, ['Industry', 'Region', 'Companies', 'EV / EBIT', 'EV / sales', 'P / B', 'Unlevered beta', 'Return on equity']); r, out = 7, {}
    for n in names:
        for place in ('India', 'Emerging', 'Global'):
            row = ((his or {}).get('tables', {}).get(n) or {}).get(place)
            if not row: continue
            spot = {}; p.put(r, 2, n, 'source', 'under'); p.put(r, 3, {'Emerging': 'Emerging markets', 'Global': 'World'}.get(place, place), 'source', 'under'); spot['firms'] = p.put(r, 4, row['firms'], 'source', 'cr', 'under')
            for c, k, look in ((5, 'EV / EBIT', 'x'), (6, 'EV / sales', 'x'), (7, 'P/B', 'x'), (8, 'Unlevered beta', 'n2'), (9, 'Return on equity', 'pct')):
                v = row['values'].get(k); spot[k] = p.put(r, c, 'n.a.' if v is None else v, look, 'under', 'right', 'source' if v is not None else 'faint')
            out[n, place] = spot; r += 1
    return out


def events_page(m, data):
    p = Page(m, 'Owners_Events', 'Ownership, dividends and announcements', 'NSE and Yahoo Finance', [2, 14, 12, 12, 12, 3, 14, 12, 12, 3, 13, 24, 90], raw=True)
    held, a = (data.get('shareholding') or [])[:12][::-1], {}
    p.band(5, 2, 5, 'Shareholding'); p.heads(6, 2, ['Quarter to', 'Promoters', 'Public', 'Trusts'])
    for i, h in enumerate(held):
        p.put(7+i, 2, when(h['end']), 'source', 'month')
        for c, k in ((3, 'promoters'), (4, 'public'), (5, 'trusts')): p.put(7+i, c, (h.get(k) or 0)/100, 'source', 'pct')
    if held: a['owners'] = (6, 6+len(held))
    prices, last = dict(data['prices']), data['prices']['days'][-1][0]; new = []
    p.band(5, 7, 9, 'Dividends and splits'); p.heads(6, 7, ['Date', 'What', '₹ or ratio'])
    for i, (day, kind, v) in enumerate((prices.get('events') or [])[:60]):
        p.put(7+i, 7, when(day), 'source', 'day'); p.put(7+i, 8, kind, 'source'); at = p.put(7+i, 9, v, 'source', 'cr2'); new.append([day, kind, Cell(v, at) if v is not None else v])
    prices['events'] = new+(prices.get('events') or [])[60:]
    p.band(5, 11, 13, 'Company announcements to NSE, newest first'); p.heads(6, 11, ['Date', 'Kind', 'Subject'])
    for i, x in enumerate((data.get('announcements') or [])[:60]):
        p.put(7+i, 11, when(x['time']), 'source', 'day'); p.put(7+i, 12, words(x.get('kind')), 'source'); text = words((x.get('subject') or '')+(' · '+x['text'] if x.get('text') else ''))[:240]
        if re.match(r'https://[^\s"<>]+$', x.get('url') or '') and len(x['url']) < 2000: p.link(7+i, 13, x['url'], text, 'web')
        else: p.put(7+i, 13, text, 'source')
    p.freeze = (6, 0)
    return a, dict(data, prices=prices)


ANALYSIS = ['Cover', 'Summary', 'Profile', 'Assumptions', 'WACC', 'DCF', 'Residual_Income', 'Comparables', 'Sum_of_Parts', 'Ratios', 'Checks']


def build(data, state):
    """data: company.payload(symbol)['data']. state: what the page sends. Returns a solved Model."""
    from . import workbook_pages as pages
    m, common, lender = Model(data['name']), data['capital'], bool(data['capital'].get('lender'))
    his = industry.load(); own = common['industry']['name'] if common.get('industry') else None
    filed, tied = data.get('filed') or {}, dict(data)
    a, tied = market_page(m, data, common)
    events, tied = events_page(m, tied)
    new = dict(filed, annual=dict(filed.get('annual') or {}), interim=dict(filed.get('interim') or {}))
    for name, title, view, kinds in (('NSE_Income', 'Income statement, yearly', 'annual', ['income']), ('NSE_Balance', 'Balance sheet, year ends', 'annual', ['balance']), ('NSE_CashFlow', 'Cash flow, yearly', 'annual', ['cash']), ('NSE_Quarters', 'Income statement and segments, quarterly', 'interim', ['income', 'segments']), ('NSE_HalfYear', 'Balance sheet, half-yearly', 'interim', ['balance'])):
        held = [(k, new[view][k]) for k in kinds if (new[view].get(k) or {}).get('cols')]
        if held:
            for (k, _), t in zip(held, filed_page(m, name, title, [({'income': 'Income statement', 'balance': 'Balance sheet', 'cash': 'Cash flow', 'segments': 'Segments'}[k], t) for k, t in held])): new[view][k] = t
    tied['filed'], tied['vendor'] = new, yahoo_page(m, data.get('vendor') or {})
    # The site's own readers, now working on figures that know their cell.
    tied['dcf'] = dcf.view(tied, lender)
    tied['residual'] = residual.view(tied, own, lender, his)
    tied['sum'] = parts.view(tied, own, lender, his)
    debt = None if lender else capital.borrowing(new, tied['vendor'], (data.get('profile') or {}).get('financialCurrency'))
    segments = tied['sum'].get('rows') or []; picks = state.get('picks') or {}
    chosen = [((picks.get('sotp') or {}).get('rows') or {}).get(r['key'], {}).get('industry') or r['industry'] for r in segments]
    names = list(dict.fromkeys(n for n in [own, *chosen, parts.MIXED] if n))
    trades = industry_page(m, names, his)
    x = pages.Pages(m, tied, state, a, peers_page(m, tied, a), trades, events, debt, lender, own)
    x.draw()
    m.order = [n for n in ANALYSIS if n in m.pages]+['RAW_DATA']+[n for n in ('NSE_Income', 'NSE_Balance', 'NSE_CashFlow', 'NSE_Quarters', 'NSE_HalfYear', 'Yahoo_Accounts', 'Market_Data', 'Peers_Data', 'Industry_Data', 'Owners_Events') if n in m.pages]
    return m.solve()


def export(symbol, state):
    """(file name, the workbook) for a company the site has collected."""
    data = company.payload(symbol)['data']
    if not data or not data.get('name') or not (data.get('prices') or {}).get('days') or not data.get('capital'): raise company.CompanyError('Wait until the company has been collected, then try again.')
    m = build(data, state)
    if m.errors: raise company.CompanyError(f'The workbook has {len(m.errors)} formula errors, so it was not made.')
    return f"Artha_{re.sub(r'[^A-Z0-9]', '_', symbol)}_{data['prices']['days'][-1][0]}.xlsx", m.save()


if __name__ == '__main__':
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    from pathlib import Path
    try: name, body = export(sys.argv[1].upper(), json.loads(Path(sys.argv[2]).read_text(encoding='utf8')))
    except company.CompanyError as e: raise SystemExit(str(e))
    Path(name).write_bytes(body); print(name, len(body)//1024, 'KB')
