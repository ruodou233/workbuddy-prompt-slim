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

    def test_unreviewed_context(self):
        self.assertFalse(deep.reviewed({'workbuddy-prompt.tpl': ('changed', 'new')}))
        self.assertFalse(deep.reviewed({'new.tpl': ('changed', 'new')}))

    def test_auto_replay_version(self):
        import plistlib
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = root/'Resources'/'app.asar.unpacked'
            args = ['--bundle',str(bundle),'--home',str(root/'home'),
                    'apply','--profile',str(root/'profile'),'--require-version','--dry-run']
            profile = root/'profile'
            profile.mkdir()
            self.assertEqual(deep.slim.main(args),4)
            (root/'Info.plist').write_bytes(plistlib.dumps(dict(CFBundleShortVersionString='2')))
            for v, rc in [('1',4), ('2',0)]:
                (profile/'meta.json').write_text(json.dumps(dict(app_version=v)))
                self.assertEqual(deep.slim.main(args),rc)
