import base64
import io
import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import provider_center as p

class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.req={"schema":1,"type":"404-manual-provider-request","status":"NO_AUTORIZADO_NO_EJECUTADO","requiresExplicitAuthorization":True,"projectId":"p","jobId":"j","revision":1,"quantity":1,"currency":"EUR","budgetCeilingMinorUnits":100,"prompt":"Test"}
        self.job={"id":"j","projectId":"p","revision":1,"width":64,"height":64}
        self.ws={"schema":1,"type":"404-art-workspace","studio":{"projects":[{"id":"p","revisions":[{}]}],"jobs":[self.job]}}
        self.plan=p.prepare(self.req,self.job,"openai","gpt-image-2.6-flare")
        self.confirm="GENERAR "+p.hashlib.sha256(p.canonical({"request":self.req,"payload":self.plan["payload"],"url":self.plan["url"]})).hexdigest()[:12]
        buf=io.BytesIO()
        Image.new("RGBA",(64,64),(1,2,3,255)).save(buf,format="PNG")
        self.response={"data":[{"b64_json":base64.b64encode(buf.getvalue()).decode()}],"usage":{"total_tokens":8,"secret":"omit"}}
    def test_validate(self): self.assertEqual(p.validate(self.req,self.ws),self.job)
    def test_stale(self):
        self.ws["studio"]["projects"][0]["revisions"].append({})
        with self.assertRaises(ValueError): p.validate(self.req,self.ws)
    def test_foreign(self):
        with self.assertRaises(ValueError): p.validate({**self.req,"projectId":"q"},self.ws)
    def test_quantity(self):
        with self.assertRaises(ValueError): p.validate({**self.req,"quantity":2},self.ws)
    def test_url_fixed(self): self.assertEqual(self.plan["url"],"https://api.openai.com/v1/images/generations")
    def test_local(self): self.assertEqual(p.prepare(self.req,self.job,"sd-local",port=7860)["url"],"http://127.0.0.1:7860/sdapi/v1/txt2img")
    def test_local_bad_port(self):
        with self.assertRaises(ValueError): p.prepare(self.req,self.job,"sd-local",port=80)
    def test_bad_model(self):
        with self.assertRaises(ValueError): p.prepare(self.req,self.job,"openai","obsolete")
    def test_decode(self): self.assertEqual(p.decode_image(self.response,"openai")[1:],(64,64))
    def test_bad_base64(self):
        with self.assertRaises(ValueError): p.decode_image({"data":[{"b64_json":"!"}]},"openai")
    def test_no_url_fetch(self):
        with self.assertRaises(ValueError): p.decode_image({"data":[{"url":"https://example.com/image"}]},"openai")
    def test_no_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(p,"transport") as send:
            with self.assertRaises(ValueError): p.execute(self.req,self.job,self.plan,tmp,"no",send)
            send.assert_not_called()
            self.assertEqual(list(pathlib.Path(tmp).iterdir()),[])
    def test_zero_budget(self):
        req={**self.req,"budgetCeilingMinorUnits":0}
        confirm="GENERAR "+p.hashlib.sha256(p.canonical({"request":req,"payload":self.plan["payload"],"url":self.plan["url"]})).hexdigest()[:12]
        with tempfile.TemporaryDirectory() as tmp, patch.object(p,"transport") as send:
            with self.assertRaises(ValueError): p.execute(req,self.job,self.plan,tmp,confirm,send)
            send.assert_not_called()
    def test_success_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder,r=p.execute(self.req,self.job,self.plan,tmp,self.confirm,lambda _:self.response)
            self.assertEqual(r["status"],"GENERADO_PENDIENTE_REVISION")
            self.assertIsNone(r["actualCost"])
            self.assertFalse(r["approved"])
            self.assertFalse(r["budgetEnforced"])
            self.assertEqual(r["usage"],{"total_tokens":8})
            self.assertEqual(p.hashlib.sha256((folder/"candidate.png").read_bytes()).hexdigest(),r["image"]["sha256"])
            self.assertEqual(json.loads((folder/"receipt.json").read_text()),r)
    def test_timeout_no_retry(self):
        calls=[]
        def fail(plan):
            calls.append(plan)
            raise TimeoutError("secret not logged")
        with tempfile.TemporaryDirectory() as tmp:
            folder,r=p.execute(self.req,self.job,self.plan,tmp,self.confirm,fail)
            self.assertEqual(len(calls),1)
            self.assertEqual(r["status"],"FALLO_O_RESULTADO_INCIERTO")
            self.assertNotIn("secret",(folder/"receipt.json").read_text())
    def test_no_redirect(self): self.assertIsNone(p.NoRedirect().redirect_request(None,None,None,None,None,None))
if __name__=="__main__": unittest.main(verbosity=2)
