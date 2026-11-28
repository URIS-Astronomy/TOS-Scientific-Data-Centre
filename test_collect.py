import unittest
from collect import classify,parse_gcn,record,update,parse_solar,parse_gw
class Tests(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(classify('GRB 260101'), 'GRB')
        self.assertEqual(classify('Protostar observation'), 'Protostars')
        self.assertIsNone(classify('Unknown'))
    def test_baseline_and_dedup(self):
        s={}
        a=record('GCN','1','GRB','GRB','circular','https://gcn.nasa.gov/circulars/1',{})
        b=dict(a,id='GCN:2')
        self.assertTrue(update(s,'GCN',[a]))
        self.assertFalse(s.get('pending'))
        self.assertFalse(update(s,'GCN',[a,b,b]))
        self.assertEqual(len(s['pending']),1)
        self.assertEqual(len(s['records']),2)
        self.assertEqual(list(s['alert_history']),['GCN:2'])
        s['pending'].clear()
        update(s,'GCN',[a,b])
        self.assertFalse(s['pending'])
        self.assertEqual(list(s['alert_history']),['GCN:2'])
    def test_parse(self):
        x=parse_gcn('<a href="/circulars/123">GRB 260101</a>')
        self.assertEqual(x[0]['id'],'GCN:123')
    def test_new_public_sources(self):
        f=parse_solar([{'begin_time':'2026-11-28T00:00:00Z','max_class':'M1.2'}])
        self.assertEqual(f[0]['category'],'Solar flares')
        self.assertEqual(f[0]['source'],'NOAA GOES')
        g=parse_gw({'events':{'GW150914-v1':{'commonName':'GW150914'}}})
        self.assertEqual(g[0]['kind'],'Published catalogue entry')
        with self.assertRaises(ValueError):parse_solar({'error':'failed'})
        with self.assertRaises(ValueError):parse_gw({'error':'failed'})
    def test_invalid(self):
        with self.assertRaises(ValueError): parse_gcn('<html>error</html>')
if __name__=='__main__': unittest.main()
