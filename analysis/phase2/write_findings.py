"""Render the editable findings with local images and table links."""
import html,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
md=(HERE/'FINDINGS.md').read_text(encoding='utf-8')

def inline(s):
    s=html.escape(s)
    s=re.sub(r'`([^`]+)`',r'<code>\1</code>',s)
    s=re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',s)
    s=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',r'<a href="\2">\1</a>',s)
    return s
def render(md):
    lines=md.splitlines();out=[];i=0
    while i<len(lines):
        line=lines[i]
        if not line.strip():i+=1;continue
        if line.startswith('#'):
            level=len(line)-len(line.lstrip('#'));out.append(f'<h{level}>'+inline(line[level:].strip())+f'</h{level}>');i+=1;continue
        if line.startswith('|'):
            block=[]
            while i<len(lines) and lines[i].startswith('|'):block.append(lines[i]);i+=1
            cells=lambda row:[inline(c.strip()) for c in row.strip('|').split('|')]
            out.append('<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in cells(block[0]))+'</tr></thead><tbody>')
            for row in block[2:]:out.append('<tr>'+''.join('<td>'+x+'</td>' for x in cells(row))+'</tr>')
            out.append('</tbody></table></div>');continue
        im=re.fullmatch(r'!\[([^\]]+)\]\(([^)]+)\)',line)
        if im:
            alt,path=im.groups()
            assert (HERE/path).is_file()
            out.append(f'<figure><img alt="{html.escape(alt,quote=True)}" src="{path}"><figcaption>{html.escape(alt)}</figcaption></figure>')
            i+=1
            continue
        if re.match(r'^\d+\. ',line):
            out.append('<ol>')
            while i<len(lines) and re.match(r'^\d+\. ',lines[i]):out.append('<li>'+inline(re.sub(r'^\d+\. ','',lines[i]))+'</li>');i+=1
            out.append('</ol>');continue
        paragraph=[line];i+=1
        while i<len(lines) and lines[i].strip() and not lines[i].startswith(('#','|','![')) and not re.match(r'^\d+\. ',lines[i]):paragraph.append(lines[i]);i+=1
        out.append('<p>'+inline(' '.join(paragraph))+'</p>')
    return '\n'.join(out)
css='''body{margin:0;background:#f6f8f6;color:#263e4c;font:16px/1.7 Arial,sans-serif}main{max-width:1100px;margin:auto;background:white;padding:36px 48px 70px}h1,h2,h3{color:#153443;line-height:1.25}h1{font-size:34px}h2{font-size:25px;border-top:1px solid #c7d8d9;padding-top:28px;margin-top:38px}a{color:#087486;text-underline-offset:3px}nav{font-size:14px;border-bottom:2px solid #126b87;padding-bottom:14px}p,li{max-width:100%}code{background:#eef3f1;padding:2px 4px;border-radius:3px;font-size:.92em;overflow-wrap:anywhere}figure{margin:25px 0}figure img{display:block;width:100%;height:auto}figcaption{font-size:13px;color:#627984;margin-top:9px}.table-wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;margin:20px 0}th{background:#e8f0ee;text-align:left}td,th{padding:9px 11px;border-bottom:1px solid #dce4e4;vertical-align:top}td{font-variant-numeric:tabular-nums}@media(max-width:650px){main{padding:20px 17px}h1{font-size:27px}h2{font-size:22px}table{min-width:580px}body{font-size:15px}}@media print{body{background:white}main{max-width:none;padding:0}h2{break-after:avoid}figure,table{break-inside:avoid}nav{display:none}}'''
document = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MacroSignal findings</title><style>{css}</style></head><body><main>{render(md)}</main></body></html>'
(HERE/'FINDINGS.html').write_text(document,encoding='utf-8',newline='\n')
