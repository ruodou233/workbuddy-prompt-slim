import sys
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
import json

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import deep


class TestDeep(unittest.TestCase):
    def test_exact(self):
        line = "- **Everything in between.** If it's a real task a capable person could do at a computer, you can probably do it. Don't sell yourself short."
        self.assertEqual(deep.compact(line),'')
        self.assertEqual(deep.compact(line+' NEW'),line+' NEW')
        self.assertEqual(deep.compact('{{ isGitRepo }}\n'+line),'{{ isGitRepo }}\n')
        for value in deep.RULES.values():
            self.assertEqual(deep.compact(value),value)

    def test_inventory(self):
        with tempfile.TemporaryDirectory() as t:
            ctx = deep.slim.Ctx(SimpleNamespace(bundle=t+'/bundle',home=t+'/home'))
            style = ctx.bundle/'resources/templates/style/demo.md'
            style.parent.mkdir(parents=True)
            style.write_text('private text')
            def put(path,name,text):
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(json.dumps(dict(prompts=[dict(name=name,template=text)])))
            put(ctx.product_json,'main','a')
            put(ctx.cache_dir/'acc-product-config-v3.json','main','b')
            put(ctx.cache_dir/'conversation-product-spill/privateID.json','extra','c')
            before = deep.inventory(ctx)
            self.assertEqual(before['variants'],['main'])
            self.assertEqual(before['extra'],['extra'])
            self.assertNotIn('private',json.dumps(before))
            style.write_text('updated')
            put(ctx.product_json,'main','d')
            self.assertEqual(deep.compare(before,deep.inventory(ctx))['changed'],
                             ['bundle/resources/templates/style/demo.md','json/product.json/main'])
            ctx.product_json.write_text('{')
            self.assertEqual(deep.inventory(ctx)['errors'],1)
