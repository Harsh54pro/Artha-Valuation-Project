"""The analysis sheets of the workbook. Each follows the same steps as the page's own model in capital.js, dcf.js, residual.js, comparables.js, parts.js and summary.js."""
from datetime import date
import re
from . import dcf, parts
from .workbook import GOLD, GREY, INK, LINE, ORANGE, PALETTE, PEACH, RING, TEAL, Page, when, words
from .workbook_calc import letters
from .workbook_trace import Cell, CRORE

NA = '"n.a."'
METHODS = [('dcf', 'DCF', 'DCF'), ('residual', 'Residual income', 'Residual_Income'), ('comps', 'Comparables', 'Comparables'), ('parts', 'Sum of the parts', 'Sum_of_Parts')]
FITS = {'good': 'Suits it', 'fair': 'Usable', 'weak': 'Weak fit', 'aside': 'For comparison'}
WAYS = [('ebitda', 'EV / EBITDA', 'ebitda'), ('pe', 'P/E, last 12 months', 'pe'), ('pe1', 'P/E, this year', 'pe1'), ('pe2', 'P/E, next year', 'pe2'), ('sales', 'EV / sales', 'sales'), ('pb', 'P/B', 'pb')]
PAST, AHEAD = 6, 20


def real(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float('inf')
def plus(*v):
    """The sum of the figures that were filed. None when none was, because missing is not zero."""
    v = [x for x in v if x is not None]
    return sum(v[1:], v[0]) if v else None
def over(a, b): return f'IFERROR(IF(AND(ISNUMBER({a}),ISNUMBER({b}),{a}>0,{b}>0),{a}/{b},{NA}),{NA})'


def slices():
    """Percentages on a ring chart. A slice too thin for its label has none."""
    return dict(percentage=True, num_format='[<0.04]"";0%', font=dict(name='Arial', size=8, bold=True, color='#FFFFFF'))


class Pages:
    def __init__(self, m, data, state, market, peers, trades, events, debt, lender, own):
        self.m, self.d, self.a, self.peers, self.trades, self.events, self.debt, self.lender, self.own = m, data, market, peers, trades, events, debt, lender, own
        self.site = {x['key']: x for x in state.get('methods') or [] if isinstance(x, dict) and x.get('key')}
        self.state, self.picks, self.why = state, state.get('picks') or {}, state.get('why') or {}
        self.can = {k: real((self.site.get(k) or {}).get('value')) for k, *_ in METHODS}
        self.end = data['prices']['days'][-1][0]
        self.A = {}  # addresses other sheets use

    def pick(self, group, key):
        v = (self.picks.get(group) or {}).get(key)
        return v if real(v) else None

    def draw(self):
        A, sheet = self.A, lambda *x, **k: Page(self.m, *x, **k)
        # Fixed places, so that sheets can point at each other in any order.
        A.update(value='Summary!$C$6', price=self.a['price'], tax='WACC!$E$19', ke='WACC!$E$27', wacc='WACC!$E$29', rf='WACC!$E$24', scenario='Assumptions!$D$6')
        for i, k in enumerate(('g1', 'g2', 'g3', 'margin', 'capex', 'depreciation', 'working', 'g', 'roic')): A[k] = f'Assumptions!$E${21+i}'
        for i, k in enumerate(('e1', 'e2', 'roe', 'payout', 'rg', 'lasts')): A[k] = f'Assumptions!$E${34+i}'
        A.update(years='Assumptions!$E$20')
        for i, k in enumerate(('long', 'cap', 'economy', 'leap', 'settle', 'edge', 'calm', 'fades', 'swing', 'full', 'half', 'size', 'least', 'firms')): A[k] = f'Assumptions!$C${43+i}'
        self.assumptions(sheet); self.wacc(sheet)
        if self.can['dcf']: self.dcf(sheet)
        if self.can['residual']: self.residual(sheet)
        if self.can['comps']: self.comparables(sheet)
        if self.can['parts']: self.sum(sheet)
        self.ratios(sheet); self.summary(sheet); self.profile(sheet); self.checks(sheet); self.cover(sheet); self.divider(sheet)

    # ---- Assumptions ----
    def three(self, p, r, label, default, change, look, why, message='Type your own figure here. Clear it to go back to the model’s.'):
        """Model's figure, the reader's change, and the one in use."""
        p.put(r, 2, label, 'under'); p.put(r, 3, default, look, 'under', 'right')
        p.style(r, 4, 'change', look); 
        if change is not None: p.put(r, 4, change)
        p.put(r, 5, f'=IF({p.at(r,4)}="",{p.at(r,3)},{p.at(r,4)})', look, 'use', 'right'); p.put(r, 6, words(why), 'note', 'under')
        p.after.append(lambda ws, book, r=r, message=message: ws.data_validation(r-1, 3, r-1, 3, dict(validate='any', input_title='You can change this', input_message=message[:250])))
        return p.at(r, 5)

    def assumptions(self, sheet):
        A, a, p = self.A, self.a, sheet('Assumptions', 'Assumptions · the control panel', 'Type in the red boxes. Leave one empty to use the model’s own figure. Every sheet and chart follows.', [2, 54, 16, 16, 16, 128])
        p.band(5, 2, 6, '1 · Scenario'); p.put(6, 2, 'Scenario to run: 1 Base, 2 Better, 3 Worse', 'bold'); p.put(6, 4, 1, 'change', 'whole', 'mid'); p.put(6, 5, '=CHOOSE($D$6,"Base","Better","Worse")', 'use', 'right'); p.put(6, 6, 'The Base case is the site’s own valuation. Better and Worse are simple tests, not forecasts. They change the DCF.', 'note'); p.choice(6, 4, [1, 2, 3], '1 Base, 2 Better, 3 Worse')
        p.heads(7, 2, ['What each scenario changes', 'Base', 'Better', 'Worse']); p.put(7, 6, 'In use', 'sub')
        for r, text, v, look in ((8, 'Added to sales growth, years 1 to 3', (0, .02, -.02), 'move'), (9, 'Operating margin multiplied by', (1, 1.1, .9), 'x2'), (10, 'Added to cost of capital', (0, -.005, .005), 'move')):
            p.put(r, 2, text, 'under')
            for c, n in enumerate(v, 3): p.put(r, c, n, 'change', look)
            p.put(r, 6, f'=CHOOSE($D$6,C{r},D{r},E{r})', look, 'bold', 'left')
        A.update(more='Assumptions!$F$8', times='Assumptions!$F$9', dearer='Assumptions!$F$10')
        p.heads(12, 2, ['Result by scenario', 'Scenario', 'DCF (₹)', 'Headline (₹)']); p.put(13, 2, 'Now', 'under'); p.put(13, 3, '=$D$6', 'whole', 'under', 'right'); p.put(13, 4, '='+(A_dcf := 'DCF!$H$48') if self.can['dcf'] else 'n.a.', 'rs0', 'under', 'right'); p.put(13, 5, '='+A['value'], 'rs0', 'under', 'right')
        for i, n in enumerate(('Base', 'Better', 'Worse')):
            p.put(14+i, 2, n, 'under'); p.put(14+i, 3, i+1, 'axis', 'whole')
            for c in (4, 5): p.style(14+i, c, 'rs0', 'under', 'right')
        p.table(14, 4, 3, 2, None, None, (6, 4)); p.put(14, 6, 'An Excel data table. It runs all three at once, whichever scenario is chosen above.', 'note')

        why = self.why.get('dcf') or {}
        p.band(18, 2, 6, '2 · DCF'); p.heads(19, 2, ['Assumption', 'Model’s figure', 'Your change', 'In use']); p.put(19, 6, 'Where the model’s figure comes from', 'sub')
        years = self.pick('plan', 'years')
        self.three(p, 20, 'Years until growth settles: 10, 15 or 20', 10, years if years in (10, 15, 20) else None, 'whole', 'How long growth takes to slow to its long-run rate. Open the + above the DCF columns to see years 11 to 20.'); p.after[-1] = lambda ws, book: ws.data_validation(19, 3, 19, 3, dict(validate='list', source=[10, 15, 20], ignore_blank=True, input_title='You can change this', input_message='10, 15 or 20 years'))
        w = lambda r: f'$C${r}'
        plan = [('g1', 'Sales growth, year 1', w(68)), ('g2', 'Sales growth, year 2', w(69)), ('g3', 'Sales growth, year 3', w(70)), ('margin', 'Operating margin, reached by year 5', 'AVERAGE(DCF!$D$14:$H$14)'), ('capex', 'Capital spending and leases, share of sales', 'AVERAGE(DCF!$F$27:$H$27)+IF(COUNT(DCF!$F$28:$H$28)>0,AVERAGE(DCF!$F$28:$H$28),0)'), ('depreciation', 'Depreciation, share of sales', 'AVERAGE(DCF!$F$29:$H$29)'), ('working', 'Working capital, share of sales', 'MAX(0,MEDIAN(DCF!$F$31:$H$31))'), ('g', 'Long-run growth', w(60)), ('roic', 'Return on new investment, long run', w(73))]
        for i, (k, text, f) in enumerate(plan):
            if self.can['dcf']: self.three(p, 21+i, text, '='+f, self.pick('plan', k), 'pct2', why.get(k) or '')
            else: p.put(21+i, 2, text, 'under', 'faint'); p.put(21+i, 5, 'n.a.', 'faint', 'under', 'right')
        if not self.can['dcf']: p.put(21, 6, words((self.site.get('dcf') or {}).get('why') or 'The DCF does not suit this company.'), 'note')

        why = self.why.get('residual') or {}
        p.band(32, 2, 6, '3 · Residual income'); p.heads(33, 2, ['Assumption', 'Model’s figure', 'Your change', 'In use']); p.put(33, 6, 'Where the model’s figure comes from', 'sub')
        for i, (k, text, f, look) in enumerate((('e1', 'Earnings per share, year 1 (₹)', 'Residual_Income!$H$28', 'rs'), ('e2', 'Earnings per share, year 2 (₹)', 'Residual_Income!$H$29', 'rs'), ('roe', 'Return on equity from year 5', 'Residual_Income!$H$27', 'pct2'), ('payout', 'Share of profit paid as dividends', 'Residual_Income!$H$22', 'pct2'), ('g', 'Long-run growth of book value', w(60), 'pct2'), ('lasts', 'Extra profit that lasts each year after year 10', A['fades'], 'pct2'))):
            if self.can['residual']: self.three(p, 34+i, text, '='+f, self.pick('ri', k), look, why.get(k) or '')
            else: p.put(34+i, 2, text, 'under', 'faint'); p.put(34+i, 5, 'n.a.', 'faint', 'under', 'right')

        p.band(41, 2, 6, '4 · Rules behind the model’s figures'); p.heads(42, 2, ['Rule', 'Value']); p.put(42, 6, 'What it does', 'sub'); p.style(42, 4, 'sub'); p.style(42, 5, 'sub')
        for i, (text, v, look, note) in enumerate((('Long-run growth, at most', .05, 'pct', 'About India’s long-run inflation plus a little growth. Held to the risk-free rate if that is lower.'), ('Highest growth carried past year 2', .2, 'pct', 'Faster growth rarely lasts.'), ('Growth of India’s economy, with inflation', .1, 'pct', 'Averaged with the company’s own past growth when there are no usable forecasts. World Bank: 9.6% to 11.7% a year over the last 5 to 15 years.'), ('A leap in a forecast, points above the past', .15, 'pct', 'A forecast further above the past than this, after a deal was announced, is not used.'), ('Year the margin settles', 5, 'whole', 'The margin moves evenly from last year’s to the one above.'), ('Highest return over the cost of capital', .05, 'pct', 'Competition wears high returns down, so new investment earns at most this much more than it costs.'), ('Year the return on equity settles', 5, 'whole', 'For residual income.'), ('Extra profit that lasts each year', .6, 'pct', 'Studies of listed companies find about 60% survives from one year to the next.'), ('Range used for industry multiples, up and down', .2, 'pct', 'Sets the low and high of the sum of the parts.'), ('Weight of a method that suits the company', 1, 'pct', 'For the headline value on the Summary.'), ('Weight of a usable method', .5, 'pct', 'A weak method has no weight, unless every method is weak.'), ('Largest difference in size for a peer, times', 100, 'whole', 'A peer further from the company’s own market value is left out.'), ('Fewest peers for a multiple to count', 3, 'whole', ''), ('Fewest Indian companies for an industry beta', 20, 'whole', 'With fewer, the world average is used.'))):
            p.put(43+i, 2, text, 'under'); p.put(43+i, 3, v, 'change', look); p.put(43+i, 6, note, 'note', 'under')

        p.band(58, 2, 6, '5 · How the starting growth and return are worked out'); p.heads(59, 2, ['Step', 'Result']); p.put(59, 6, 'Meaning', 'sub'); p.style(59, 4, 'sub'); p.style(59, 5, 'sub')
        t, has = a['told'], lambda i: ('revenue', i, 'average') in a['told']; deal = ((self.d.get('dcf') or {}).get('deal'))
        def step(r, text, f, look, note): p.put(r, 2, text, 'under'); p.put(r, 3, f, look, 'under', 'right'); p.put(r, 6, note, 'note', 'under')
        step(60, 'Long-run growth', f"=MIN({A['long']},{A['rf']})", 'pct2', 'The rule above, or the risk-free rate if lower.')
        if self.can['dcf']:
            step(61, 'Past growth a year', '=IF(COUNT(DCF!$C$8:$H$8)>=4,(DCF!$H$8/INDEX(DCF!$C$8:$H$8,7-COUNT(DCF!$C$8:$H$8)))^(1/(COUNT(DCF!$C$8:$H$8)-1))-1,"n.a.")', 'pct2', 'Up to five years. It needs four years of sales.')
            step(62, 'Past growth, met halfway by the economy', f"=IF(ISNUMBER(C61),MAX(C60,(MIN({A['cap']},C61)+{A['economy']})/2),\"n.a.\")", 'pct2', 'Used when there is no usable forecast.')
            f0 = f"=IF(AND(ISNUMBER({t['revenue',0,'before']}),ISNUMBER({t['revenue',0,'average']})),IF(AND(ABS({t['revenue',0,'before']}/DCF!$H$8-1)<0.25,{t['revenue',0,'end']}-DCF!$H$6<370),1,0),0)" if has(0) else 0
            step(63, 'Are the forecasts on the same basis? (1 yes, 0 no)', f0, 'whole', 'Yahoo’s last year must be within 25% of the filed sales.')
            step(64, 'Forecast growth, year 1', f"=IFERROR({t['revenue',0,'average']}/{t['revenue',0,'before']}-1,{NA})" if has(0) else 'n.a.', 'pct2', 'Average of analysts, from Yahoo.')
            step(65, 'Forecast growth, year 2', f"=IFERROR({t['revenue',1,'average']}/{t['revenue',1,'before']}-1,{NA})" if has(1) else 'n.a.', 'pct2', 'Average of analysts, from Yahoo.')
            p.put(66, 2, 'Was a deal announced after the accounts? (1 yes, 0 no)', 'under'); p.put(66, 3, int(bool(deal)), 'source', 'whole', 'under'); p.put(66, 6, words(f"{deal['date']}: {deal['text']}" if deal else 'None found in NSE’s announcements.'), 'note', 'under')
            leap = lambda r: f"AND(C63=1,C66=1,ISNUMBER(C61),ISNUMBER({r}),IF(AND(ISNUMBER({r}),ISNUMBER(C61)),{r}>MAX({A['cap']},C61+{A['leap']}),FALSE))"
            step(67, 'Forecasts dropped from year (0 none)', f"=IF({leap('C64')},1,IF({leap('C65')},2,0))", 'whole', 'A leap after a deal is probably sales being bought, whose cost is not in the accounts.')
            step(68, 'Growth, year 1', '=IF(AND(C63=1,ISNUMBER(C64),C67<>1),C64,C62)', 'pct2', 'Forecast if usable, otherwise the past met halfway.')
            step(69, 'Growth, year 2', '=IF(AND(C63=1,ISNUMBER(C65),C67=0),C65,IF(C67>0,C62,C68))', 'pct2', '')
            step(70, 'Growth, year 3', f"=IF(NOT(ISNUMBER(C62)),MAX(C60,MIN({A['cap']},C69)),IF(AND(C63=1,C67=0),MAX(C60,MIN({A['cap']},(C69+C61)/2)),C62))", 'pct2', 'Midway between year 2 and the past when forecasts are used.')
            b = (self.d['dcf']['years'][0].get('bridge') or {}); eq = self.d['dcf']['years'][0].get('equity')
            p.put(71, 2, 'Capital used by the business (₹ crore)', 'under')
            total = eq+self.owed()-b['cash']-b['current']-b['noncurrent']-b['associates'] if eq is not None and self.owed() is not None and b else None
            p.figure(71, 3, total, 1, 'cr', 'under', 'right'); p.put(71, 6, 'Equity and debt less cash and investments, at the last year end.', 'note', 'under')
            step(72, 'Return on it, after tax', f"=IF(ISNUMBER(C71),IF(C71>0,DCF!$H$13*(1-{A['tax']})/C71,{NA}),{NA})", 'pct2', 'Operating profit after tax over that capital.')
            step(73, 'Return on new investment', f"=IF(ISNUMBER(C72),MAX({A['wacc']},MIN({A['wacc']}+{A['edge']},C72)),{A['wacc']}+IF(ISNUMBER(C71),IF(AND(C71<=0,DCF!$H$13>0),{A['edge']},0),0))", 'pct2', 'Kept between the cost of capital and the limit above it.')
        for (r, c), x in list(p.styles.items()):
            if c == 6 and r > 5:
                p.style(r, 6, dict(indent=1)); v = p.cells.get((r, 6))
                if isinstance(v, str) and len(v) > 150 and x.get('italic'): p.style(r, 6, 'wrap', dict(valign='vcenter')); p.rows[r] = 27
        p.freeze = (4, 0)

    def owed(self):
        d = self.debt
        return None if not d else d['loans']+(d['lease'] or 0)

    # ---- Cost of capital ----
    def wacc(self, sheet):
        A, a, p = self.A, self.a, sheet('WACC', 'Cost of capital' if not self.lender else 'Cost of equity', '₹ crore unless stated · red boxes are yours to change', [2, 36, 15, 15, 15, 3, 44, 12, 12, 16, 14, 16])
        edit = lambda k: self.pick('edits', k)
        p.band(5, 2, 5, 'Cost of equity' if self.lender else 'Cost of capital')
        if not self.lender: p.heads(6, 2, ['Capital structure', 'Model’s figure', 'Your change', 'In use'])
        def row(r, text, default, key, look):
            p.put(r, 2, text, 'under'); p.put(r, 3, default, look, 'under', 'right'); p.style(r, 4, 'change', look)
            if edit(key) is not None: p.put(r, 4, edit(key))
            p.put(r, 5, f'=IF(D{r}="",C{r},D{r})', look, 'use', 'right')
        def plain(r, text, f, look, *more): p.put(r, 2, text, 'under', *more); p.style(r, 3, 'under', *more); p.style(r, 4, 'under', *more); p.put(r, 5, f, look, 'under', 'right', *more)
        cap, debt = a['marketCap'], self.owed()
        if not self.lender:
            p.put(7, 2, 'Debt and leases, last year end', 'under'); p.figure(7, 5, debt, 1, 'cr', 'under', 'right'); p.style(7, 3, 'under'); p.style(7, 4, 'under')
            plain(8, 'Market value of the shares', '='+cap, 'cr'); row(9, 'Debt, share of the total', f'=IFERROR(E7/(E7+E8),{NA})', 'share', 'pct'); plain(10, 'Shares, share of the total', f'=IFERROR(1-E9,{NA})', 'pct'); plain(11, 'Debt to equity', f'=IFERROR(E9/E10,{NA})', 'pct')
        else: p.put(7, 2, 'Debt is raw material for a lender, so only the cost of equity is used.', 'note')
        p.heads(13, 2, ['Interest rate' if self.lender else 'Cost of debt', 'Model’s figure', 'Your change', 'In use']); row(14, '10-year government bond', '='+a['bond'], 'bond', 'pct2')
        if not self.lender:
            p.put(15, 2, 'Interest cover, last year', 'under'); p.figure(15, 5, (self.debt or {}).get('cover'), 0, 'x', 'under', 'right'); p.style(15, 3, 'under'); p.style(15, 4, 'under')
            table = 'cover' in a
            plain(16, 'Rating that cover would earn', f"=IFERROR(INDEX({a['grade']},MATCH(E15,{a['cover']},1)),{NA})" if table else 'n.a.', 'right'); row(17, 'Lending margin for that rating', f"=IFERROR(INDEX({a['margin']},MATCH(E15,{a['cover']},1)),{NA})" if table else 'n.a.', 'margin', 'pct2')
            plain(18, 'Cost of debt before tax', f'=IFERROR(E14+E17,{NA})', 'pct2')
        if not self.lender:
            p.put(19, 2, 'Tax rate', 'under'); p.put(19, 3, .25168, 'change', 'pct2', 'right'); p.style(19, 4, 'change', 'pct2'); p.put(19, 5, '=IF(D19="",C19,D19)', 'pct2', 'use', 'right')
            if edit('tax') is not None: p.put(19, 4, edit('tax'))
            plain(20, 'Cost of debt after tax', f'=IFERROR(E18*(1-E19),{NA})', 'pct2', 'out')
        p.heads(22, 2, ['Cost of equity', 'Model’s figure', 'Your change', 'In use']); row(23, 'Less: India default spread', '='+a['spread'], 'spread', 'pct2'); plain(24, 'Risk-free rate', f'=IFERROR(E14-E23,{NA})', 'pct2', 'bold')
        row(25, 'Beta', '=INDEX($H$25:$H$31,$K$33)', 'beta', 'n2'); row(26, 'Equity risk premium for India', '='+a['erp'], 'erp', 'pct2'); plain(27, 'Cost of equity', f'=IFERROR(E24+E25*E26,{NA})', 'pct2', 'out')
        if not self.lender: plain(29, 'Cost of capital (WACC)', f'=IFERROR(IF(E9=0,E27,E27*E10+E20*E9),{NA})', 'pct2', 'out')
        p.put(31, 2, 'Bond yield: RBI. Default spread, risk premium and margins: Aswath Damodaran.', 'note')
        if not self.lender: p.put(32, 2, 'Tax: 22% for companies, plus 10% surcharge and 4% cess.', 'note')

        # Peers' betas
        p.band(5, 7, 11, 'Betas of peers, measured on NSE prices'); p.heads(6, 7, ['Company', 'Beta', 'Months', 'Debt to equity', 'Beta used' if self.lender else 'Without debt'])
        rows = self.peers[1:13]
        for i, x in enumerate(rows):
            r = 7+i; p.put(r, 7, '='+x['name'], 'under'); p.put(r, 8, '='+x['beta'], 'n2', 'under', 'right'); p.put(r, 9, '='+x['months'], 'whole', 'under', 'right'); p.put(r, 10, '='+x['gear'], 'pct', 'under', 'right')
            p.put(r, 11, f"=IF(AND(ISNUMBER(H{r}),ISNUMBER(I{r})),IF(I{r}>=36,{f'H{r}' if self.lender else f'IFERROR(H{r}/(1+J{r}*(1-$E$19)),{NA})'},{NA}),{NA})", 'n2', 'under', 'right')
        p.put(19, 7, 'Middle of the peers with 36 months or more', 'bold', 'out')
        for c in (8, 9, 10): p.style(19, c, 'out')
        p.put(19, 11, f'=IF(COUNT(K7:K18)>0,MEDIAN(K7:K18),{NA})', 'n2', 'out', 'right')
        p.band(23, 7, 12, 'Which beta'); p.heads(24, 7, ['Reading', 'Beta', 'Reliable', 'Averaged', 'Counted', 'Cost of equity'])
        lever = lambda x: x if self.lender else f'{x}*(1+$E$11*(1-$E$19))'
        area, months = lambda place: self.trades.get((self.own, place)), 'months' in a
        # The seven readings, in the order of the list on the page.
        put = [('Average of the readings marked below', '=IFERROR(AVERAGE(K26:K31),"n.a.")', '=IF(COUNT(K26:K31)>=2,1,0)'),
            ('This company, 5 years of months', f"=IFERROR(SLOPE({a['moved']},{a['index']}),{NA})" if months else 'n.a.', f"=IF(COUNT({a['moved']})>=36,1,0)" if months else 0),
            ('This company, moved a third of the way to 1', f'=IFERROR(H26*2/3+1/3,{NA})', 0),
            ('Peers, with this company’s debt', f"=IF(COUNT(K7:K18)>={A['least']},IFERROR({lever('K19')},{NA}),{NA})", f"=IF(COUNT(K7:K18)>={A['least']},1,0)")]
        for place, text in (('India', 'Industry, India'), ('Emerging', 'Industry, emerging markets'), ('Global', 'Industry, world')):
            x = None if self.lender else area(place)
            put.append((text, f"=IFERROR({lever(x['Unlevered beta'])},{NA})" if x else 'n.a.', (f"=IF(ISNUMBER(H{29}),IF({x['firms']}>={A['firms']},1,0),0)" if place == 'India' else 1 if place == 'Global' else 0) if x else 0))
        for i, (text, f, good) in enumerate(put):
            r = 25+i; p.put(r, 7, text, 'under', *(['bold'] if not i else [])); p.put(r, 8, f, 'n2', 'under', 'right', *(['bold'] if not i else [])); p.put(r, 9, good, 'whole', 'under', 'right')
            inn = {1: '=I26', 3: '=I28', 4: '=I29', 6: '=IF(AND(I29=0,I31=1),1,0)'}.get(i, 0)
            p.put(r, 10, '' if not i else inn, 'whole', 'under', 'right'); p.put(r, 11, '' if not i else f'=IF(AND(J{r}=1,ISNUMBER(H{r})),H{r},"")', 'n2', 'under', 'right'); p.put(r, 12, f'=IFERROR($E$24+H{r}*$E$26,{NA})', 'pct2', 'under', 'right')
        order = ['average', 'own', 'blume', 'peers', 'India', 'Emerging', 'Global']; chosen = self.picks.get('betaPick')
        p.put(33, 7, 'Reading to use, 1 to 7 from the top. Empty: the average, or the first reliable one', 'wrap'); p.rows[33] = 28; p.style(33, 8, 'change', 'whole'); p.put(33, 10, 'In use', 'right'); p.choice(33, 8, [1, 2, 3, 4, 5, 6, 7], '1 is the average. 2 is this company. Clear it to go back.')
        if chosen in order: p.put(33, 8, order.index(chosen)+1)
        p.put(33, 11, '=IF(H33="",IFERROR(MATCH(1,I25:I31,0),2),H33)', 'whole', 'use', 'right')
        if months:
            p.put(35, 7, 'How well the Nifty explains its moves (R²)', 'under'); p.put(35, 8, f"=RSQ({a['moved']},{a['index']})", 'pct', 'under'); p.put(36, 7, 'Its own beta is most likely between', 'under')
            err = f"STEYX({a['moved']},{a['index']})/SQRT(DEVSQ({a['index']}))"; p.put(36, 8, f'=H26-{err}', 'n2', 'under'); p.put(36, 9, f'=H26+{err}', 'n2', 'under')
            p.chart(38, 7, 'scatter', [dict(name='One month', categories='='+a['index'], values='='+a['moved'], marker=dict(type='circle', size=6, fill=dict(color=ORANGE), border=dict(color='#FFFFFF')), trendline=dict(type='linear', name='Beta', line=dict(color=INK, width=2)))], 'Beta: the share against the Nifty 50, month by month', (640, 330), x=dict(name='Nifty 50 moved', num_format='0%', label_position='low', major_gridlines=dict(visible=False)), y=dict(name='Share moved', num_format='0%', label_position='low'))
        p.chart(38, 2, 'bar', [dict(name='Beta', categories=f"={p.span(25,7,31,7)}", values=f"={p.span(25,8,31,8)}", data_labels=dict(value=True, num_format='0.00;-0.00;', font=dict(name='Arial', size=8)), gap=60)], 'Beta by source', (560, 330), legend=False, y=dict(reverse=True), x=dict(num_format='0.0', major_gridlines=dict(visible=False)))
        p.freeze = (4, 0)

    # ---- DCF ----
    def dcf(self, sheet):
        A, d, first = self.A, self.d['dcf'], 9
        p = sheet('DCF', 'Discounted cash flow analysis', f"₹ crore, except per share · {d.get('basis') or ''} accounts · A = as filed, E = estimate", [2, 38]+[12.5]*PAST+[12.5]*AHEAD)
        p.folded = {c: dict(level=1, hidden=self.pick('plan', 'years') not in (15, 20)) for c in range(first+10, first+AHEAD)}
        p.band(5, 3, 2+PAST, 'As filed'); p.band(5, first, first+AHEAD-1, 'Projection'); p.style(5, 2, 'head'); p.put(5, 2, 'Free cash flow')
        ys = d['years'][:PAST][::-1]; ys = [None]*(PAST-len(ys))+ys
        labels = {6: 'Year to', 7: 'Year', 8: 'Sales', 9: 'growth', 10: 'EBITDA', 11: 'margin', 12: 'Less: depreciation', 13: 'EBIT (operating profit)', 14: 'margin', 15: 'Less: tax on it', 16: 'Operating profit after tax', 17: 'Plus: depreciation', 18: 'Less: capital spending and leases', 19: 'Less: increase in working capital', 20: 'Free cash flow', 21: 'Years to discount', 22: 'Discount factor', 23: 'Present value of free cash flow',
            26: 'Behind the figures', 27: 'Capital spending, share of sales', 28: 'Lease payments, share of sales', 29: 'Depreciation, share of sales', 30: 'Working capital', 31: 'Working capital, share of sales', 32: 'Filed cash flow less spending and leases'}
        strong = {8, 10, 13, 16, 20}
        for r, t in labels.items():
            looks = ['italic', 'indent'] if r in (9, 11, 14) else ['bold'] if r in strong else []
            if r == 26: p.band(r, 2, first+AHEAD-1, t, 'sub'); continue
            p.put(r, 2, t, *looks, *(['out'] if r == 23 else []))
        W = '$H$51'
        for i, y in enumerate(ys):
            c, C = 3+i, letters(3+i); B = letters(2+i) if i and ys[i-1] else None
            if not y:
                for r in (*range(6, 21), *range(27, 33)): p.put(r, c, '', 'faint')
                continue
            p.put(6, c, when(y['end']), 'sub', 'year'); p.style(7, c, 'faint')
            p.figure(8, c, y.get('revenue'), 1, 'cr', 'bold'); p.put(9, c, f'=IFERROR({C}8/{B}8-1,{NA})' if B else 'n.a.', 'pct', 'italic', 'right')
            p.put(10, c, f'=IFERROR({C}13+{C}12,{NA})', 'cr', 'bold', 'right'); p.put(11, c, f'=IFERROR({C}10/{C}8,{NA})', 'pct', 'italic', 'right'); p.figure(12, c, y.get('depreciation'), 1, 'cr'); p.figure(13, c, y.get('ebit'), 1, 'cr', 'sum'); p.put(14, c, f'=IFERROR({C}13/{C}8,"")', 'pct', 'italic', 'right')
            p.put(15, c, f"=IFERROR(-MAX(0,{C}13)*{A['tax']},{NA})", 'cr', 'right'); p.put(16, c, f'=IFERROR({C}13+{C}15,{NA})', 'cr', 'sum', 'right'); p.put(17, c, f'={C}12', 'cr', 'right')
            capex, lease = y.get('capex'), y.get('leases')
            spend = capex+(lease or 0) if capex is not None else None
            p.figure(18, c, -spend if spend is not None else None, 1, 'cr'); p.figure(30, c, y.get('working'), 1, 'cr'); p.put(19, c, f'=IFERROR({B}30-{C}30,{NA})' if B and y.get('working') is not None and (ys[i-1] or {}).get('working') is not None else 'n.a.', 'cr', 'right')
            p.put(20, c, f'=IF(AND(ISNUMBER({C}16),ISNUMBER({C}17),ISNUMBER({C}18),ISNUMBER({C}19)),SUM({C}16:{C}19),{NA})', 'cr', 'sum', 'right')
            share = lambda r, v: p.put(r, c, f'=({v.formula})/{C}8' if isinstance(v, Cell) else v/CRORE/float(y['revenue'])*CRORE if v is not None and y.get('revenue') else '', 'pct', 'right')
            share(27, capex); share(28, lease); share(29, y.get('depreciation')); p.put(31, c, f'={C}30/{C}8' if y.get('working') is not None else '', 'pct', 'right')
            op = y.get('operating'); p.figure(32, c, op-capex-(lease or 0) if op is not None and capex is not None else None, 1, 'cr')
        for i in range(AHEAD):
            c = first+i; C, B, g = letters(c), letters(c-1), f'{letters(c)}$7>{A["years"]}'
            q = lambda f: f'=IF({g},"",{f})'
            p.put(7, c, i+1, 'whole', 'faint', 'right'); base = when(d['years'][0]['end']); p.put(6, c, date(base.year+i+1, base.month, min(base.day, 28 if base.month == 2 else base.day)), 'sub', 'ahead')
            grow = [f"{A['g1']}+{A['more']}+$M$62", f"{A['g2']}+{A['more']}+$M$62"]
            third = f"({A['g3']}+{A['more']}+$M$62)"
            p.put(9, c, q(grow[i] if i < 2 else f"{third}+(($H$52)-{third})*({C}$7-3)/({A['years']}-3)"), 'pct', 'italic'); p.put(8, c, q(f'{B}8*(1+{C}9)'), 'cr', 'bold')
            p.put(14, c, q(f"$H$14+({A['margin']}*{A['times']}*(1+$M$63)-$H$14)*MIN({C}$7,{A['settle']})/{A['settle']}"), 'pct', 'italic'); p.put(13, c, q(f'{C}8*{C}14'), 'cr', 'sum'); p.put(12, c, q(f"{C}8*{A['depreciation']}"), 'cr'); p.put(10, c, q(f'{C}13+{C}12'), 'cr', 'bold'); p.put(11, c, q(f'{C}10/{C}8'), 'pct', 'italic')
            p.put(15, c, q(f"-MAX(0,{C}13)*{A['tax']}"), 'cr'); p.put(16, c, q(f'{C}13+{C}15'), 'cr', 'sum'); p.put(17, c, q(f'{C}12'), 'cr')
            p.put(27, c, q(f"{A['capex']}+($H$53-{A['capex']})*({C}$7-1)/({A['years']}-1)"), 'pct'); p.put(18, c, q(f'-{C}8*{C}27'), 'cr'); p.put(19, c, q(f"-{A['working']}*({C}8-{B}8)"), 'cr'); p.put(20, c, q(f'SUM({C}16:{C}19)'), 'cr', 'sum')
            p.put(21, c, q('(1-$H$54)/2' if not i else f'{C}$7-0.5-$H$54'), 'n2'); p.put(22, c, q(f'(1+{W})^-{C}21'), 'n3'); p.put(23, c, q(f'{C}20*{C}22'+('*(1-$H$54)' if not i else '')), 'cr', 'out'); p.put(29, c, q(A['depreciation']), 'pct'); p.put(31, c, q(A['working']), 'pct')
        for c in range(3, first): p.style(23, c, 'out')
        for r in range(5, 24): p.style(r, first, dict(left=4))
        cols = lambda r, n=AHEAD: p.span(r, first, r, first+n-1)
        row = lambda r: cols(r).replace('DCF!', '')

        # Enterprise value, then what belongs to shareholders
        p.band(34, 2, 3, 'Enterprise value'); L = f"{A['years']}"
        ev = [('Free cash flow, years projected', f'=SUM({row(23)})', 'cr'), ('Last year’s profit after tax, one year on', f'=INDEX({row(16)},{L})*(1+$H$52)', 'cr'), ('Share of it reinvested', f"=$H$52/{A['roic']}", 'pct'), ('Value at the end', f'=C36*(1-C37)/({W}-$H$52)', 'cr'), ('Discount factor', f'=INDEX({row(22)},{L})', 'n3'), ('Value at the end, today', '=C38*C39', 'cr'), ('share of the total', '=C40/C42', 'pct'), ('Enterprise value', '=C35+C40', 'cr')]
        for i, (t, f, look) in enumerate(ev): r = 35+i; end = i == 7; p.put(r, 2, t, *(['out'] if end else ['italic', 'indent'] if i == 6 else ['under'])); p.put(r, 3, f, look, *(['out'] if end else ['under']))
        p.band(34, 5, 8, 'Equity value and value per share'); held = d.get('held') or dict(d['years'][0]['bridge'], end=d['base'])
        if d.get('held'): lease = held.get('lease'); lease = lease if lease is not None else (self.debt or {}).get('lease'); owe = held['loans']+(lease or 0)
        else: owe = self.owed()
        def line(r, text, v=None, f=None, look='cr', p_=1, *more):
            for c in (5, 6, 7): p.style(r, c, *(more or ['under']))
            p.put(r, 5, text)
            if f: p.put(r, 8, f, look, *(more or ['under']))
            else: p.figure(r, 8, v, p_, look, *(more or ['under']))
        line(35, 'Enterprise value', f='=C42'); line(36, 'Plus: cash and bank balances', held['cash']); line(37, 'Plus: investments', held['current']+held['noncurrent']+held['associates']); line(38, 'Less: debt and leases', -owe); line(39, 'Less: outside shareholders of subsidiaries', -held['minority'])
        line(40, f"Equity value on {when(held['end']).strftime('%d %b %Y')}", None, '=SUM(H35:H39)', 'cr', 1, 'sum')
        raised = d.get('raised') or []; base = when(held['end'])
        line(41, 'Plus: cash from shares sold since', None if raised else 0, '='+'+'.join(f"{float(x['cash'])/CRORE!r}/(1+{A['ke']})^({(when(x['date'])-base).days}/365)" for x in raised) if raised else None)
        line(42, 'Shares, with options (crore)', d['shares']['count']*d['shares']['dilution'], None, 'cr2'); line(43, 'Value per share on that date', None, '=(H40+H41)/H42', 'rs', 0, 'bold')
        line(44, 'Days to the price date', (when(self.end)-base).days, None, 'whole', 0)
        line(45, 'Rolled forward at the cost of equity', None, f"=H43*(1+{A['ke']})^(H44/365)", 'rs'); line(46, 'Less: dividends paid since', -d['paid'] if d['paid'] else 0, None, 'rs', 0)
        line(48, 'DCF value per share', None, '=H45+H46', 'rs', 0, 'out'); line(49, 'Against the share price', None, f"=H48/{A['price']}-1", 'move', 0, 'bold')
        p.band(34, 11, 14, 'Sense checks'); checks = [('Cost of capital', f'={W}', 'pct2'), ('Long-run growth', '=$H$52', 'pct2'), ('Return on new investment', '='+A['roic'], 'pct2'), ('Sales growth a year, 10 years', '=(R8/H8)^(1/10)-1', 'pct'), ('EV / EBITDA, last year', '=C42/H10', 'x'), ('EV / EBITDA at the end', f'=C38*SQRT(1+{W})/INDEX({row(10)},{L})', 'x'), ('EV / sales, last year', '=C42/H8', 'x'), ('Extra growth a year the price needs', '=H86', 'move')]
        for i, (t, f, look) in enumerate(checks):
            for c in (11, 12, 13): p.style(35+i, c, 'under')
            p.put(35+i, 11, t); p.put(35+i, 14, f, look, 'under', 'right')
        p.band(50, 5, 8, 'Used in the projection')
        gone = f"{(when(d['held']['end'])-when(d['base'])).days}/365" if d.get('held') else '0'
        for r, t, f, look in ((51, 'Cost of capital, with scenario and test', f"={A['wacc']}+{A['dearer']}+$M$60", 'pct2'), (52, 'Long-run growth, with test', f"={A['g']}+$M$61", 'pct2'), (53, 'Capital spending in the last year', f"={A['depreciation']}+({A['margin']}*{A['times']}*(1+$M$63)-MAX(0,{A['margin']}*{A['times']}*(1+$M$63))*{A['tax']})*$H$52/{A['roic']}-{A['working']}*$H$52/(1+$H$52)", 'pct2'), (54, 'Part of year 1 already in the balance sheet', '='+gone, 'pct')): line(r, t, None, f, look)

        # What if: four switches that the data tables move
        p.band(57, 2, 8, 'What if the rates are different?   ₹ a share'); p.band(57, 11, 13, 'Test switches'); p.put(58, 11, 'Leave at zero. The tables use them.', 'note')
        for r, t, look in ((60, 'Added to cost of capital', 'move'), (61, 'Added to long-run growth', 'move'), (62, 'Added to growth, years 1 to 3', 'move'), (63, 'Margin changed by', 'move')): p.put(r, 11, t, 'under'); p.style(r, 12, 'under'); p.put(r, 13, 0, 'change', look)
        def grid(top, title, across, down, level, side, row_input, col_input):
            p.put(top, 4, title, 'bold'); p.put(top+1, 2, side, 'bold'); p.put(top+1, 3, '=H48', 'out', dict(num_format='"₹ / share"'), 'mid')
            for i, v in enumerate(across): p.put(top+1, 4+i, v, 'axis', 'move', 'mid')
            for i, v in enumerate(down):
                p.put(top+2+i, 3, v, 'axis', 'move', 'mid'); p.put(top+2+i, 2, level(i, top+2+i), 'pct', 'faint', 'right')
                for j in range(5): p.style(top+2+i, 4+j, 'rs0', 'mid', *(['core'] if i in (1, 2, 3) and j in (1, 2, 3) else []), *(['out'] if i == j == 2 else []))
            p.table(top+2, 4, 5, 5, (top+1, 3), row_input, col_input)
        grid(58, 'Added to long-run growth  →', (-.01, -.005, 0, .005, .01), (-.02, -.01, 0, .01, .02), lambda i, r: f"={A['wacc']}+{A['dearer']}+C{r}", 'Cost of capital, and the change  ↓', (61, 13), (60, 13))
        p.band(66, 2, 8, 'What if the business does better or worse?   ₹ a share')
        grid(67, 'Operating margin changed by  →', (-.2, -.1, 0, .1, .2), (-.04, -.02, 0, .02, .04), lambda i, r: f"={A['g1']}+{A['more']}+C{r}", 'Growth in year 1, and the change  ↓', (63, 13), (62, 13))
        p.put(75, 2, 'Range used on the Summary: the middle nine cells of both tables', 'note'); p.put(75, 7, '=MIN(E61:G63,E70:G72)', 'rs0', 'bold'); p.put(75, 8, '=MAX(E61:G63,E70:G72)', 'rs0', 'bold')
        A.update(dcf='DCF!$H$48', dcf_low='DCF!$G$75', dcf_high='DCF!$H$75')
        p.band(78, 2, 4, 'What growth does the price assume?'); p.heads(79, 2, ['Change to growth, years 1 to 3', 'Change', 'Value (₹)']); p.put(80, 2, 'Now', 'faint'); p.put(80, 4, '=H48', 'rs0', 'right'); p.style(80, 3, 'faint')
        p.put(79, 5, 'Price (₹)', 'sub', 'right'); steps = [round(-.2+.025*i, 4) for i in range(21)]
        for i, v in enumerate(steps): r = 81+i; p.put(r, 2, f"={A['g1']}+{A['more']}+C{r}", 'pct', 'faint', 'right'); p.put(r, 3, v, 'axis', 'move', 'right'); p.style(r, 4, 'rs0', 'right'); p.put(r, 5, '='+A['price'], 'rs0', 'faint')
        p.table(81, 4, 21, 1, None, None, (62, 13)); p.band(84, 7, 8, 'The price needs')
        p.put(85, 7, 'Row found', 'faint'); p.put(85, 8, f"=IF(OR(D81>{A['price']},D101<{A['price']}),{NA},MATCH({A['price']},D81:D101,1))", 'whole', 'right', 'faint'); p.put(86, 7, 'Extra growth', 'bold'); p.put(86, 8, f"=IFERROR(INDEX(C81:C101,H85)+IF(H85<21,({A['price']}-INDEX(D81:D101,H85))/(INDEX(D81:D101,H85+1)-INDEX(D81:D101,H85))*0.025,0),{NA})", 'move', 'out', 'right')
        p.put(87, 7, 'a year in years 1 to 3, on top of the assumptions', 'note'); p.put(88, 7, 'n.a. means no rate from −20 to +30 points does', 'note')

        p.band(104, 2, 14, 'Charts'); ten = lambda r: '='+cols(r, 10)
        both = lambda r: '='+p.span(r, 3+PAST-len(d['years'][:PAST]), r, first+9)
        p.chart(106, 2, 'column', [dict(name='Sales', categories=both(6), values=both(8), gap=60)], 'Sales and operating margin, filed and projected', (650, 320), line=[dict(name='Operating margin', categories=both(6), values=both(14), y2_axis=True, colour=INK, marker=dict(type='circle', size=5, fill=dict(color=INK), border=dict(color='#FFFFFF')))], x=dict(num_format='mmm-yy', text_axis=True), y=dict(num_format='#,##0'), y2=dict(num_format='0%'))
        p.chart(106, 2, 'column', [dict(name='Free cash flow', categories=ten(6), values=ten(20), gap=60, colour='#FFB27D'), dict(name='Worth today', categories=ten(6), values=ten(23), colour=ORANGE)], 'Free cash flow and what it is worth today', (650, 320), shift=665, x=dict(num_format='mmm-yy', text_axis=True), y=dict(num_format='#,##0'))
        p.chart(123, 2, 'line', [dict(name='DCF value', categories=f'={p.span(81,3,101,3)}', values=f'={p.span(81,4,101,4)}', colour=ORANGE), dict(name='Share price', categories=f'={p.span(81,3,101,3)}', values=f'={p.span(81,5,101,5)}', colour=TEAL, dash='dash')], 'How the value moves with sales growth', (650, 320), x=dict(name='Points added to growth in years 1 to 3', num_format='+0%;-0%;0%', interval_unit=2), y=dict(num_format='#,##0'))
        # Bridge from enterprise value to equity, in crore
        p.put(140, 2, 'Behind the bridge chart', 'note'); p.heads(141, 2, ['Step', 'Hidden', 'Total', 'Adds', 'Takes away'])
        for i, (t, cell) in enumerate((('Cash flows', 'C35'), ('Value at the end', 'C40'), ('Cash and investments', 'H36+H37+H41'), ('Debt', 'H38'), ('Outside owners', 'H39'))):
            r = 142+i; p.put(r, 2, t, 'faint'); p.put(r, 7, f'={cell}'+(f'+G{r-1}' if i else ''), 'cr', 'faint'); p.put(r, 3, f'=MAX(0,MIN(G{r},{"0" if not i else f"G{r-1}"}))', 'cr', 'faint'); p.put(r, 4, 0, 'cr', 'faint'); p.put(r, 5, f'=MAX(0,{cell})', 'cr', 'faint'); p.put(r, 6, f'=MAX(0,-({cell}))', 'cr', 'faint')
        p.put(141, 7, 'Running total', 'sub', 'right'); p.put(147, 2, 'Equity value', 'faint'); p.put(147, 3, 0, 'cr', 'faint'); p.put(147, 4, '=MAX(0,G146)', 'cr', 'faint'); p.put(147, 5, 0, 'cr', 'faint'); p.put(147, 6, 0, 'cr', 'faint')
        bar = lambda c, n, col: dict(name=n, categories=f'={p.span(142,2,147,2)}', values=f'={p.span(142,c,147,c)}', colour=col, gap=45)
        p.chart(123, 2, 'column', [bar(3, 'Hidden', None), bar(4, 'Total', INK), bar(5, 'Adds', ORANGE), bar(6, 'Takes away', '#A6A6A6')], 'From cash flows to equity value, ₹ crore', (650, 320), shift=665, sub='stacked', hide=[0], y=dict(num_format='#,##0'))
        p.freeze = (7, 2)

    # ---- Residual income ----
    def residual(self, sheet):
        A, d, p = self.A, self.d['residual'], sheet('Residual_Income', 'Residual income valuation', '₹ a share, unless stated · book value plus the profit earned above what owners require', [2, 40]+[13]*4+[3, 13]+[13]*10)
        ys = d['years'][:4]; n = len(ys)
        p.band(5, 2, 6, f"The past · {d['source']} · ₹ crore")
        for i, t in enumerate(('Year to', 'Profit for owners', 'Book value at the start', 'Return on it', 'Book value moved by share issues and other gains', 'Counted in the past return? (1 yes)', 'Dividends paid', 'Share of profit paid')): p.put(6+i, 2, t, *(['sub'] if not i else ['under']))
        for i, y in enumerate(ys):
            c = 6-i; C = letters(c); start = d['years'][i+1] if i+1 < len(d['years']) else None
            ok = y.get('roe') is not None and y['roe'] != 0 and not d['moved'] and not (y.get('other') is not None and start and abs(y['other']) > .2*start['equity'])
            p.put(6, c, when(y['end']), 'sub', 'year'); p.figure(7, c, y.get('profit'), 1, 'cr', 'under'); p.figure(8, c, start['equity'] if start else None, 1, 'cr', 'under'); p.put(9, c, f'=IFERROR({C}7/{C}8,{NA})' if y.get('roe') is not None else 'n.a.', 'pct', 'under', 'right'); p.figure(10, c, y.get('other'), 1, 'cr', 'under')
            p.put(11, c, 0 if not ok and (d['moved'] or y.get('roe') is None) else f'=IF(ISNUMBER({C}9),IF({C}9=0,0,IF(ISNUMBER({C}10),IF(ABS({C}10)>0.2*{C}8,0,1),1)),0)', 'whole', 'under')
            p.figure(12, c, y.get('dividends'), 1, 'cr', 'under'); p.put(13, c, f'=IF(AND(ISNUMBER({C}7),ISNUMBER({C}12)),IF({C}7>0,{C}12/{C}7,""),"")' if i < 3 else '', 'pct', 'under', 'right')
        for c in range(3, 7-n):
            for r in range(6, 14): p.style(r, c, 'under')
        told = d['told']
        p.band(16, 2, 8, 'How the starting figures are worked out')
        def step(r, text, f, look, note=''):
            p.put(r, 2, text, 'under'); [p.style(r, c, 'under') for c in range(3, 8)]; p.put(r, 3, note, 'note', 'under')
            if isinstance(f, tuple): p.figure(r, 8, f[0], f[1], look, 'under', 'right')
            else: p.put(r, 8, f, look, 'under', 'right')
        step(17, 'Book value per share now', (d['book'], 0), 'rs', 'From the newest year end, or Yahoo when its statements follow other rules' if d['moved'] else 'Equity of the owners over all shares, with options')
        step(18, 'Forecast earnings per share, year 1', (told[0]['average'] if told else None, 0), 'rs', f"{told[0].get('analysts') or 'Some'} analysts, Yahoo" if told else 'None found'); step(19, 'Forecast earnings per share, year 2', (told[1]['average'] if len(told) > 1 else None, 0), 'rs', f"{told[1].get('analysts') or 'Some'} analysts, Yahoo" if len(told) > 1 else 'None found')
        step(20, 'Dividends over the last 12 months', (d['recent'], 0), 'rs'); step(21, 'Earnings per share over the last 12 months', (d['trailing'], 0), 'rs')
        pay = [y for y in ys[:3] if y.get('profit') is not None and y['profit'] > 0 and y.get('dividends') is not None]
        step(22, 'Share of profit paid as dividends', '=MAX(0,MIN(1,AVERAGE(D13:F13)))' if pay else '=IF(H20=0,0,MIN(1,H20/H21))' if real(d['recent']) and real(d['trailing']) and (d['trailing'] > 0 or d['recent'] == 0) else 'n.a.', 'pct2', 'Average of up to three years')
        step(23, 'Its own past return on equity', f'=IF(SUM(C11:F11)>=2,SUMPRODUCT(C11:F11,C7:F7)/SUMPRODUCT(C11:F11,C8:F8),{NA})', 'pct2', 'All profit over all opening book value, in the years counted')
        step(24, 'Book value after year 1', f'=IF(AND(ISNUMBER(H18),ISNUMBER(H22)),H17+H18-MAX(0,H18)*H22,{NA})', 'rs'); step(25, 'Forecast return in year 2', f'=IF(AND(ISNUMBER(H19),ISNUMBER(H24)),IF(H24>0,H19/H24,{NA}),{NA})', 'pct2')
        trade = d['industry']; cell = (self.trades.get((trade['name'], trade['region'])) or {}).get('Return on equity') if trade else None
        step(26, 'Industry average return', '='+cell if cell else 'n.a.', 'pct2', f"{trade['name']}, {trade['region']}, Damodaran" if trade else '')
        step(27, 'Return on equity in the long run', f'=IF(COUNT(H23,H25,H26)>0,MEDIAN(H23,H25,H26),{NA})', 'pct2', 'The middle of the three returns above'); step(28, 'Earnings per share, year 1', f'=IF(ISNUMBER(H18),H18,IFERROR(H27*H17,{NA}))', 'rs', 'The forecast, or book value times the return'); step(29, 'Earnings per share, year 2', f'=IF(ISNUMBER(H19),H19,IFERROR(IF(ISNUMBER(H24),H27*H24,H27*H17*(1+H27*(1-H22))),{NA}))', 'rs', 'The forecast, or book value times the return')

        p.rows.update({q: 3 for q in (14, 30, 31, 32, 33, 34, 35)})
        p.band(37, 2, 2, 'Projection'); p.band(37, 8, 18, 'Years ahead'); [p.style(37, c, 'head') for c in range(3, 8)]
        labels = ('Year', 'Book value at the start', 'Earnings per share', 'Return on equity', 'What owners require', 'Residual income', 'Dividend per share', 'Growth of book value', 'Book value at the end', 'Discount factor', 'Worth today')
        for i, t in enumerate(labels): p.put(38+i, 2, t, *(['sub'] if not i else ['out'] if i == 10 else ['bold'] if i == 5 else ['under']))
        for c in range(3, 9): p.style(48, c, 'out'); p.style(38, c, 'sub')
        for q in range(39, 48): [p.style(q, c, 'under') for c in range(3, 9)]
        roe = f"({A['roe']}+$H$60)"
        for t in range(1, 11):
            c = 8+t; C, B = letters(c), letters(c-1)
            p.put(38, c, t, 'sub', 'whole'); p.put(39, c, '=$H$17' if t == 1 else f'={B}46', 'rs', 'under')
            p.put(40, c, '='+(A['e1'] if t == 1 else A['e2']) if t < 3 else f'={C}41*{C}39', 'rs', 'under'); p.put(41, c, f'={C}40/{C}39' if t < 3 else f"=$J$41+({roe}-$J$41)*MIN(1,({C}38-2)/({A['calm']}-2))", 'pct', 'under')
            p.put(42, c, f"={C}39*{A['ke']}", 'rs', 'under'); p.put(43, c, f'={C}40-{C}42', 'rs', 'bold')
            p.put(45, c, f"=({C}40-MAX(0,{C}40)*{A['payout']})/{C}39" if t < 3 else f"=MAX(0,MIN({A['cap']},$J$45))+({A['rg']}-MAX(0,MIN({A['cap']},$J$45)))*({C}38-2)/8", 'pct', 'under'); p.put(46, c, f'={C}39*(1+{C}45)', 'rs', 'under'); p.put(44, c, f'={C}40-({C}46-{C}39)', 'rs', 'under'); p.put(47, c, f"=(1+{A['ke']})^-{C}38", 'n3', 'under'); p.put(48, c, f'={C}43*{C}47', 'rs', 'out')
        p.band(51, 2, 3, 'Value per share'); lasts = f"IF($H$61=\"\",{A['lasts']},$H$61)"; days = (when(self.end)-when(d['base'])).days
        rows = [('Book value now', '=H17', 'rs'), ('Extra profit, years 1 to 10', '=SUM(I48:R48)', 'rs'), ('Extra profit after year 10', f"=R43*{lasts}/(1+{A['ke']}-{lasts})*R47", 'rs'), ('Value at the balance sheet date', '=SUM(C52:C54)', 'rs')]
        for i, (t, f, look) in enumerate(rows): p.put(52+i, 2, t, *(['sum'] if i == 3 else ['under'])); p.put(52+i, 3, f, look, *(['sum'] if i == 3 else ['under']))
        p.put(56, 2, 'Days to the price date', 'under'); p.put(56, 3, days, 'whole', 'source', 'under'); p.put(57, 2, 'Rolled forward at the cost of equity', 'under'); p.put(57, 3, f"=C55*(1+{A['ke']})^(C56/365)", 'rs', 'under'); p.put(58, 2, 'Less: dividends paid since', 'under'); p.figure(58, 3, -d['paid'] if d['paid'] else 0, 0, 'rs', 'under')
        p.put(60, 2, 'Residual income value per share', 'out'); p.put(60, 3, '=C57+C58', 'rs', 'out'); p.put(61, 2, 'Against the share price', 'bold'); p.put(61, 3, f"=C60/{A['price']}-1", 'move', 'bold')
        p.band(58, 5, 8, 'Test switches'); p.put(59, 5, 'Leave empty or at zero. The table uses them.', 'note'); p.put(60, 5, 'Added to the long-run return on equity', 'under'); p.put(60, 8, 0, 'change', 'move'); p.put(61, 5, 'Extra profit that lasts, instead', 'under'); p.style(61, 8, 'change', 'pct')
        p.band(64, 2, 8, 'What if returns are different, or last longer?   ₹ a share'); p.put(65, 4, 'Extra profit that lasts each year after year 10  →', 'bold'); p.put(66, 2, 'Return on equity in the long run, and the change  ↓', 'bold'); p.put(66, 3, '=C60', 'out', dict(num_format='"₹ / share"'), 'mid')
        # The narrow spacer column is skipped, so this table has four columns.
        for j, v in enumerate((0, .6, 1)): p.put(66, 4+j, v, 'axis', dict(num_format='0%'), 'mid')
        for i, v in enumerate((-.04, -.02, 0, .02, .04)):
            p.put(67+i, 3, v, 'axis', 'move', 'mid'); p.put(67+i, 2, f"={A['roe']}+C{67+i}", 'pct', 'faint', 'right')
            for j in range(3): p.style(67+i, 4+j, 'rs0', 'mid', *(['core'] if i in (1, 2, 3) else []))
        p.table(67, 4, 5, 3, (66, 3), (61, 8), (60, 8)); p.put(73, 2, 'Range used on the Summary: return 2 points lower and higher, with extra profit that stops or never fades', 'note'); p.put(74, 3, '=MIN(D68,F68,D70,F70)', 'rs0', 'bold'); p.put(74, 4, '=MAX(D68,F68,D70,F70)', 'rs0', 'bold')
        A.update(residual='Residual_Income!$C$60', residual_low='Residual_Income!$C$74', residual_high='Residual_Income!$D$74')
        w = lambda r: f'={p.span(r,9,r,18)}'
        p.chart(51, 10, 'column', [dict(name='Earnings per share', categories=w(38), values=w(40), gap=60, colour='#FFB27D'), dict(name='What owners require', categories=w(38), values=w(42), colour='#A6A6A6')], 'Earnings against what owners require, ₹ a share', (640, 300), y=dict(num_format='#,##0'), x=dict(name='Year'))
        p.chart(67, 10, 'column', [dict(name='Residual income', categories=w(38), values=w(43), gap=60)], 'Residual income and return on equity', (640, 300), line=[dict(name='Return on equity', categories=w(38), values=w(41), y2_axis=True, colour=INK)], y=dict(num_format='General'), y2=dict(num_format='0.0%'), x=dict(name='Year'))
        p.freeze = (4, 2)

    # ---- Comparables ----
    def comparables(self, sheet):
        A, a, rows, k = self.A, self.a, self.peers, len(self.peers)-1
        p = sheet('Comparables', 'Comparable companies analysis', '₹ crore, except per share · Yahoo Finance · multiples are worked out here from their parts', [2, 36, 13, 12, 12, 12]+[13]*11)
        keep = (self.picks.get('comp') or {}).get('peers') or {}; ways = (self.picks.get('comp') or {}).get('ways') or {}
        p.band(5, 2, 6, 'Which peers count'); p.band(5, 7, 10, 'Market value'); p.band(5, 11, 17, 'Multiples and returns')
        p.heads(6, 2, ['Company', 'Ticker', 'Model’s choice', 'Your change', 'Counted', 'Price (₹)', 'Market value', 'Net debt', 'Enterprise value']+['EV / EBITDA', 'P/E, 12 months', 'P/E, this year', 'P/E, next year', 'EV / sales', 'P/B', 'EBITDA margin'], left=(3,)); p.rows[6] = 30
        def row(r, x, mine):
            look = ['bold'] if mine else ['under']
            p.put(r, 2, '='+x['name'], *look); p.put(r, 3, '='+x['ticker'], *look)
            p.put(r, 7, '='+x['price'], 'cr2', 'right', *look); p.put(r, 8, '='+x['cap'], 'cr', 'right', *look); p.put(r, 9, f"=IFERROR(({x['debt']}-{x['cash']})*{x['rate']},{NA})", 'cr', 'right', *look); p.put(r, 10, f'=IFERROR(H{r}+I{r},{NA})', 'cr', 'right', *look)
            for c, key, top in ((11, 'ebitda', 'J'), (12, 'pe', 'G'), (13, 'pe1', 'G'), (14, 'pe2', 'G'), (15, 'sales', 'J'), (16, 'pb', 'G')):
                b = x[key]; below = f'{b}*{x["rate"]}' if top == 'J' else b
                p.put(r, c, f'=IFERROR(IF(AND(ISNUMBER({top}{r}),ISNUMBER({b}),{top}{r}>0,{b}>0),{top}{r}/({below}),{NA}),{NA})', 'x', 'right', *look)
            p.put(r, 17, '='+x['margin'], 'pct', 'right', *look)
        row(8, rows[0], True); [p.style(8, c, dict(bg_color=PEACH)) for c in range(2, 18)]
        for i, x in enumerate(rows[1:]):
            r = 10+i; row(r, x, False); p.put(r, 4, f"=IFERROR(IF(AND(H{r}/$H$8>=1/{A['size']},H{r}/$H$8<={A['size']}),1,0),0)", 'whole', 'under', 'right'); p.style(r, 5, 'change', 'whole'); p.choice(r, 5, [1, 0], '1 counts this peer, 0 leaves it out')
            if x['symbol'] in keep: p.put(r, 5, int(bool(keep[x['symbol']])))
            p.put(r, 6, f'=IF(E{r}="",D{r},E{r})', 'whole', 'use', 'right')
        last = 9+k; s = last+2
        p.band(s, 2, 17, 'Peers that count'); used = {}
        # Multiples of the peers that count, kept to the right so the quartiles can read them.
        for j in range(7):
            c = 20+j; p.put(6, c, f'={letters(11+j)}6', 'faint')
            for i in range(k): r = 10+i; p.put(r, c, f'=IF($F{r}=1,{letters(11+j)}{r},"")', 'x' if j < 6 else 'pct', 'faint', 'right')
            used[j] = f'{letters(c)}$10:{letters(c)}${last}'
        p.put(5, 20, 'Multiples of the peers that count', 'faint'); p.widths += [3, 3]+[11]*7
        for i, (t, f) in enumerate((('Highest', 'MAX({})'), ('Upper quarter', 'QUARTILE({},3)'), ('Middle', 'MEDIAN({})'), ('Average', 'AVERAGE({})'), ('Lower quarter', 'QUARTILE({},1)'), ('Lowest', 'MIN({})'), ('Peers with a figure', 'COUNT({})'))):
            r = s+1+i; mid = i == 2; [p.style(r, c, 'out' if mid else 'under') for c in range(2, 18)]; p.put(r, 2, t, *(['out'] if mid else ['under']))
            for j in range(7): p.put(r, 11+j, f'=IF(COUNT({used[j]})>0,{f.format(used[j])},{NA})' if i < 6 else f'=COUNT({used[j]})', 'whole' if i == 6 else 'x' if j < 6 else 'pct', 'right', *(['out'] if mid else ['under']))
        v = s+10; p.band(v, 2, 17, 'What those multiples say this company is worth'); p.heads(v+1, 2, ['Multiple', 'Peers', 'Model’s choice', 'Your change', 'Counted', 'Lower', 'Middle', 'Upper', 'This company', 'Its figure', 'Lower (₹)', 'Middle (₹)', 'Upper (₹)', 'Against price']); p.rows[v+1] = 30
        kind = 'lender' if self.lender else 'mixed' if ((self.d.get('dcf') or {}).get('years') or [{}])[0].get('lending') and self.d['dcf']['years'][0]['lending'] > .1 else ''
        spots, me = {'ebitda': 11, 'pe': 12, 'pe1': 13, 'pe2': 14, 'sales': 15, 'pb': 16}, rows[0]; top = v+2
        for i, (key, text, _) in enumerate(WAYS):
            r, c = top+i, letters(spots[key]); ev = key in ('ebitda', 'sales'); p.put(r, 2, text, 'under'); p.put(r, 3, f'={c}{s+7}', 'whole', 'under', 'right')
            normal = (key != 'pe2' and not ev) if kind == 'lender' else key in ('pe', 'pe1') if kind == 'mixed' else key in ('ebitda', 'pe', 'pe1')
            p.put(r, 4, f"=IF(AND(C{r}>={A['least']},ISNUMBER(M{r})),1,0)" if normal else 0, 'whole', 'under', 'right'); p.style(r, 5, 'change', 'whole'); p.choice(r, 5, [1, 0], '1 counts this multiple, 0 leaves it out')
            if key in ways: p.put(r, 5, int(bool(ways[key])))
            p.put(r, 6, f'=IF(ISNUMBER(M{r}),IF(E{r}="",D{r},E{r}),0)', 'whole', 'use', 'right')
            for c2, q in ((7, 5), (8, 3), (9, 2)): p.put(r, c2, f'={c}{s+q}', 'x', 'under', 'right')
            p.put(r, 10, f'={c}8', 'x', 'under', 'right'); p.put(r, 11, f"=IFERROR({me[key]}*{me['rate']},{NA})" if ev else '='+me[key], 'cr' if ev else 'rs', 'under', 'right')
            for c2, q in ((12, 'G'), (13, 'H'), (14, 'I')):
                worth = f'({q}{r}*K{r}-$I$8)/($H$8/$G$8)' if ev else f'{q}{r}*K{r}'
                p.put(r, c2, f'=IFERROR(IF(AND(ISNUMBER(K{r}),ISNUMBER({q}{r}),K{r}>0),{worth},{NA}),{NA})' if not (kind == 'lender' and ev) else 'n.a.', 'rs0', 'under', 'right')
            p.put(r, 15, f"=IFERROR(M{r}/{A['price']}-1,{NA})", 'move', 'under', 'right')
        e = top+6; p.put(e, 2, 'Average of the multiples that count', 'out'); [p.style(e, c, 'out') for c in range(3, 16)]
        for c in (12, 13, 14): C = letters(c); p.put(e, c, f'=IFERROR(SUMPRODUCT($F{top}:$F{e-1},{C}{top}:{C}{e-1})/SUM($F{top}:$F{e-1}),{NA})', 'rs', 'out')
        p.put(e, 15, f"=IFERROR(M{e}/{A['price']}-1,{NA})", 'move', 'out'); p.put(e+1, 2, 'EV = market value plus net debt. Lower and upper are the quarter points of the peers. The P/E for next year, EV / sales and P/B are shown for comparison unless you count them.', 'note')
        A.update(comps=p.at(e, 13), comps_low=p.at(e, 12), comps_high=p.at(e, 14)); g = e+3
        names = lambda c: dict(categories=f'={p.span(8,3,last,3)}', values=f'={p.span(8,c,last,c)}', gap=50, points=[dict(fill=dict(color=INK)), None]+[None]*k)
        p.band(g, 2, 17, 'Charts · the company is the dark bar'); opts = dict(legend=False, y=dict(num_format='0"x"'))
        p.chart(g+2, 2, 'column', [dict(name='P/E', **names(12))], 'P/E, last 12 months', (520, 290), **opts)
        p.chart(g+2, 2, 'column', [dict(name='P/B', **names(16))] if kind == 'lender' else [dict(name='EV / EBITDA', **names(11))], 'P/B' if kind == 'lender' else 'EV / EBITDA', (520, 290), shift=530, **opts)
        p.chart(g+2, 2, 'column', [dict(name='Lower', categories=f'={p.span(top,2,e-1,2)}', values=f'={p.span(top,12,e-1,12)}', colour='#FFD8BF', gap=60), dict(name='Middle', categories=f'={p.span(top,2,e-1,2)}', values=f'={p.span(top,13,e-1,13)}', colour=ORANGE), dict(name='Upper', categories=f'={p.span(top,2,e-1,2)}', values=f'={p.span(top,14,e-1,14)}', colour='#404040')], 'Value per share by multiple, ₹', (560, 290), shift=1060, y=dict(num_format='#,##0'))
        p.freeze = (6, 2)

    # ---- Sum of the parts ----
    def sum(self, sheet):
        A, s, pick = self.A, self.d['sum'], self.picks.get('sotp') or {}
        p = sheet('Sum_of_Parts', 'Sum of the parts', f"₹ crore, except per share · {s.get('basis') or ''} accounts, four quarters to {when(s['end']).strftime('%d %b %Y')} · each business on its own industry’s multiple", [2, 34, 34, 12, 12, 12, 12, 11, 12, 11, 11, 11, 11, 12, 12, 11, 13, 13, 11, 12])
        rows, own = s['rows'], pick.get('rows') or {}
        half = all(r['half'] is not None or r['quarters'] < 4 for r in rows) and s['shared_half'] is not None
        p.band(5, 2, 3, 'Businesses'); p.band(5, 4, 7, 'Figures'); p.band(5, 8, 16, 'Multiple'); p.band(5, 17, 20, 'Value')
        p.heads(6, 2, ['Business', 'Industry used', 'Sales', 'Profit, 12 months', 'Profit, last half × 2', 'Capital used', 'Priced on', 'Your change', 'In use', 'EV / EBIT', 'EV / sales', 'P / B or cost', 'Model’s multiple', 'Your change', 'In use', 'Figure priced', 'Value', 'Share', '₹ a share'], left=(3,)); p.rows[6] = 30
        first, n = 7, len(rows); last = first+n-1; b = last+4; place = pick.get('place') if pick.get('place') in parts_places else None
        def typical(name, way):
            at, key, low, high = {'profit': (1, 'EV / EBIT', 3, 60), 'sales': (2, 'EV / sales', .1, 20), 'book': (3, 'P/B', .3, 15)}[way]
            for trade in (name, parts.MIXED):
                for spot in ([place]+[x for x in parts_places if x != place] if place else parts_places):
                    t = ((s.get('tables') or {}).get(trade) or {}).get(spot)
                    if t and t[0] >= s['few'] and real(t[at]) and low <= t[at] <= high: return self.trades.get((trade, spot), {}).get(key)
            return None
        for i, x in enumerate(rows):
            r, mine = first+i, own.get(x['key']) or {}; trade = mine.get('industry') or x['industry']
            p.put(r, 2, words(x['name']), 'under'); p.put(r, 3, words(trade), 'under', 'source')
            p.figure(r, 4, x['revenue'], 1, 'cr', 'under'); p.figure(r, 5, x['result'], 1, 'cr', 'under'); p.figure(r, 6, x['half']*2 if x['half'] is not None else None, 1, 'cr', 'under'); p.figure(r, 7, x['capital'], 1, 'cr', 'under')
            profit = f'IF(AND($D${b+1}=2,ISNUMBER(F{r})),F{r},E{r})'
            p.put(r, 8, 'Book' if x['lends'] else f'=IF(ISNUMBER({profit}),IF({profit}>0,"Profit","Book"),"Book")', 'under', 'right'); p.style(r, 9, 'change', 'right'); p.choice(r, 9, ['Profit', 'Sales', 'Book'], 'Profit, Sales or Book. Clear it to go back.')
            if mine.get('way') in ('profit', 'sales', 'book'): p.put(r, 9, mine['way'].capitalize())
            p.put(r, 10, f'=IF(I{r}="",H{r},I{r})', 'use', 'right')
            for c, way in ((11, 'profit'), (12, 'sales'), (13, 'book')):
                f = 1 if way == 'book' and not x['lends'] else typical(trade, way); p.put(r, c, f if f == 1 else '='+f if f else 'n.a.', 'x', 'under', 'right')
            p.put(r, 14, f'=IF(J{r}="Profit",K{r},IF(J{r}="Sales",L{r},M{r}))', 'x', 'under', 'right'); p.style(r, 15, 'change', 'x')
            if real(mine.get('multiple')): p.put(r, 15, mine['multiple'])
            p.put(r, 16, f'=IF(O{r}="",N{r},O{r})', 'x', 'use', 'right'); p.put(r, 17, f'=IF(J{r}="Profit",{profit},IF(J{r}="Sales",D{r},G{r}))', 'cr', 'under', 'right')
            p.put(r, 18, f'=IF(P{r}=0,0,IF(AND(ISNUMBER(P{r}),ISNUMBER(Q{r})),IF(Q{r}>0,P{r}*Q{r},{NA}),{NA}))', 'cr', 'bold', 'right'); p.put(r, 19, f'=IFERROR(R{r}/R${last+1},{NA})', 'pct', 'under', 'right'); p.put(r, 20, f'=IFERROR(R{r}/$E${b+15},{NA})', 'rs0', 'under', 'right')
            p.put(r, 22, f'=IF(AND(J{r}="Profit",ISNUMBER(R{r})),MAX(0,R{r}),0)', 'cr', 'faint'); p.put(r, 23, f'=IF(V{r}>0,Q{r},0)', 'cr', 'faint')
        t = last+1; p.put(t, 2, 'All businesses', 'out'); [p.style(t, c, 'out') for c in range(3, 21)]
        for c in (4, 5, 7, 18, 19, 20): C = letters(c); p.put(t, c, f'=SUM({C}{first}:{C}{last})', 'pct' if c == 19 else 'rs0' if c == 20 else 'cr', 'out')
        p.put(6, 22, 'Value on profit', 'faint'); p.put(6, 23, 'That profit', 'faint'); p.widths += [3, 11, 11]
        m, free, loan = s['money'], s['free'], next((r for r in rows if r['lends']), None); li = rows.index(loan)+first if loan else None
        p.band(b-1, 2, 6, 'From the businesses to value per share'); p.heads(b, 2, ['', 'Last half × 2' if half else '', 'Low', 'Middle', 'High'])
        p.put(b+1, 2, 'Profit used: 1 last 12 months, 2 last half × 2', 'under'); p.put(b+1, 4, 2 if pick.get('basis') == 'half' and half else 1, 'change', 'whole', 'mid')
        if half: p.choice(b+1, 4, [1, 2], '1 last 12 months, 2 the last two quarters doubled')
        else: p.choice(b+1, 4, [1], 'Only the last 12 months can be used for this company')
        scale = {4: f"(1-{A['swing']})", 5: '1', 6: f"(1+{A['swing']})"}
        text = {2: 'Value of the businesses', 3: 'Costs outside the businesses, a year', 4: 'Less: those costs, at the average multiple', 5: 'Plus: cash and investments', 6: 'Less: debt and leases', 7: 'Value of the whole group', 8: 'Less: outside shareholders', 9: 'Plus: anything not counted above', 10: 'Less: group discount', 11: 'Equity value', 15: 'Shares, with options (crore)', 13: 'Value per share', 14: 'Against the share price'}
        for i, x in text.items(): p.put(b+i, 2, x, *(['out'] if i == 13 else ['sum'] if i in (7, 11) else ['under'])); p.style(b+i, 3, *(['out'] if i == 13 else ['sum'] if i in (7, 11) else ['under']))
        cash = (free or {}).get('assets') if loan else m['cash']+m['current']+m['noncurrent']+m['associates']; debt = (free or {}).get('liabilities') if loan else m['loans']+(m['lease'] or 0)
        if s.get('raised'): cash = cash+s['raised']
        p.figure(b+3, 3, s['shared_half']*2 if s['shared_half'] is not None else None, 1, 'cr', 'faint', 'right')
        for c in (4, 5, 6):
            C, x = letters(c), scale[c]
            p.put(b+2, c, f'=R{t}*{x}', 'cr', 'under')
            if c == 4: p.figure(b+3, 4, s['shared'], 1, 'cr', 'under')
            else: p.put(b+3, c, f'=$D{b+3}', 'cr', 'under')
            cost = f'IF($D${b+1}=2,$C{b+3},{C}{b+3})'
            p.put(b+4, c, f'=IF({cost}<=0,0,-{cost}*IFERROR(SUM($V{first}:$V{last})/SUM($W{first}:$W{last}),0)*{x})', 'cr', 'under'); p.figure(b+5, c, cash, 1, 'cr', 'under'); p.figure(b+6, c, -debt, 1, 'cr', 'under'); p.put(b+7, c, f'={C}{b+2}+SUM({C}{b+4}:{C}{b+6})', 'cr', 'sum')
            outer = m['minority']
            held = p.figure(b+12, 5, outer, 1, 'cr', 'faint'); whole = p.figure(b+12, 6, m['equity'], 1, 'cr', 'faint')
            p.put(b+8, c, f'=IF($E${b+12}<=0,0,-'+(f'$E${b+12}*MAX(1,IF(ISNUMBER($P${li}),$P${li},1)))' if loan else f'MAX($E${b+12},IFERROR($E${b+12}/$F${b+12},0)*MAX(0,{C}{b+7})))'), 'cr', 'under')
            if c == 4: p.put(b+9, 4, (pick.get('extra') or 0)/CRORE if real(pick.get('extra')) else 0, 'change', 'cr'); 
            else: p.put(b+9, c, f'=$D{b+9}', 'cr', 'under')
            p.put(b+10, c, f'=-MAX(0,SUM({C}{b+7}:{C}{b+9}))*$C${b+10}', 'cr', 'under'); p.put(b+11, c, f'=SUM({C}{b+7}:{C}{b+10})', 'cr', 'sum'); p.put(b+13, c, f'={C}{b+11}/$E${b+15}', 'rs', 'out'); p.put(b+14, c, f"={C}{b+13}/{A['price']}-1", 'move', 'bold')
        p.put(b+10, 3, pick.get('discount') if real(pick.get('discount')) else 0, 'change', 'pct', 'right'); p.put(b+12, 2, 'Outside shareholders’ and total equity, at book value', 'faint'); p.style(b+15, 4, 'under'); p.figure(b+15, 5, s['shares']['count']*(s['shares']['dilution'] or 1), 1, 'cr2', 'under'); p.put(b+16, 2, 'Low and high move every multiple down and up by the range on the Assumptions sheet. A loss-making business is counted at the capital it uses.', 'note')
        A.update(parts=p.at(b+13, 5), parts_low=p.at(b+13, 4), parts_high=p.at(b+13, 6))
        cat = f'={p.span(first,2,last,2)}'
        p.chart(b-1, 8, 'doughnut', [dict(name='Value', categories=cat, values=f'={p.span(first,18,last,18)}', points=[dict(fill=dict(color=RING[i % 10]), border=dict(color='#FFFFFF')) for i in range(n)], data_labels=slices())], 'Where the value lies', (430, 330), extra=lambda ch: ch.set_hole_size(55))
        p.chart(b-1, 8, 'bar', [dict(name='Sales', categories=cat, values=f'={p.span(first,4,last,4)}', colour='#FFB27D', gap=50), dict(name='Profit, 12 months', categories=cat, values=f'={p.span(first,5,last,5)}', colour=INK)], 'Sales and profit by business, ₹ crore', (560, 330), shift=440, y=dict(reverse=True), x=dict(num_format='#,##0', major_gridlines=dict(visible=False)))
        p.freeze = (6, 2)

    # ---- Ratios ----
    def lines(self):
        """Yearly figures for the ratio sheets, oldest first: from NSE filings, or Yahoo for a lender."""
        annual, out = (self.d.get('filed') or {}).get('annual') or {}, []
        if not self.lender and annual.get('income'):
            own = {y['end']: y for y in (self.d.get('residual') or {}).get('years') or []}
            for c in annual['income']['cols'][:PAST]:
                e = c['end']; i, b, f = (dcf.reader(annual.get(k), e) for k in ('income', 'balance', 'cash')); y = dcf.year(annual, e)
                get = lambda t, *q: dcf.first(t, *q) if t else None
                out.append(dict(end=e, revenue=y.get('revenue'), ebit=y.get('ebit'), depreciation=y.get('depreciation'), other=y.get('other'), interest=get(i, r'^Finance costs'), pbt=get(i, r'^Total profit before tax'), tax=get(i, r'^Total tax expense'), profit=get(i, r'^Profit or loss, attributable to owners') or get(i, r'^Total profit \(loss\) for'), eps=get(i, r'^Basic earnings.*continuing and disc', r'^Basic earnings'),
                    equity=(own.get(e) or {}).get('equity') or y.get('equity'), assets=get(b, r'^Total assets'), receivables=get(b, r'^Trade receivables, current'), inventory=get(b, r'^Inventories'), payables=get(b, r'^Total Trade payable'), loans=(held if (held := plus(get(b, r'^Borrowings, non-current'), get(b, r'^Borrowings, current'))) is not None else 0) if b else None, current=get(b, r'^Total current assets'), owed=get(b, r'^Total current liabilities'), operating=y.get('operating'), capex=y.get('capex'), dividends=get(f, r'^Dividends paid')))
        else:
            v = self.d.get('vendor') or {}; t = {k: (v.get(k) or {}).get('annual') for k in ('income', 'balance', 'cash')}
            def get(k, e, *names):
                for n in names:
                    row = next((r for r in t[k]['rows'] if r[1] == n), None) if t[k] and e in t[k]['cols'] else None
                    x = row[2+t[k]['cols'].index(e)] if row else None
                    if x is not None: return x
            for e in (t['income'] or dict(cols=[]))['cols'][:PAST]: out.append(dict(end=e, revenue=get('income', e, 'Total Revenue', 'Operating Revenue'), profit=get('income', e, 'Net Income Common Stockholders'), pbt=get('income', e, 'Pretax Income'), tax=get('income', e, 'Tax Provision'), eps=get('income', e, 'Basic EPS'), equity=get('balance', e, 'Common Stock Equity'), assets=get('balance', e, 'Total Assets'), loans=get('balance', e, 'Total Debt'), dividends=abs(x) if (x := get('cash', e, 'Cash Dividends Paid')) is not None else None))
        return out[::-1]

    def ratios(self, sheet):
        ys = self.lines(); self.ys = ys
        if not ys: return
        p = sheet('Ratios', 'Financial ratios', '₹ crore, unless stated · every ratio is worked out from the '+('Yahoo statements' if self.lender else 'filed lines')+' in the raw data', [2, 44]+[13]*len(ys)+[3, 70]); n, end = len(ys), 2+len(ys); note = end+2
        p.put(5, 2, 'Figures', 'head'); [p.style(5, c, 'head') for c in range(3, end+1)]; at = {}; r = 6
        for i, y in enumerate(ys): p.put(5, 3+i, when(y['end']), 'head', 'year')
        for k, t in (('revenue', 'Sales' if not self.lender else 'Income'), ('ebit', 'Operating profit (EBIT)'), ('depreciation', 'Depreciation'), ('interest', 'Interest'), ('pbt', 'Profit before tax'), ('tax', 'Tax'), ('profit', 'Profit for owners'), ('eps', 'Earnings per share (₹)'), ('dividends', 'Dividends paid'), ('equity', 'Equity of the owners'), ('loans', 'Borrowings'), ('assets', 'Total assets'), ('receivables', 'Money owed by customers'), ('inventory', 'Stock'), ('payables', 'Money owed to suppliers'), ('current', 'Current assets'), ('owed', 'Current liabilities'), ('operating', 'Cash from operations'), ('capex', 'Capital spending')):
            if all(y.get(k) is None for y in ys): continue
            p.put(r, 2, t, 'under'); at[k] = r
            for i, y in enumerate(ys): p.figure(r, 3+i, y.get(k), 0 if k == 'eps' else 1, 'cr2' if k == 'eps' else 'cr', 'under', 'right')
            r += 1
        def block(title, items):
            nonlocal r
            items = [x for x in items if all(k in at for k in x[2])]
            if not items: return
            r += 1; p.band(r, 2, end, title); p.band(r, note, note, 'What it tells you'); r += 1
            for key, text, needs, f, look, why, before in items:
                p.put(r, 2, text, 'under'); at[key] = r; p.put(r, note, why, 'note', 'under')
                for i in range(n):
                    C, B = letters(3+i), letters(2+i); q = f(lambda k: f'{C}{at[k]}', lambda k: f'{B}{at[k]}')
                    p.put(r, 3+i, 'n.a.' if before and not i else f'=IFERROR({q},{NA})', look, 'under', 'right')
                r += 1
        block('Growth', [('growth', 'Growth of income' if self.lender else 'Sales growth', ['revenue'], lambda c, b: f"{c('revenue')}/{b('revenue')}-1", 'pct', 'How fast the business is getting bigger.', True), ('pgrowth', 'Profit growth', ['profit'], lambda c, b: f"IF({b('profit')}>0,{c('profit')}/{b('profit')}-1,{NA})", 'pct', 'Faster than sales means margins are widening.', True), ('egrowth', 'Growth of earnings per share', ['eps'], lambda c, b: f"IF({b('eps')}>0,{c('eps')}/{b('eps')}-1,{NA})", 'pct', 'Not adjusted for bonus issues and splits, which make it look like a fall.', True)])
        block('Margins', [('ebitdam', 'EBITDA margin', ['ebit', 'depreciation'], lambda c, b: f"({c('ebit')}+{c('depreciation')})/{c('revenue')}", 'pct', 'Profit before depreciation, interest and tax, without other income.', False), ('ebitm', 'EBIT margin', ['ebit'], lambda c, b: f"{c('ebit')}/{c('revenue')}", 'pct', 'Operating profit from each rupee of sales.', False), ('netm', 'Net profit margin', ['profit'], lambda c, b: f"{c('profit')}/{c('revenue')}", 'pct', 'What is left for owners after interest and tax.', False), ('taxr', 'Tax rate paid', ['tax', 'pbt'], lambda c, b: f"{c('tax')}/{c('pbt')}", 'pct', 'The full rate for most Indian companies is 25.17%.', False)])
        block('Returns, and what drives them', [('roe', 'Return on equity', ['profit', 'equity'], lambda c, b: f"{c('profit')}/{c('equity')}", 'pct', 'Net margin × asset turnover × leverage, the three lines below. Year-end equity.', False), ('turn', 'Asset turnover (times)', ['revenue', 'assets'], lambda c, b: f"{c('revenue')}/{c('assets')}", 'n2', 'Sales for each rupee of assets.', False), ('lever', 'Leverage: assets over equity (times)', ['assets', 'equity'], lambda c, b: f"{c('assets')}/{c('equity')}", 'n2', 'Higher means more of the assets are paid for by lenders and suppliers.', False), ('roce', 'Return on capital employed', ['ebit', 'equity', 'loans'], lambda c, b: f"{c('ebit')}/({c('equity')}+{c('loans')})", 'pct', 'Operating profit before tax over equity and borrowings.', False), ('roa', 'Return on assets', ['profit', 'assets'], lambda c, b: f"{c('profit')}/{c('assets')}", 'pct', 'Profit for each rupee of assets, however they are paid for.', False)])
        block('Working capital', [('dso', 'Days to collect from customers', ['receivables'], lambda c, b: f"{c('receivables')}/{c('revenue')}*365", 'cr', 'Fewer days means cash comes in sooner.', False), ('dio', 'Days of sales held in stock', ['inventory'], lambda c, b: f"{c('inventory')}/{c('revenue')}*365", 'cr', 'Measured on sales, because NSE’s form has no single line for cost of goods.', False), ('dpo', 'Days to pay suppliers', ['payables'], lambda c, b: f"{c('payables')}/{c('revenue')}*365", 'cr', 'Also on sales. More days means suppliers fund more of the business.', False), ('ratio', 'Current ratio (times)', ['current', 'owed'], lambda c, b: f"{c('current')}/{c('owed')}", 'n2', 'Above 1 means what comes due within a year is covered.', False)])
        block('Debt and cash', [('gear', 'Borrowings over equity', ['loans', 'equity'], lambda c, b: f"{c('loans')}/{c('equity')}", 'pct', 'Without leases. A balance sheet with no line for borrowings is read as having none.', False), ('covers', 'Interest cover (times)', ['ebit', 'interest'], lambda c, b: f"IF({c('interest')}>0,{c('ebit')}/{c('interest')},{NA})", 'x', 'How many times operating profit pays the interest.', False), ('fcf', 'Cash from operations less capital spending', ['operating', 'capex'], lambda c, b: f"{c('operating')}-{c('capex')}", 'cr', 'Cash left for lenders, dividends and new business.', False), ('quality', 'Cash from operations over profit', ['operating', 'profit'], lambda c, b: f"{c('operating')}/{c('profit')}", 'pct', 'Near or above 100% means profits turn into cash.', False), ('paid', 'Share of profit paid as dividends', ['dividends', 'profit'], lambda c, b: f"ABS({c('dividends')})/{c('profit')}", 'pct', 'The rest stays in the business to pay for growth.', False)])
        self.at, self.rows = at, p; since = lambda *ks: 3+next((i for i, y in enumerate(ys) if all(y.get(k) is not None for k in ks)), 0); late = since('equity', 'assets'); line = lambda k, name, first=3, **o: dict(name=name, categories=f'={p.span(5,first,5,end)}', values=f'={p.span(at[k],first,at[k],end)}', marker=dict(type='circle', size=6), **o); r += 2; p.band(r, 2, note, 'Charts'); x = dict(num_format='mmm-yy', text_axis=True)
        margins = [line(k, t) for k, t in (('ebitdam', 'EBITDA margin'), ('ebitm', 'EBIT margin'), ('netm', 'Net margin')) if k in at]; back = [line(k, t, late) for k, t in (('roe', 'Return on equity'), ('roce', 'Return on capital employed'), ('roa', 'Return on assets')) if k in at]
        p.chart(r+2, 2, 'line', margins, 'Margins', (560, 300), x=x, y=dict(num_format='0%')); p.chart(r+2, 2, 'line', back, 'Returns', (560, 300), shift=575, x=x, y=dict(num_format='0%'))
        if 'fcf' in at: p.chart(r+19, 2, 'column', [{**line('profit', 'Profit for owners'), 'colour': '#FFB27D', 'gap': 60}, {**line('operating', 'Cash from operations'), 'colour': ORANGE}, {**line('fcf', 'After capital spending'), 'colour': '#404040'}], 'Do profits turn into cash? ₹ crore', (560, 300), x=x, y=dict(num_format='#,##0'))
        if 'dso' in at: p.chart(r+19, 2, 'column', [{**line(k, t, late), 'gap': 60} for k, t in (('dso', 'Days to collect'), ('dio', 'Days of stock'), ('dpo', 'Days to pay')) if k in at], 'Working capital, days of sales', (560, 300), shift=575, x=x)
        p.freeze = (5, 2)

    # ---- Summary ----
    def summary(self, sheet):
        A, a = self.A, self.a
        p = sheet('Summary', 'Valuation summary', '₹ a share · every figure follows the assumptions', [2, 26, 15, 13, 13, 14, 16, 14, 14, 14, 14, 14])
        cards = [('Value per share', f'=IF(SUM(J11:J14)>0,SUMPRODUCT(J11:J14,K11:K14)/SUM(J11:J14),{NA})', 'rs0'), ('Share price', '='+a['price'], 'rs0'), ('Value against price', f"=IFERROR(C6/{a['price']}-1,{NA})", 'move'), ('Range', None, None), ('Methods counted', '=COUNT(K11:K14)', 'whole'), ('Do they agree?', '=IF(COUNT(K11:K14)=0,"n.a.",IF(COUNT(K11:K14)=1,"One method",IF(MAX(K11:K14)/MIN(K11:K14)<=1.3,"Close",IF(MAX(K11:K14)/MIN(K11:K14)<=1.8,"Partly","No"))))', None)]
        for i, (t, f, look) in enumerate(cards):
            c, w = (3, 4, 6, 7, 9, 11)[i], (0, 1, 0, 1, 1, 1)[i]
            for q in (5, 6):
                for z in range(c, c+w+1): p.style(q, z, 'box')
            p.put(5, c, t, 'box', 'bold', 'note'); 
            if f: p.put(6, c, f, 'big', 'box', *([look] if look else []))
            if w: p.joins += [(5, c, 5, c+w), (6, c, 6, c+w)]
        p.put(6, 2, 'The answer', 'big', 'left'); p.rows[6] = 32
        p.put(6, 7, '=IF(COUNT(K11:K14)=0,"n.a.",TEXT(IF(COUNT(K11:K14)>1,MIN(K11:K14),SUMPRODUCT(D11:D14,P11:P14)),"#,##0")&" – "&TEXT(IF(COUNT(K11:K14)>1,MAX(K11:K14),SUMPRODUCT(E11:E14,P11:P14)),"#,##0"))', 'big', 'box', dict(font_size=15))
        p.band(9, 2, 12, 'How each method values the company'); p.heads(10, 2, ['Method', 'Value', 'Low', 'High', 'Against price', 'Fit, judged by the site', 'Model’s weight', 'Your change', 'Weight in use', 'Counted value', 'Share of the answer'])
        for i, (k, text, where) in enumerate(METHODS):
            r, x = 11+i, self.site.get(k) or {}; fit = FITS.get(x.get('fit'), 'Not possible') if self.can[k] else 'Not possible'
            if self.can[k]: p.link(r, 2, f"internal:'{where}'!A1", text)
            else: p.put(r, 2, text, 'faint')
            for c, key in ((3, k), (4, k+'_low'), (5, k+'_high')): p.put(r, c, '='+A[key] if self.can[k] else 'n.a.', 'rs0', 'under', 'right', *(['bold'] if c == 3 else []))
            p.put(r, 6, f"=IFERROR(C{r}/{a['price']}-1,{NA})", 'move', 'under', 'right'); p.put(r, 7, fit, 'source', 'under', 'right')
            able = f'IF(ISNUMBER(C{r}),IF(C{r}>0,1,0),0)'
            p.put(r, 15, f'={able}*IF(G{r}="Suits it",{A["full"]},IF(G{r}="Usable",{A["half"]},0))', 'pct', 'faint'); p.put(r, 8, f'=IF(SUM($O$11:$O$14)>0,O{r},{able}*IF(OR(G{r}="For comparison",G{r}="Not possible"),0,{A["half"]}))', 'pct', 'under', 'right')
            p.style(r, 9, 'change', 'pct'); v = self.pick('mix', k)
            if v is not None: p.put(r, 9, v)
            p.choice(r, 9, ['100%', '50%', '0%'], '100% counts in full, 50% counts half, 0% leaves it out. Clear it to go back.'); p.put(r, 10, f'={able}*IF(I{r}="",H{r},I{r})', 'pct', 'use', 'right'); p.put(r, 11, f'=IF(J{r}>0,C{r},"")', 'rs0', 'under', 'right'); p.put(r, 12, f'=IFERROR(J{r}/SUM($J$11:$J$14),0)', 'pct', 'under', 'right')
        p.put(10, 15, 'Weight by fit', 'faint'); p.put(10, 16, 'Counts', 'faint'); p.widths += [3, 11, 8]
        for r in range(11, 15): p.put(r, 16, f'=IF(J{r}>0,1,0)', 'whole', 'faint')
        p.put(15, 2, 'Weighted average', 'out'); [p.style(15, c, 'out') for c in range(3, 13)]; p.put(15, 3, '=C6', 'rs0', 'out'); p.put(15, 6, '=F6', 'move', 'out'); p.put(15, 10, '=SUM(J11:J14)', 'pct', 'out'); p.put(15, 12, '=SUM(L11:L14)', 'pct', 'out')
        p.put(16, 2, 'A method that suits the company counts in full, a usable one half, a weak one not at all. The site judges fit from the facts, never from the share price, and that judgement does not change inside this file. When the methods disagree, use the range and not the single figure.', 'note', 'wrap'); p.rows[16] = 28; self.merge(p, 16, 2, 16, 12)
        self.joined(p)
        # Chart data, in view so that nothing is hidden
        q = 65; p.put(q-1, 2, 'Behind the charts', 'note'); p.heads(q, 2, ['', 'Hidden', 'Low to middle', 'Middle to high', 'Share price', 'This valuation'])
        spans = [(t, k) for k, t, _ in METHODS if self.can[k]]; r = q+1
        for t, k in spans:
            low, mid, high = f"MAX(0,{A[k+'_low']})", f"MAX(0,{A[k]})", f"MAX(0,{A[k+'_high']})"
            p.put(r, 2, t, 'faint'); p.put(r, 3, f'=MIN({low},{mid})', 'rs0', 'faint'); p.put(r, 4, f'=MAX(0,{mid}-{low})', 'rs0', 'faint'); p.put(r, 5, f'=MAX(0,{high}-{mid})', 'rs0', 'faint'); r += 1
        aim = (self.d.get('estimates') or {}).get('target') or {}; info = self.d.get('profile') or {}
        if real(aim.get('low')) and real(aim.get('high')) and real(aim.get('mean')): lo, mid, hi = a['target']; p.put(r, 2, 'Analysts’ targets', 'faint'); p.put(r, 3, '='+lo, 'rs0', 'faint'); p.put(r, 4, f'={mid}-{lo}', 'rs0', 'faint'); p.put(r, 5, f'={hi}-{mid}', 'rs0', 'faint'); r += 1
        if real(info.get('fiftyTwoWeekLow')) and real(info.get('fiftyTwoWeekHigh')): lo, hi = a['fiftyTwoWeekLow'], a['fiftyTwoWeekHigh']; p.put(r, 2, 'Price, 52 weeks', 'faint'); p.put(r, 3, '='+lo, 'rs0', 'faint'); p.put(r, 4, f"={a['price']}-{lo}", 'rs0', 'faint'); p.put(r, 5, f"={hi}-{a['price']}", 'rs0', 'faint'); r += 1
        for z in range(q+1, r): p.put(z, 6, '='+a['price'], 'rs0', 'faint'); p.put(z, 7, '=$C$6', 'rs0', 'faint')
        cat, val = f'={p.span(q+1,2,r-1,2)}', lambda c: f'={p.span(q+1,c,r-1,c)}'
        p.band(18, 2, 12, 'Charts')
        p.chart(20, 2, 'column', [dict(name='Hidden', categories=cat, values=val(3), colour=None, gap=55), dict(name='Low to middle', categories=cat, values=val(4), colour='#FFB27D'), dict(name='Middle to high', categories=cat, values=val(5), colour=ORANGE)], 'Football field: the range each method gives, ₹ a share', (1168, 340), sub='stacked', line=[dict(name='Share price', categories=cat, values=val(6), colour=TEAL, dash='dash'), dict(name='This valuation', categories=cat, values=val(7), colour=INK)], hide=[0], y=dict(num_format='#,##0'))
        p.chart(38, 2, 'line', [dict(name='Share price', categories='='+a['weeks'], values='='+a['closes'], colour=ORANGE), dict(name='This valuation', categories='='+a['weeks'], values='='+a['level'], colour=INK, dash='dash')], 'Five years of the share price against this valuation, ₹', (580, 320), x=dict(date_axis=True, num_format='mmm-yy', major_unit=6, major_unit_type='months'), y=dict(num_format='#,##0'))
        p.chart(38, 2, 'column', [dict(name='Value', categories=f'={p.span(11,2,14,2)}', values=f'={p.span(11,3,14,3)}', gap=60, data_labels=dict(value=True, num_format='#,##0;-#,##0;', font=dict(name='Arial', size=8, bold=True)))], 'Value by method, ₹ a share', (580, 320), shift=588, line=[dict(name='Share price', categories=f'={p.span(74,2,77,2)}', values=f'={p.span(74,3,77,3)}', colour=TEAL, dash='dash')], y=dict(num_format='#,##0'))
        for i in range(4): p.put(74+i, 2, METHODS[i][1], 'faint'); p.put(74+i, 3, '='+a['price'], 'rs0', 'faint')
        p.band(56, 2, 12, 'Why each method counts, or does not'); n = 57
        for k, text, _ in METHODS:
            x = self.site.get(k) or {}; said = [x.get('why')] if not self.can[k] else list(x.get('against') or [])+list(x.get('plus') or [])
            p.put(n, 2, text, 'bold', dict(valign='top')); p.put(n, 3, words('. '.join(str(t).rstrip('.') for t in said if t)[:900]+'.' if any(said) else 'Nothing to add.'), 'wrap'); size = max(1, -(-len(p.cells[n, 3])//150)); p.rows[n] = 15*size+4
            self.merge(p, n, 3, n, 12); n += 1
        p.freeze = (4, 0)

    def joined(self, p):
        for r1, c1, r2, c2 in p.joins: p.after.append(lambda ws, book, q=(r1, c1, r2, c2): self.span(ws, p, *q))

    def span(self, ws, p, r1, c1, r2, c2):
        """Join cells whose first one holds a formula."""
        f, v = self.m.format(p.styles[r1, c1]), p.cells.get((r1, c1)); ws.merge_range(r1-1, c1-1, r2-1, c2-1, '', f)
        if isinstance(v, str) and v.startswith('='): ws.write_formula(r1-1, c1-1, v, f, self.m.results[p.name, r1, c1])
        else: ws.write(r1-1, c1-1, v, f)

    def merge(self, p, r1, c1, r2, c2):
        """Text over several columns. The first cell keeps the text."""
        look, v = dict(p.styles[r1, c1]), p.cells.pop((r1, c1))
        for c in range(c1, c2+1): p.styles.pop((r1, c), None)
        p.after.append(lambda ws, book: ws.merge_range(r1-1, c1-1, r2-1, c2-1, v, self.m.format(look)))

    # ---- One-page profile ----
    def profile(self, sheet):
        A, a, d, ys, info = self.A, self.a, self.d, self.ys, self.d.get('profile') or {}
        n = min(5, len(ys)); p = sheet('Profile', 'One-page profile', '₹ crore, except per share', [2, 40]+[13]*5+[3, 30, 15, 15, 15])
        p.band(5, 2, 12, 'The company'); about = words(info.get('longBusinessSummary') or 'Yahoo gives no description.')
        if len(about) > 950: about = about[:950].rsplit('. ', 1)[0]+'.'
        p.put(6, 2, about, 'wrap'); p.rows[6] = 78; self.merge(p, 6, 2, 6, 12)
        p.band(8, 2, 7, 'Key figures'); at = getattr(self, 'at', {}); r = 9
        for i in range(n): p.put(8, 7-n+1+i, f'=Ratios!{letters(3+len(ys)-n+i)}5', 'head', 'year')
        def take(title, items):
            nonlocal r
            items = [x for x in items if x[0] in at]
            if title and items: p.band(r, 2, 7, title, 'sub'); r += 1
            for k, t, look in items:
                p.put(r, 2, t, 'under', *(['bold'] if look in ('cr', 'cr2') else ['italic', 'indent'])); [p.style(r, c, 'under') for c in range(3, 8)]
                for i in range(n): p.put(r, 7-n+1+i, f'=Ratios!{letters(3+len(ys)-n+i)}{at[k]}', look, 'under', 'right')
                r += 1
        take('', [('revenue', 'Sales' if not self.lender else 'Income', 'cr'), ('growth', 'growth', 'pct'), ('ebit', 'Operating profit', 'cr'), ('ebitm', 'margin', 'pct'), ('profit', 'Profit for owners', 'cr'), ('netm', 'margin', 'pct'), ('eps', 'Earnings per share (₹)', 'cr2'), ('fcf', 'Cash from operations less spending', 'cr')]); take('Key ratios', [('roe', 'Return on equity', 'pct'), ('roce', 'Return on capital employed', 'pct'), ('gear', 'Borrowings over equity', 'pct'), ('covers', 'Interest cover', 'x'), ('quality', 'Cash from operations over profit', 'pct'), ('paid', 'Share of profit paid as dividends', 'pct')])
        p.band(8, 9, 12, 'The share'); q = 9
        for t, f, look in (('Share price', '='+a['price'], 'rs'), ('Price date', '='+a['priced'], 'day'), ('Market value', '='+a['marketCap'], 'cr'), ('This valuation', '='+A['value'], 'rs0'), ('Value against price', '=Summary!$F$6', 'move'), ('52-week high', '='+a['fiftyTwoWeekHigh'], 'rs0'), ('52-week low', '='+a['fiftyTwoWeekLow'], 'rs0'), ('Below its 52-week high', f"=IFERROR({a['price']}/{a['fiftyTwoWeekHigh']}-1,{NA})", 'move'), ('P/E, last 12 months', '='+over(a['price'], a['trailingEps']), 'x'), ('P/B', '='+over(a['price'], a['bookValue']), 'x'), ('Return on equity, last 12 months', '='+a['returnOnEquity'], 'pct'), ('Beta in use', '=WACC!$E$25', 'n2'), ('Cost of equity', '='+A['ke'], 'pct2')):
            p.put(q, 9, t, 'under'); p.style(q, 10, 'under'); p.style(q, 11, 'under'); p.put(q, 12, f, look, 'under', 'right'); q += 1
        r = max(r, q)+1; p.band(r, 2, 12, 'Charts'); top = r+2; x = dict(num_format='mmm-yy', text_axis=True); sheetn = getattr(self, 'rows', None)
        if sheetn:
            e = 2+len(ys); row = lambda k: f'={sheetn.span(at[k],3+len(ys)-n,at[k],e)}'; cat = f'={sheetn.span(5,3+len(ys)-n,5,e)}'
            p.chart(top, 2, 'column', [dict(name='Sales' if not self.lender else 'Income', categories=cat, values=row('revenue'), gap=60)], 'Sales and profit margin' if not self.lender else 'Income and profit margin', (560, 300), line=[dict(name='Net margin', categories=cat, values=row('netm'), y2_axis=True, colour=INK, marker=dict(type='circle', size=6, fill=dict(color=INK)))], x=x, y=dict(num_format='#,##0'), y2=dict(num_format='0%'))
        if 'owners' in self.events:
            up, low = self.events['owners']; w = lambda c: f"=Owners_Events!${letters(c)}${up+1}:${letters(c)}${low}"
            p.chart(top+17, 2, 'column', [dict(name=t, categories=w(2), values=w(c), colour=col, gap=40) for c, t, col in ((3, 'Promoters', ORANGE), (4, 'Public', '#FFC9A6'), (5, 'Trusts', '#404040'))], 'Who owns the shares', (560, 300), sub='percent_stacked', x=x, y=dict(num_format='0%'))
        s = self.d.get('sum') or {}
        if self.can['parts']:
            k = len(s['rows']); p.chart(top, 2, 'doughnut', [dict(name='Sales', categories=f'=Sum_of_Parts!$B$7:$B${6+k}', values=f'=Sum_of_Parts!$D$7:$D${6+k}', points=[dict(fill=dict(color=RING[i % 10]), border=dict(color='#FFFFFF')) for i in range(k)], data_labels=slices())], 'Sales by business', (560, 300), shift=590, extra=lambda ch: ch.set_hole_size(55))
        elif 'roe' in at and sheetn: p.chart(top, 2, 'column', [dict(name='Return on equity', categories=cat, values=row('roe'), gap=60, data_labels=dict(value=True, num_format='0%', font=dict(name='Arial', size=8)))], 'Return on equity', (560, 300), shift=590, legend=False, x=x, y=dict(num_format='0%'))
        if 'eps' in at and sheetn: p.chart(top+17, 2, 'column', [dict(name='Earnings per share', categories=cat, values=row('eps'), colour='#404040', gap=60, data_labels=dict(value=True, num_format='#,##0.0', font=dict(name='Arial', size=8)))], 'Earnings per share, ₹ as filed', (560, 300), shift=590, legend=False, x=x, y=dict(num_format='#,##0'))
        r = top+35; p.band(r, 2, 12, 'Latest announcements to NSE'); news = [x for x in d.get('announcements') or [] if x.get('kind') != 'Routine'][:8] or (d.get('announcements') or [])[:8]
        for i, x in enumerate(news): p.put(r+1+i, 2, words(f"{when(x['time']):%d %b %Y} · {x.get('kind')}"), 'bold'); p.put(r+1+i, 3, words((x.get('subject') or '')+(' · '+x['text'] if x.get('text') else ''))[:150])
        p.freeze = (4, 0)

    # ---- Checks ----
    def checks(self, sheet):
        A, p = self.A, sheet('Checks', 'Checks', 'The workbook against the site, and the accounts against themselves', [2, 46, 18, 18, 16, 18, 16]); s = self.state
        p.band(5, 2, 7, 'Does the workbook give the site’s figures?'); p.heads(6, 2, ['Figure', 'Site, when downloaded', 'Workbook now', 'Difference', 'Result', '']); r = 7
        items = [(t, (self.site.get(k) or {}).get('value'), A.get(k), 'rs') for k, t, _ in METHODS if self.can[k]]+[('Headline value', s.get('headline'), A['value'], 'rs'), ('Cost of equity', s.get('equity'), A['ke'], 'pct2'), ('Cost of capital', s.get('capital'), A['wacc'], 'pct2'), ('Beta', s.get('beta'), 'WACC!$E$25', 'n2')]
        self.compare = []
        for t, v, f, look in items:
            if not real(v) or not f: continue
            p.put(r, 2, t, 'under'); p.put(r, 3, v, look, 'source', 'under'); p.put(r, 4, '='+f, look, 'under', 'right'); p.put(r, 5, f'=IFERROR(ROUND(D{r}/C{r}-1,6),{NA})', 'pct2', 'under', 'right'); p.put(r, 6, f'=IFERROR(IF(ABS(D{r}/C{r}-1)<0.001,"Matches","Changed"),"Check")', 'use', 'right'); self.compare.append(r); r += 1
        p.put(r, 2, '“Changed” is expected once you alter an assumption. In a fresh file every line should match.', 'note'); r += 2
        b = ((self.d.get('filed') or {}).get('annual') or {}).get('balance')
        if b:
            p.band(r, 2, 7, 'Do the filed balance sheets balance? ₹ crore'); p.heads(r+1, 2, ['Year end', 'Total assets', 'Equity and liabilities', 'Difference', 'Result', '']); r += 2
            for c in b['cols']:
                f = dcf.reader(b, c['end']); left, right = dcf.first(f, r'^Total assets'), dcf.first(f, r'^Total equity and liabil', r'^Total liabilities and equity')
                if left is None or right is None: continue
                p.put(r, 2, when(c['end']), 'under', 'day', 'left'); p.figure(r, 3, left, 1, 'cr1', 'under'); p.figure(r, 4, right, 1, 'cr1', 'under'); p.put(r, 5, f'=C{r}-D{r}', 'cr1', 'under'); p.put(r, 6, f'=IF(ABS(E{r})<1,"Balances","Check")', 'use', 'right'); r += 1
            r += 1
        same = self.d.get('crosscheck') or []
        if same:
            p.band(r, 2, 7, 'NSE filing against Yahoo, ₹ crore. Neither is changed.'); p.heads(r+1, 2, ['Figure', 'NSE filing', 'Yahoo', 'Difference', 'Result', 'Year to']); r += 2
            for x in same[:24]: p.put(r, 2, words(x['field']), 'under'); p.put(r, 3, x['nse']/CRORE, 'cr1', 'source', 'under'); p.put(r, 4, x['yahoo']/CRORE, 'cr1', 'source', 'under'); p.put(r, 5, f'=D{r}-C{r}', 'cr1', 'under'); p.put(r, 6, f'=IF(ABS(E{r})<=MAX(ABS(C{r})*0.005,0.1),"Matches","Differs")', 'use', 'right'); p.put(r, 7, when(x['end']), 'under', 'day'); r += 1
        p.freeze = (4, 0)

    # ---- Cover ----
    def cover(self, sheet):
        A, p, have = self.A, sheet('Cover', 'Equity valuation model', f"NSE: {self.d['symbol']}  ·  {self.d.get('isin') or ''}  ·  prices of {when(self.end):%d %B %Y}", [2, 24, 22, 22, 22, 22, 22]), self.m.pages
        p.rows.update({1: 46, 2: 28, 3: 20}); p.style(1, 2, dict(font_size=28)); p.style(2, 2, dict(font_size=16)); p.style(3, 2, dict(font_size=11))
        for i, (t, f, look) in enumerate((('Value per share', '='+A['value'], 'rs0'), ('Share price', '='+A['price'], 'rs0'), ('Value against price', '=Summary!$F$6', 'move'), ('Do the methods agree?', '=Summary!$K$6', None), ('Scenario', '=Assumptions!$E$6', None))): p.put(6, 3+i, t, 'box', 'bold', 'note'); p.put(7, 3+i, f, 'big', 'box', *([look] if look else []))
        p.put(7, 2, 'At a glance', 'big', 'left'); p.rows[7] = 36
        p.band(10, 2, 7, 'What is inside'); r = 11
        about = dict(Summary='The answer, the four methods side by side and the football field', Profile='The business on one page', Assumptions='The control panel: scenario, growth, margins and every rule', WACC='Cost of equity and capital, and seven ways to read beta', DCF='Cash flows filed and projected, value per share and what-if tables', Residual_Income='Book value plus profit above what owners require', Comparables='What peers’ multiples say', Sum_of_Parts='Each business on its own industry’s multiple', Ratios='Growth, margins, returns, working capital and cash', Checks='The workbook against the site, and the accounts against themselves')
        raw = dict(NSE_Income='Income statements as filed with NSE', NSE_Balance='Balance sheets as filed', NSE_CashFlow='Cash flows as filed', NSE_Quarters='Quarterly results and segments', NSE_HalfYear='Half-year balance sheets', Yahoo_Accounts='Yahoo’s yearly statements, kept apart', Market_Data='Prices, rates, forecasts and the credit table', Peers_Data='Figures of the peers', Industry_Data='Damodaran’s industry averages', Owners_Events='Shareholding, dividends and announcements')
        for n, t in about.items():
            if n in have: p.link(r, 2, f"internal:'{n}'!A1", n.replace('_', ' ')); p.put(r, 3, t); r += 1
        for k, text, _ in METHODS:
            if not self.can[k]: p.put(r, 2, text, 'faint'); p.put(r, 3, words('Not made. '+str((self.site.get(k) or {}).get('why') or 'It does not suit this company.'))[:170], 'faint'); r += 1
        r += 1; p.band(r, 2, 7, 'Raw data', dict(bg_color=TEAL, font_color='#FFFFFF', bold=True)); r += 1
        for n, t in raw.items():
            if n in have: p.link(r, 2, f"internal:'{n}'!A1", n.replace('_', ' '), 'web'); p.put(r, 3, t); r += 1
        r += 1; p.band(r, 2, 7, 'How to read the colours'); r += 1
        for v, look, t in ((1234, 'source', 'Blue: a figure from a source. NSE, Yahoo Finance, RBI or Damodaran.'), (1234, None, 'Black: a formula. It changes by itself.'), (1234, 'change', 'Red: an assumption. Type your own. If the box began empty, clear it to go back to the model’s figure.'), (1234, 'use', 'Peach: the figure in use, after any change of yours.'), (1234, 'out', 'Gold: a result.')): p.put(r, 2, v, 'cr', *([look] if look else []), 'mid'); p.put(r, 3, t); r += 1
        r += 1; p.put(r, 2, 'Start on the Assumptions sheet. Change a red box and every sheet and chart follows.', 'bold'); p.put(r+1, 2, 'Personal research made with Artha. It shows what the assumptions imply. It is not a price forecast or advice.', 'note')

    def divider(self, sheet):
        p = sheet('RAW_DATA', 'Raw data', 'The sheets after this one hold the figures as their sources gave them', [2, 30, 90], raw=True)
        p.put(6, 2, 'The analysis sheets read from here.', 'bold'); p.put(7, 2, 'Blue figures come straight from the source. Correct one only if you have checked the filing: everything built on it will change.'); p.put(8, 2, '“n.a.” means the source does not give the figure. It is never counted as zero.')


parts_places = ('India', 'Emerging', 'Global')
