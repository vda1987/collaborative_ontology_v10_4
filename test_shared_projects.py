import unittest, base64
from unittest.mock import patch
from rdflib import Graph, URIRef, Literal, RDF, OWL
from shared_projects import Store, metadata, clean_graph, layout, PROJECT, VIS

class SharedTests(unittest.TestCase):
    def setUp(self):
        self.store=Store(dict(repository='example/projects',folder='shared_projects',branch='main',token='test',allow_publish=True))
    def test_create_only(self):
        with patch.object(self.store,'call',return_value={'commit':{'sha':'abc'}}) as call:
            a,_=self.store.publish('Test title',b'<urn:a> <urn:b> <urn:c> .')
            b,_=self.store.publish('Test title',b'x')
            self.assertNotEqual(a,b)
            path,method,body=call.call_args_list[0].args
            self.assertEqual(path,'shared_projects/'+a)
            self.assertEqual(method,'PUT');self.assertNotIn('sha',body)
            self.assertEqual(base64.b64decode(body['content']),b'<urn:a> <urn:b> <urn:c> .')
    def test_list_open(self):
        with patch.object(self.store,'call',return_value=[{'name':'one.ttl','type':'file'},{'name':'x.py','type':'file'},{'name':'folder.ttl','type':'dir'}]):
            self.assertEqual(self.store.list(),['one.ttl'])
        with patch.object(self.store,'call',return_value=b'content') as call:
            self.assertEqual(self.store.open('one.ttl'),b'content')
            call.assert_called_once_with('shared_projects/one.ttl',raw=True)
        with self.assertRaises(ValueError): self.store.open('../x.ttl')
    def test_write_disabled(self):
        self.store.write=False
        with self.assertRaises(ValueError):self.store.publish('x',b'x')
    def test_metadata_roundtrip(self):
        g=Graph();g.add((URIRef('urn:a'),RDF.type,OWL.Class));metadata(g,'Title','Author','Desc','parent.ttl')
        g.add((PROJECT,VIS.layout,Literal('{"positions":{"urn:a":{"x":1,"y":2}},"hiddenLayers":["test"]}')))
        h=Graph().parse(data=g.serialize(format='turtle'),format='turtle')
        self.assertEqual(layout(h)['positions']['urn:a']['x'],1)
        self.assertEqual(str(h.value(PROJECT,VIS.parentVersion)),'parent.ttl')
        self.assertEqual(len(clean_graph(h)),1)
if __name__=='__main__':unittest.main(verbosity=2)
