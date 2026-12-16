import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codewissen.engine import analyze
from codewissen.graph import cycles, impact, reverse
from codewissen.__main__ import compare


class Suite(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def put(self, name, source):
        path = self.root / (name+'.py')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding='utf8')

    def test_demo(self):
        r = analyze('demo', 4, [('discounts', 'pricing')])
        self.assertEqual(r['cycles'], [['discounts','pricing']])
        self.assertCountEqual([f['code'] for f in r['findings']],
                              ['BRANCH','DEAD','COPY','UNUSED?','BOUNDARY'])
        self.assertEqual(r['modules']['checkout']['symbols'][0]['complexity'], 6)

    def test_relative(self):
        self.put('p/__init__','')
        self.put('p/a','from .b import run as go\ngo()')
        self.put('p/b','async def run(): pass')
        r = analyze(self.root)
        self.assertEqual(r['calls'][0]['target'], 'p.b.run')
        self.assertEqual(r['imports'][0]['target'], 'p.b')

    def test_skip(self):
        self.put('a','def ???')
        self.put('b',' ' * 2000001)
        self.put('venv/hidden','pass')
        self.put('c','raise RuntimeError()')
        r = analyze(self.root)
        self.assertEqual(len(r['skipped']),2)
        self.assertEqual(list(r['modules']),['c'])

    def test_link(self):
        self.put('a','pass')
        (self.root/'b.py').symlink_to(self.root/'a.py')
        self.assertEqual(len(analyze(self.root)['skipped']),1)

    def test_nested(self):
        self.put('a','def f():\n def g():\n  if True: pass\n return g')
        self.assertEqual([s['complexity'] for s in analyze(self.root)['modules']['a']['symbols']],[1,2])

    def test_compare(self):
        self.put('a','')
        old = analyze(self.root)
        self.put('b','')
        self.put('a','import b')
        d = compare(old,analyze(self.root))
        self.assertEqual((d['modified'],d['added'],d['linked']),(['a'],['b'],[('a','b')]))

    def test_repeat(self):
        self.assertEqual(analyze('demo'),analyze('demo'))

    def test_exhaustive(self):
        for mask in range(512):
            g = {i:{j for j in range(3) if mask & (1<<(3*i+j))} for i in range(3)}
            reach = {i:set(v) for i,v in g.items()}
            for k in g:
                for i in g:
                    if k in reach[i]:
                        reach[i].update(reach[k])
            ref = {tuple(j for j in g if j in reach[i] and i in reach[j]) for i in g}
            self.assertEqual(cycles(g),sorted(list(c) for c in ref if c))
            self.assertEqual(set(impact(reverse(g),0)),{i for i in (1,2) if 0 in reach[i]})

    def test_deep(self):
        g = {i:{(i+1)%4000} for i in range(4000)}
        self.assertEqual(len(cycles(g)[0]),4000)

    def test_shortest(self):
        self.assertEqual(impact({0:{1,2},1:{2},2:{3},3:set()},0),{1:0,2:0,3:2})

    def test_cli(self):
        self.put('a','import a')
        out = self.root/'report'
        cmd = [sys.executable,'-m','codewissen',str(self.root),'-o',str(out)]
        for options, status in [([],0),(['--strict'],1),(['--limit','0'],2),(['--forbid','bad'],2)]:
            self.assertEqual(subprocess.run(cmd+options,capture_output=True).returncode,status)
        self.assertEqual(json.loads((out/'report.json').read_text())['cycles'],[['a']])
        self.assertNotIn('REPORT_DATA',(out/'index.html').read_text('utf8'))

    def test_offline_assets(self):
        self.put('sample', 'def hello(): pass')
        out = self.root / 'output'
        subprocess.run([sys.executable, '-m', 'codewissen', str(self.root),
                        '-o', str(out)], check=True, capture_output=True)
        html = (out / 'index.html').read_text('utf8')
        for ext in ('css', 'js'):
            asset = Path('codewissen', f'studio.{ext}').read_text('utf8')
            self.assertIn(asset, html)
            self.assertNotIn('STUDIO_' + ext.upper(), html)
        self.assertNotIn('<script src=', html)
