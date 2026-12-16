import argparse
import json
from pathlib import Path

from .source_index import analyze


def compare(old, new):
    if not isinstance(old, dict) or old.get('schema') != 1:
        raise ValueError('Expected a schema 1 baseline')
    a, b = old['modules'], new['modules']
    def edges(data):
        return {(e['source'], e['target']) for e in data['imports']}
    return dict(added=sorted(b.keys()-a.keys()), removed=sorted(a.keys()-b.keys()),
                modified=sorted(k for k in a.keys() & b.keys() if a[k]['digest'] != b[k]['digest']),
                linked=sorted(edges(new)-edges(old)), unlinked=sorted(edges(old)-edges(new)))


def main():
    p = argparse.ArgumentParser(description='CodeWissen • offline Python repository analysis')
    p.add_argument('root', type=Path)
    p.add_argument('-o', type=Path, default=Path('wissen-report'))
    p.add_argument('--limit', type=int, default=10, help="Warn above this function complexity (default 10)")
    p.add_argument('--forbid', action='append', default=[], metavar="FROM:TO", help="Forbid direct imports between module prefixes")
    p.add_argument('--baseline', type=Path)
    p.add_argument('--strict', action="store_true", help="Exit 1 on findings, cycles or skipped files")
    args = p.parse_args()
    rules = [s.split(':') for s in args.forbid]
    if args.limit < 1 or any(len(r) != 2 or not all(r) for r in rules):
        p.error('Use a positive limit and FROM:TO rules')
    try:
        report = analyze(args.root, args.limit, rules)
        if args.baseline:
            report['delta'] = compare(json.loads(args.baseline.read_text('utf8')), report)
        template = Path(__file__).with_name('studio.html').read_text('utf8')
        for ext in ("css", "js"):
            asset = Path(__file__).with_name(f"studio.{ext}").read_text("utf8")
            template = template.replace(f"STUDIO_{ext.upper()}", asset)
        data = json.dumps(report, indent=2)
        args.o.mkdir(parents=True, exist_ok=True)
        (args.o/'report.json').write_text(data, 'utf8')
        (args.o/'index.html').write_text(template.replace('REPORT_DATA', data.replace('<', r'\u003c')), 'utf8')
    except (ValueError, OSError, TypeError, KeyError, AttributeError, RecursionError) as exc:
        p.error(str(exc))
    print(f"{len(report['modules'])} modules • {len(report['findings'])} findings • "
          f"{len(report['cycles'])} cyclic groups • {len(report['skipped'])} skipped")
    print((args.o/'index.html').resolve())
    return int(args.strict and any(report[k] for k in ('cycles','findings','skipped')))


if __name__ == '__main__':
    raise SystemExit(main())
