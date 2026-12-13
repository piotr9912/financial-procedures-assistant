import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from assistant.engine import ProviderError,answer_question,openai_generate,validate_generated
from assistant.evaluate import evaluate
from assistant.retrieval import chunks,retrieve
from assistant.store import add_document,connect,documents,log_query

ROOT=Path(__file__).resolve().parents[1]
TEXT='# Missing SSI\n\n## Investigation\nMissing SSI instructions require static-data validation.\nThe authorized reviewer approves changes.\n'


def corpus():
    with closing(connect(':memory:')) as db:
        add_document(db,'SSI validation',TEXT)
        return documents(db)


class DocumentTests(unittest.TestCase):
    def test_hash_duplicate_content(self):
        with closing(connect(':memory:')) as db:
            first=add_document(db,'One',TEXT)
            second=add_document(db,'Two',TEXT)
            self.assertTrue(first['added']);self.assertFalse(second['added'])
            self.assertEqual(first['id'],second['id'])
            self.assertEqual(len(documents(db)),1)

    def test_document_validation(self):
        with closing(connect(':memory:')) as db:
            for title,content in [('',TEXT),('x',''),('x','\x00'),('x','x'*150001),('x'*121,TEXT),('x',None)]:
                with self.subTest(title=title[:5]):
                    with self.assertRaises(ValueError):
                        add_document(db,title,content)

    def test_line_provenance(self):
        doc=corpus()[0]
        for chunk in chunks(doc):
            self.assertEqual(chunk['text'],'\n'.join(TEXT.splitlines()[chunk['start_line']-1:chunk['end_line']]))
            self.assertLessEqual(chunk['end_line']-chunk['start_line']+1,18)
            self.assertTrue(any(not x.startswith('#') for x in chunk['text'].splitlines()))

    def test_long_document_chunks_bounded(self):
        doc=corpus()[0];doc['content']='\n'.join('line '+str(i) for i in range(50))
        parts=chunks(doc)
        self.assertEqual([p['end_line']-p['start_line']+1 for p in parts],[18,18,14])

    def test_sql_injection_is_data(self):
        with closing(connect(':memory:')) as db:
            add_document(db,"x'); DROP TABLE documents; --",TEXT)
            self.assertEqual(len(documents(db)),1)

    def test_query_trace_and_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            path=str(Path(folder)/'q.db')
            with closing(connect(path)) as db:
                add_document(db,'SSI',TEXT)
                self.assertEqual(log_query(db,'Question','evidence',{'answer':'quoted'}),1)
            with closing(connect(path)) as db:
                self.assertEqual(len(documents(db)),1)
                self.assertEqual(db.execute('SELECT question FROM queries').fetchone()[0],'Question')


class RetrievalTests(unittest.TestCase):
    def test_expected_source(self):
        hits=retrieve(corpus(),'Missing SSI instructions')
        self.assertTrue(hits)
        self.assertIn('Missing SSI',hits[0]['text'])

    def test_unknown_and_empty(self):
        self.assertEqual(retrieve(corpus(),'pizza recipe pineapple'),[])
        self.assertEqual(retrieve(corpus(),'the and'),[])
        self.assertEqual(retrieve([],'missing SSI'),[])

    def test_stable_ranking_and_top_k(self):
        self.assertEqual(retrieve(corpus(),'Missing SSI'),retrieve(corpus(),'Missing SSI'))
        self.assertLessEqual(len(retrieve(corpus(),'Missing SSI',top_k=1)),1)

    def test_polish_aliases(self):
        self.assertTrue(retrieve(corpus(),'Brak instrukcje SSI'))

    def test_regression_evaluation(self):
        result=evaluate()
        self.assertEqual(result['passed'],result['total'])
        self.assertEqual(result['total'],16)


class EngineTests(unittest.TestCase):
    def test_evidence_mode_never_calls_provider(self):
        def fail(*args):
            raise AssertionError('Network must not be used')
        result=answer_question(corpus(),'Missing SSI instructions',generator=fail)
        self.assertTrue(result['evidence_found'])
        self.assertIsNone(result['answerable'])
        self.assertEqual(result['citations'][0]['quote'],result['sources'][0]['text'])

    def test_no_evidence_no_model_call(self):
        with patch('assistant.engine.openai_generate') as provider:
            result=answer_question(corpus(),'pizza pineapple recipe','llm')
        provider.assert_not_called()
        self.assertFalse(result['answerable'])

    def test_question_and_mode_validation(self):
        for question,mode in [('', 'evidence'),('a'*1001,'evidence'),(None,'evidence'),('SSI missing','unknown')]:
            with self.assertRaises(ValueError):
                answer_question(corpus(),question,mode)

    def test_valid_generated_citation(self):
        def generate(question,sources):
            return {'answerable':True,'answer':'Validate SSI with static data.','citations':[{'source_id':sources[0]['source_id'],'quote':'Missing SSI instructions require static-data validation.'}]}
        result=answer_question(corpus(),'Missing SSI instructions','llm',generate)
        self.assertTrue(result['answerable']);self.assertIsNone(result['warning'])

    def test_fabricated_quote_fails_closed(self):
        def generate(question,sources):
            return {'answerable':True,'answer':'Pay immediately','citations':[{'source_id':sources[0]['source_id'],'quote':'Payment without approval is required.'}]}
        result=answer_question(corpus(),'Missing SSI instructions','llm',generate)
        self.assertFalse(result['answerable']);self.assertTrue(result['warning']);self.assertTrue(result['sources'])

    def test_unknown_citation_and_missing_quotes(self):
        sources=retrieve(corpus(),'Missing SSI')
        for citations in [[],[{'source_id':'made-up','quote':TEXT}],[{'source_id':sources[0]['source_id'],'quote':'short'}]]:
            with self.assertRaises(ProviderError):
                validate_generated({'answerable':True,'answer':'Answer','citations':citations},sources)

    def test_model_abstention_discards_unsupported_answer(self):
        result=validate_generated({'answerable':False,'answer':'Invented policy','citations':[]},[])
        self.assertNotIn('Invented',result['answer'])

    def test_missing_configuration(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(ProviderError):
                openai_generate('SSI',[])

    def test_provider_request_schema_and_private_key(self):
        response={'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps({'answerable':False,'answer':'unknown','citations':[]})}]}]}
        with patch.dict(os.environ,{'OPENAI_API_KEY':'test-not-a-real-key','OPENAI_MODEL':'test-model'}),patch('urllib.request.urlopen',return_value=io.BytesIO(json.dumps(response).encode())) as send:
            result=openai_generate('SSI',[])
        request=send.call_args.args[0];payload=json.loads(request.data)
        self.assertEqual(request.full_url,'https://api.openai.com/v1/responses')
        self.assertFalse(payload['store'])
        self.assertEqual(payload['text']['format']['type'],'json_schema')
        self.assertNotIn('test-not-a-real-key',request.data.decode())
        self.assertFalse(result['answerable'])

    def test_provider_error_does_not_leak_body(self):
        error=urllib.error.HTTPError('https://api.openai.com/v1/responses',401,'bad',{},io.BytesIO(b'sensitive body'))
        with patch.dict(os.environ,{'OPENAI_API_KEY':'secret','OPENAI_MODEL':'test-model'}),patch('urllib.request.urlopen',side_effect=error):
            with self.assertRaises(ProviderError) as ctx:
                openai_generate('SSI',[])
        self.assertNotIn('sensitive',str(ctx.exception));self.assertIn('401',str(ctx.exception))


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));cls.port=sock.getsockname()[1]
        cls.folder=tempfile.TemporaryDirectory();cls.base=f'http://127.0.0.1:{cls.port}'
        cls.process=subprocess.Popen([sys.executable,'-m','assistant','--db',str(Path(cls.folder.name)/'http.db'),'serve','--demo','--port',str(cls.port)],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        for _ in range(60):
            try:
                urllib.request.urlopen(cls.base+'/api/documents',timeout=1).close();return
            except OSError:
                if cls.process.poll() is not None:
                    raise RuntimeError(cls.process.stderr.read().decode())
                time.sleep(.05)
        cls.process.terminate();cls.process.wait(timeout=5)
        raise RuntimeError('Startup timeout')

    @classmethod
    def tearDownClass(cls):
        cls.process.terminate();cls.process.wait(timeout=5);cls.process.stderr.close();cls.folder.cleanup()

    def post(self,path,data,extra=None):
        req=urllib.request.Request(self.base+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json',**(extra or {})})
        with urllib.request.urlopen(req) as res:
            return json.load(res)

    def test_utf8_dashboard(self):
        with urllib.request.urlopen(self.base) as res:
            self.assertIn('charset=utf-8',res.headers['Content-Type'])
            self.assertIn('Financial Procedures Assistant',res.read().decode('utf-8'))

    def test_document_upload_and_query(self):
        data=self.post('/api/documents',{'title':'Unique training','content':'# UniqueTest\n\nUniqueTest zebra approvals require a second review.'})
        self.assertTrue(data['added'])
        result=self.post('/api/ask',{'question':'UniqueTest zebra approvals'})
        self.assertTrue(result['evidence_found']);self.assertGreater(result['query_id'],0)

    def test_cloud_consent_required(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post('/api/ask',{'question':'Missing SSI instructions','mode':'llm'})
        self.assertEqual(ctx.exception.code,400)

    def test_cross_origin_denied(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post('/api/ask',{'question':'Missing SSI instructions'},{'Origin':'https://example.com'})
        self.assertEqual(ctx.exception.code,403)

    def test_invalid_request_400(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post('/api/ask',{'question':None})
        self.assertEqual(ctx.exception.code,400)


if __name__=='__main__':
    unittest.main()
