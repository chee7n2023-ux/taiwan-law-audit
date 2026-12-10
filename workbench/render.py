from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
raw=(ROOT/'workbench-data.json').read_text(encoding='utf-8').replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
template=(ROOT/'workbench/index.template.html').read_text(encoding='utf-8')
(ROOT/'Taiwan-Law-Audit.html').write_text(template.replace('__DATA__',raw),encoding='utf-8')
