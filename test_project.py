import json,sqlite3,unittest
from pathlib import Path
from simulate import FIELDS, generate, bridge, rows
from model_source import MEASURES
ROOT=Path(__file__).parent

class TestEconomics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fact=generate()
    def test_scale_and_reproducible_reference(self):
        self.assertEqual(self.fact[0,0,0],dict(cases=240000,touches=357860,cost_cents=495037699,repeat_cases=89185,repeat_cost_cents=197732067))
    def test_weighted_ratio_not_average_of_subgroups(self):
        h=self.fact[2,0,0,"half"]
        self.assertAlmostEqual(h['repeat_cases']/h['cases'],0.389941666666667)
        o=[self.fact[2,i,0,"half"] for i in range(1,5)]
        self.assertNotAlmostEqual(h['repeat_cases']/h['cases'],sum(x['repeat_cases']/x['cases'] for x in o)/4)
    def test_additive_bridge_all_and_each_slice(self):
        for o in range(5):
            for s in range(6):
                d=bridge(self.fact,o,s)
                self.assertAlmostEqual(d['change_cents'],sum(d[k+'_cents'] for k in ('volume','mix','unit_cost')),places=6)
        d=bridge(self.fact)
        self.assertLess(d['mix_cents'],0); self.assertGreater(d['unit_cost_cents'],0)
    def test_repeat_boundary_and_activity_rate(self):
        cases=list(rows(60))
        self.assertTrue(any(t[6]==7 for j,ts in cases for t in ts));self.assertTrue(any(t[6]==8 for j,ts in cases for t in ts))
        for j,ts in cases:
            self.assertEqual(j[-2],sum(t[-2] for t in ts))
            for t in ts:
                self.assertEqual(t[-1],t[4]>1 and 1<=t[6]<=7)
                self.assertEqual(t[-2],t[7]*t[8])
    def test_independent_sql_exact_parity_at_full_scale(self):
        con=sqlite3.connect(':memory:')
        for n in ['Journey','Touch']:
            types=[c+(' TEXT' if c=='HandlingChannel' else ' INTEGER') for c in FIELDS[n]]
            con.execute('CREATE TABLE '+n+' ('+','.join(types)+')')
        con.executemany('INSERT INTO Journey VALUES(?,?,?,?,?,?,?,?)',(j for j,ts in rows()))
        con.executemany('INSERT INTO Touch VALUES(?,?,?,?,?,?,?,?,?,?,?)',(t for j,ts in rows() for t in ts))
        result=con.execute((ROOT/'audit.sql').read_text()).fetchall()
        for h, actual in enumerate(result,1):
            e=self.fact[h,0,0,"half"]
            self.assertEqual(actual,(f'H{h}',e['cases'],e['touches'],e['cost_cents'],e['repeat_cases'],e['repeat_cost_cents'],0))
        con.close()
    def test_report_binding_and_dimensions(self):
        n=ROOT/'native'
        pbir=next(n.glob('*.Report/definition.pbir'))
        model=(pbir.parent/json.loads(pbir.read_text())["datasetReference"]["byPath"]["path"]).resolve()
        self.assertTrue((model/'definition'/'model.tmdl').is_file())
        relationships=(model/'definition'/'relationships.tmdl').read_text()
        self.assertEqual(relationships.count('\n\tfromColumn:'),6)
        visuals=list(n.glob('*.Report/definition/pages/*/visuals/*/visual.json'))
        self.assertGreaterEqual(len(visuals),30)
        for vp in visuals:
            v=json.loads(vp.read_text())
            pos=v['position']
            self.assertLessEqual(pos['x']+pos['width'],1440)
            self.assertLessEqual(pos['y']+pos['height'],900)
            for role, q in v['visual'].get('query',{}).get('queryState',{}).items():
                for x in q['projections']:
                    k,b=next(iter(x['field'].items()))
                    t,c=b['Expression']['SourceRef']['Entity'],b['Property']
                    self.assertIn(c,MEASURES if k=='Measure' else FIELDS[t])
        kinds={json.loads(x.read_text())['visual']['visualType'] for x in visuals}
        self.assertIn('waterfallChart',kinds);self.assertIn('slicer',kinds)

if __name__=='__main__':unittest.main()
