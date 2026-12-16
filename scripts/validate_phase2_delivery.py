"""Independent ledger checks for Phase II exports and delivered numerical exhibits."""
import argparse,hashlib,json,zipfile,re
from pathlib import Path
from xml.etree import ElementTree as E
import numpy as np
import pandas as pd

import unicodedata

if not __debug__:
    raise RuntimeError("Validation requires Python assertions")

ROOT=Path(__file__).resolve().parents[1]
STEM = 'Harel_Gabai_CSCI_E-116_Final_Project_MacroSignal'
REPORT_DOCX = STEM + '_Report.docx'
REPORT_PDF = STEM + '_Report.pdf'
SLIDES_PDF = STEM + '_Presentation.pdf'
VIDEO = 'https://youtu.be/sCbMmxhg5Gw'
CODE = 'https://github.com/harelgabainew/CSCI-E-116-Final-Project-Harel-Gabai'
parser = argparse.ArgumentParser()
parser.add_argument('--stage', choices=['frontend', 'presentation', 'report', 'all'], default='all')
parser.add_argument('--directory', default='report')
parser.add_argument('--deck', default=STEM + '_Presentation.pptx')
args = parser.parse_args()
out=ROOT/args.directory
f=pd.read_csv(ROOT/'artifacts/macrosignal-202611-v1/scored_forecasts.csv');f=f[f.split.eq('test')]
assert len(f)==34476 and f.origin.nunique()==221
guards=json.loads((ROOT/'analysis/phase2/input_hashes.json').read_text())
for name,h in guards.items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h,name
periods={'all':f,'2007-2009':f[f.origin.between('2007-01','2009-12')],'2010-2019':f[f.origin.between('2010-01','2019-12')],'2020-2021':f[f.origin.between('2020-01','2021-12')],'2022-onward':f[f.origin.ge('2022-01')]}
losses={}
for period,part in periods.items():
 for (target,h,model),rows in part.groupby(['target','horizon','model_id']):
  err=(rows.actual-rows.yhat).to_numpy()
  losses[target,h,model,period,'rmse']=float(np.sqrt(np.mean(err**2)))
  losses[target,h,model,period,'mae']=float(np.mean(np.abs(err)))
def loss(t,h,m,metric='rmse',period='all'):return losses[t,h,m,period,metric]
def skill(t,h,m,metric='rmse',bench='ar',period='all'):
 b=min(loss(t,h,'ar',metric,period),loss(t,h,'zero',metric,period)) if bench=='both' else loss(t,h,bench,metric,period)
 return 100*(1-loss(t,h,m,metric,period)/b)
bundle_path=next(p for p in [ROOT/'frontend/dist/data/phase2.json',ROOT/'frontend/public/data/phase2.json'] if p.exists())
bundle=json.loads(bundle_path.read_text())
table=bundle['tables']['comparisons'];records=[dict(zip(table['columns'],r)) for r in table['rows']]
assert len(records) == 4680
assert len({tuple(r[k] for k in ('target', 'horizon', 'model_id', 'period', 'metric', 'benchmark'))
            for r in records}) == len(records)
for r in records:
 expected=skill(r['target'],r['horizon'],r['model_id'],r['metric'],r['benchmark'],r['period'])
 assert np.isclose(r['skill_pct'],expected,atol=1e-9),r
 assert np.isclose(r['model_loss'],loss(r['target'],r['horizon'],r['model_id'],r['metric'],r['period']),atol=1e-12)
tasks=[(t,h,f'domain_{g}') for t in ['INDPRO','CPIAUCSL','UNRATE'] for h in [1,3,6,12] for g in range(1,9)]
counts={metric:{b:sum(skill(t,h,m,metric,b)>0 for t,h,m in tasks) for b in ['ar','zero','both']} for metric in ['rmse','mae']}
assert counts=={'rmse':{'ar':48,'zero':32,'both':8},'mae':{'ar':34,'zero':50,'both':15}}
switches=sum(min(skill(t,h,m,period=p) for p in list(periods)[1:])<0<max(skill(t,h,m,period=p) for p in list(periods)[1:]) for t,h,m in tasks)
assert switches==89
assert sum(all(skill(t,h,m,bench='both',period=p)>0 for p in list(periods)[1:]) for t,h,m in tasks)==0
winners=[(t,h,m,skill(t,h,m,bench='both')) for t,h,m in tasks if skill(t,h,m,bench='both')>0]
assert all(t=='CPIAUCSL' for t,h,m,v in winners) and sum(v<1 for t,h,m,v in winners)==7
labor=f[(f.target=='UNRATE')&(f.horizon==12)&(f.model_id=='domain_2')]
episode=labor[labor.origin=='2020-04'].iloc[0]
share=float(100*(episode.actual-episode.yhat)**2/np.sum((labor.actual-labor.yhat)**2))
assert np.isclose(share,58.8691884254144)
claims={'counts':counts,'period_sign_switches':switches,'labor_unemployment_h12':{'mae':loss('UNRATE',12,'domain_2','mae'),'zero_mae':loss('UNRATE',12,'zero','mae'),'rmse':loss('UNRATE',12,'domain_2'),'zero_rmse':loss('UNRATE',12,'zero'),'mae_skill_zero':skill('UNRATE',12,'domain_2','mae','zero'),'rmse_skill_zero':skill('UNRATE',12,'domain_2','rmse','zero')},'april_2020':{'origin_rate':float(episode.y_origin),'predicted_change':float(episode.yhat),'realized_change':float(episode.actual),'predicted_rate':float(episode.y_origin+episode.yhat),'realized_rate':float(episode.y_origin+episode.actual),'absolute_error':float(abs(episode.actual-episode.yhat)),'sse_share_pct':share}}
receipt={'passed':True,'stage':args.stage,'protected_hashes':len(guards),'independent_comparison_rows':len(records),'claims':claims,'model_refits':0}

SITE = 'https://macrosignal.harel-gabai-7431.chatgpt.site/'
ACK = ('ChatGPT and OpenAI Codex were used to assist with project development, '
       'analysis, and preparation of project materials.')
WORD = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
domain_names = ['Output and income', 'Labor market', 'Housing', 'Consumption, orders and inventories',
                'Money and credit', 'Interest and exchange rates', 'Prices', 'Stock market']
domain_ids = [f'domain_{i}' for i in range(1, 9)]
target_names = {'Production': 'INDPRO', 'Consumer prices': 'CPIAUCSL', 'Unemployment': 'UNRATE'}
short_names = ['Output', 'Labor', 'Housing', 'Orders', 'Money', 'Rates', 'Prices', 'Stocks']
task = ('UNRATE', 12, 'domain_2')


def flat(text):
    normalized = unicodedata.normalize('NFKC', text).translate(str.maketrans('−–‑', '---'))
    return re.sub(r'\s+', '', normalized.replace('\xad', ''))


def contains(text, *values):
    for value in values:
        assert flat(str(value)) in flat(text), f'Missing {value!r} in {text[:80]}'


def number(value, expected):
    """Compare at the precision actually printed in a cell."""
    s = flat(value).strip('%')
    places = len(s.partition('.')[2])
    assert abs(float(s) - expected) < 0.5000001 * 10 ** -places, (s, expected)


def xml_text(node, tag):
    return ''.join(x.text or '' for x in node.iter(tag))


def links(archive, member):
    return {x.get('Target') for x in E.fromstring(archive.read(member))
            if x.get('TargetMode') == 'External'}


def pdf_links(doc):
    return {link['uri'] for page in doc for link in page.get_links() if link.get('uri')}


def check_tables(tables):
    """Locate exhibits by column headings, independent of PDF pagination."""
    def rows(*columns):
        matches = [table[1:] for table in tables if table[0][:len(columns)] == list(columns)]
        assert len(matches) == 1, columns
        return matches[0]

    losses_table = rows('Target', 'Months', 'AR')
    assert len(losses_table) == 12
    # Table 5 prints each target once for a block of four consecutive horizons.
    for previous, current in zip(losses_table, losses_table[1:]):
        if not current[0]:
            current[0] = previous[0]
    assert {(r[0], int(r[1])) for r in losses_table} == {
        (name, h) for name in target_names for h in [1, 3, 6, 12]}
    for row in losses_table:
        t, h = target_names[row[0]], int(row[1])
        best = min(domain_ids, key=lambda model: loss(t, h, model))
        assert row[5] == short_names[domain_ids.index(best)]
        for index, model in [(2, 'ar'), (3, 'global3'), (4, 'zero'), (6, best)]:
            number(row[index], loss(t, h, model))

    seen = set()
    for row in rows('Months', 'Domain', 'Gain'):
        for j in [1, 3]:
            key = ('CPIAUCSL', int(row[0]), domain_ids[domain_names.index(row[j])])
            seen.add(key)
            number(row[j+1], skill(*key, bench='both'))
    assert seen == {(t, h, m) for t, h, m, _ in winners}

    reversals = rows('Target', 'Months', 'MAE winner')
    assert len(reversals) == 4
    for row, key in zip(reversals, [('INDPRO', 3, 'domain_4'), ('INDPRO', 6, 'domain_4'),
                                    ('UNRATE', 6, 'domain_2'), task]):
        assert (target_names[row[0]], int(row[1])) == key[:2]
        assert row[2] == ('Labor market' if key[0] == 'UNRATE' else 'Consumption and orders')
        for j, metric in enumerate(['mae', 'rmse'], start=3):
            number(row[j], skill(*key, metric, 'zero'))

    historical = rows('Origins', 'n', 'AR')
    assert len(historical) == 4
    for row, period in zip(historical, list(periods)[1:]):
        assert int(row[1]) == periods[period].origin.nunique()
        for j, model in enumerate(['ar', 'zero', 'global3'], start=2):
            number(row[j], loss('UNRATE', 12, model, period=period))
        for j, bench in enumerate(['ar', 'both'], start=5):
            number(row[j], skill('UNRATE', 12, 'global3', bench=bench, period=period))

    replay = rows('April 2020 forecast')
    assert len(replay) == 4
    for i, model in enumerate(['zero', 'ar', 'domain_2', 'zero']):
        r = f.query("target=='UNRATE' and horizon==12 and origin=='2020-04' and model_id==@model").iloc[0]
        change = r.yhat if i < 3 else r.actual
        number(replay[i][1], change)
        number(replay[i][2], r.y_origin + change)
        if i < 3:
            number(replay[i][3], abs(r.actual - change))

    omissions = rows('Origins included')
    assert len(omissions) == 3
    for row, excluded in zip(omissions, [[], ['2020-04'], periods['2020-2021'].origin.unique()]):
        part = f[~f.origin.isin(excluded)]
        rmse = ((part.actual - part.yhat).pow(2).groupby(
            [part.target, part.horizon, part.model_id]).mean().pow(0.5))
        number(row[1], part.origin.nunique())
        number(row[2], 100 * (1 - rmse[task] / rmse['UNRATE', 12, 'zero']))
        wins = sum(rmse[t,h,m] < min(rmse[t,h,'ar'], rmse[t,h,'zero']) for t,h,m in tasks)
        assert row[3] == f'{wins} of 96'

    coverage = rows('Target', 'AR', 'Global3')
    assert len(coverage) == 3
    for row in coverage:
        target = target_names[row[0]]
        for j, model in enumerate(['ar', 'global3', 'zero'], start=1):
            group = f.query("target==@target and model_id==@model and horizon==12")
            number(row[j], group.actual.between(group.interval_low, group.interval_high).mean() * 100)
            if model == 'global3':
                number(row[4], (group.interval_high - group.interval_low).mean())

    episodes = rows('CPI origin')
    assert len(episodes) == 2
    for row, (h, origin, model) in zip(episodes, [(1,'2008-10','domain_8'), (12,'2022-02','domain_3')]):
        group = f.query("target=='CPIAUCSL' and horizon==@h and origin==@origin").set_index('model_id')
        for j, name in enumerate([model, 'ar', 'zero'], start=3):
            number(row[j], group.loc[name, 'yhat'])
        number(row[6], group.loc[model, 'actual'])
        low, high = row[7].strip('[]').split(',')
        number(low, group.loc[model, 'interval_low'])
        number(high, group.loc[model, 'interval_high'])


def check_report():
    import pymupdf
    from report_diagnostics import diagnostics

    with zipfile.ZipFile(out / REPORT_DOCX) as word:
        root = E.fromstring(word.read('word/document.xml'))
        destinations = links(word, 'word/_rels/document.xml.rels')
        assert len([n for n in word.namelist() if n.startswith('word/media/')]) == 12
    assert len(root.findall('.//{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath')) == 15
    tables = [[[xml_text(cell, WORD+'t') for cell in row.findall(WORD+'tc')]
               for row in table.findall(WORD+'tr')] for table in root.iter(WORD+'tbl')]
    assert len(tables) == 14
    check_tables(tables)
    parts = []
    for block in root.find(WORD+'body'):
        if block.find(WORD+'pPr/'+WORD+'pageBreakBefore') is not None:
            parts.append([])
        if block.tag == WORD+'p':
            parts[-1].append(xml_text(block, WORD+'t'))
        elif block.tag == WORD+'tbl':
            parts[-1].extend(xml_text(p, WORD+'t') for p in block.iter(WORD+'p'))
    with pymupdf.open(out / REPORT_PDF) as doc:
        assert 5 <= len(doc) <= 20 and len(doc) == len(parts) == 18
        assert destinations == pdf_links(doc)
        assert {SITE, VIDEO, CODE} <= pdf_links([doc[0]])
        contains(doc[0].get_text(), VIDEO, '9:57')
        for i, (paragraphs, page) in enumerate(zip(parts, doc), 1):
            body = ''.join(b[4] for b in page.get_text('blocks') if b[1] < 788)
            for paragraph in paragraphs:
                assert flat(paragraph) in flat(body), (i, paragraph[:100])
            assert all(40 <= w[0] <= w[2] <= 555 and 35 <= w[1] <= w[3] <= 825
                       for w in page.get_text('words')), i
        text = '\n'.join(page.get_text() for page in doc)
    contains(text, ACK, 'When More Information Isn\'t Enough', '221', '34,476', 'revised',
             'Boundary sensitivity', 'twelve additional zero-change unemployment forecasts')
    assert flat(text).count(flat(ACK)) == 1 and '\ufffd' not in text
    d = diagnostics()
    assert d['autocorrelations'].loc[1].round(2).tolist() == [0.25, 0.56, 0.09]
    assert round(d['correlations'].loc['GS5','GS10'], 2) == 0.97
    np.testing.assert_allclose(d['held_out'].loc['2020-04', ['actual', 'domain_2']],
                               [episode.actual, episode.yhat])
    receipt.update(report_pages=18, word_tables=14, word_equations=15, report_images=12,
                   academic_checks='Word text and table cells matched PDF by page, quantitative tables checked against ledger')


def check_charts(deck):
    """Match the final deck's native chart series to the same inputs used in the report."""
    def series(index):
        chart = E.fromstring(deck.read(f'ppt/charts/chart{index}.xml'))
        return chart.findall('.//{*}ser')

    def points(item, axis):
        pts = item.findall(f'{{*}}{axis}//{{*}}pt')
        return [pt.findtext('{*}v') for pt in sorted(pts, key=lambda pt: int(pt.get('idx')))]

    def check_line(index, dates, values):
        line, = series(index)
        assert points(line, 'cat') == list(dates), index
        np.testing.assert_allclose(np.array(points(line, 'val'), dtype=float), values,
                                   rtol=1e-10, atol=1e-12, err_msg=f'Chart {index}')

    data = pd.read_csv(ROOT / 'data/raw/fred_md_2026-11.csv', skiprows=[1], index_col=0)
    data.index = pd.to_datetime(data.index, format='%m/%d/%Y').strftime('%Y-%m')
    for index, target in enumerate(['INDPRO', 'CPIAUCSL', 'UNRATE'], 1):
        observed = data[target].dropna()
        check_line(index, observed.index, observed / 100 if target == 'UNRATE' else observed)
    ordered = labor.sort_values('origin')
    check_line(4, ordered.origin, (ordered.actual - ordered.yhat).abs())

    # Each dot chart has 96 comparisons. Some charts have only one series.
    for index, highlighted in enumerate([len(tasks), counts['rmse']['ar'], counts['rmse']['both'], 0], 5):
        dots = set()
        matches = 0
        for item in series(index):
            x, y = points(item, 'xVal'), points(item, 'yVal')
            assert len(x) == len(y)
            dots.update(zip(map(int, x), map(int, y)))
            if item.findtext('{*}tx/{*}v') != 'Other comparisons':
                matches += len(x)
        assert len(dots) == len(tasks) and matches == highlighted, index


def check_slide(i, text):
    if i == 1:
        contains(text, 'Harel Gabai', 'CSCI E-116', 'Mapping Predictive Information Across the Economy')
    elif i == 2:
        contains(text, '8 ECONOMIC DOMAINS', '3 FORECAST TARGETS', 'Stock market')
    elif i == 3:
        contains(text, '126', '814 months', '1959–2026', '12 forecasting tasks')
    elif i == 4:
        contains(text, '126 series', '125 series', '124 predictors', 'Direct OLS')
    elif i == 5:
        contains(text, 'PRINCIPAL COMPONENT ANALYSIS', 'DIRECT REGRESSION', '13 MODEL SPECIFICATIONS')
    elif i == 6:
        contains(text, '221 dates', '34,476 forecasts', 'Apr 2019', 'Apr 2020', 'Apr 2021', 's + h ≤ t')
    elif i == 7:
        labels = ['Output and income', 'Labor market', 'Housing', 'Orders', 'Money and credit',
                  'Rates and FX', 'Prices', 'Stock market']
        for label, model in zip(labels, domain_ids):
            cells = [f'{skill(t, h, model, bench="both"):+.2f}'
                     for t in ['CPIAUCSL', 'INDPRO', 'UNRATE'] for h in [1, 3, 6, 12]]
            contains(text, label + ''.join(cells))
    elif i == 8:
        contains(text, 'April 2020', '12-MONTH UNEMPLOYMENT FORECASTS')
        for metric in ['mae', 'rmse']:
            gain = skill(*task, metric, 'zero')
            direction = 'lower' if gain > 0 else 'higher'
            contains(text, f'{abs(gain):.2f}% {direction}',
                     f'{loss(*task, metric):.3f} vs. {loss("UNRATE", 12, "zero", metric):.3f} pp')
    elif i == 9:
        contains(text, 'Research discoveries', 'Signal network', 'Predictive atlas',
                 'Forecast lab', 'Factor inspector', 'Historical replay', 'Open MacroSignal')
    elif i == 10:
        contains(text, f'{len(tasks)} Comparisons tested', f'{counts["rmse"]["ar"]} Beat AR',
                 f'{counts["rmse"]["both"]} Beat both benchmarks over the full test period',
                 '0 Beat both benchmarks in all four periods')


def check_presentation():
    import pymupdf
    from demo_fallback import render

    notes = (out / 'presentation_script.md').read_text(encoding='utf-8-sig')
    guide = (out / 'demo_instructions.md').read_text(encoding='utf-8')
    headings = re.findall(r'^### Slide (\d+)\. (.+)$', notes, re.M)
    assert len(headings) == 10
    with zipfile.ZipFile(out / args.deck) as deck, pymupdf.open(out / SLIDES_PDF) as pdf:
        pres = E.fromstring(deck.read('ppt/presentation.xml'))
        rels = E.fromstring(deck.read('ppt/_rels/presentation.xml.rels'))
        paths = {r.get('Id'): r.get('Target') for r in rels}
        ids = pres.find('{*}sldIdLst')
        assert len(pdf) == len(ids) == len(headings)
        assert len([p for p in deck.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml', p)]) == 10
        assert SITE in links(deck, 'ppt/slides/_rels/slide9.xml.rels')
        assert SITE in pdf_links([pdf[8]])
        check_charts(deck)
        for i, (ref, page, (number, title)) in enumerate(zip(ids, pdf, headings), 1):
            assert int(number) == i and paths[ref.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')] == f'slides/slide{i}.xml'
            xml = E.fromstring(deck.read(f'ppt/slides/slide{i}.xml'))
            assert xml.get('show') not in ('0', 'false')
            paragraphs = [xml_text(p, '{http://schemas.openxmlformats.org/drawingml/2006/main}t')
                          for p in xml.findall('.//{*}p')]
            printed = page.get_text()
            contains(printed, *paragraphs)
            for text in ('\n'.join(paragraphs), printed):
                contains(text, title)
                check_slide(i, text)
    for document in [guide, notes]:
        contains(document, SITE, VIDEO, '58.87%', '15.59%', '60.45%')
    contains(guide, '24 origins', 'Global', '12 months', '40.01%', '6.20%', 'Labor market', '2020-04')
    assert (out / 'demo_fallback.html').read_text(encoding='utf8') == render()
    receipt.update(slides=10, matched_guide_headings=10, native_charts=8, rmse_cells=len(tasks),
                   recording_url=VIDEO, graphics='Graphical layout requires separate visual inspection.')


annual = f.query("target == 'UNRATE' and horizon == 12")
p = annual.pivot(index='origin', columns='model_id', values='error')
omit = p.drop('2020-04')
assert round(100 * (1 - np.linalg.norm(omit.domain_2) / np.linalg.norm(omit.zero)), 2) == 6.20
assert round(skill(*task, 'mae', 'zero'), 2) == 2.86 and round(skill(*task, 'rmse', 'zero'), 2) == -40.01
assert sum(min(f.model_id.unique(), key=lambda m: loss(t,h,m,'mae')) !=
           min(f.model_id.unique(), key=lambda m: loss(t,h,m,'rmse'))
           for t in target_names.values() for h in [1,3,6,12]) == 5
if args.stage in ('report', 'all'):
    check_report()
if args.stage in ('presentation', 'all'):
    check_presentation()
receipt['artifact_sha256'] = {name: hashlib.sha256((out/name).read_bytes()).hexdigest()
                              for name in (args.deck, SLIDES_PDF, REPORT_PDF, REPORT_DOCX,
                                           'presentation_script.md',
                                           'demo_instructions.md', 'demo_fallback.html') if (out/name).exists()}
print(json.dumps(receipt, indent=2))
