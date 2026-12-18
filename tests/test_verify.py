"""离线构造应用包、缓存与生成记录。运行不依赖 WorkBuddy 或 Node。"""
import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("slim", Path(__file__).resolve().parents[1] / "scripts/slim.py")
slim = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(slim)


class VerifyTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.bundle, self.home, self.profile = root / "bundle", root / "home", root / "profile"
        self.file = self.bundle / "resources/templates/workbuddy-ask-prompt.tpl"
        self.trace = self.home / "traces/day/data.jsonl"
        slim.write_text(self.file, "{{ field }}")
        slim.write_text(self.profile / "required.txt", "field\n")
        os.utime(self.file, (100, 100))
        self.args = ["--bundle", str(self.bundle), "--home", str(self.home), "verify", "--profile", str(self.profile)]

    def verify(self, expected=0, human=False):
        out = io.StringIO()
        with patch.object(slim, "find_node", return_value=None), contextlib.redirect_stdout(out):
            self.assertEqual(slim.main(self.args + ([] if human else ["--json"])), expected)
        return out.getvalue() if human else json.loads(out.getvalue())

    @staticmethod
    def generation(start="2020-01-01T00:00:00Z", content="sample secret", **kw):
        msg = [{"role": "system", "content": content}]
        return {"name": "generation", "toolInput": json.dumps(msg), "startedAt": start, **kw}

    def traces(self, *spans):
        slim.write_text(self.trace, "\n".join(json.dumps({"span": s}) for s in spans))

    def test_empty_trace_and_default_text(self):
        slim.write_text(self.trace, '{"span": null}\ninvalid\n')
        self.assertIsNone(self.verify()["sample"])
        self.assertIn("结果: 全部通过", self.verify(human=True))

    def test_invalid_template_and_missing_reference(self):
        slim.write_text(self.file, '{% if field %}{% include "absent.md" %}')
        d = self.verify(1)
        self.assertEqual(d["compile"], {"engine": "tags", "total": 1, "failed": 1, "broken_includes": 1})
        self.assertIn("有 1 项未通过", self.verify(1, human=True))

    def test_lost_variable_and_renamed_file(self):
        slim.write_text(self.file, "{{ newField }}")
        slim.write_text(self.profile / "bundle/resources/templates/old.tpl", "{{ field }}")
        d = self.verify(1)
        self.assertEqual(d["required"]["missing"], ["field"])
        self.assertEqual(d["config"]["missing"], ["bundle/resources/templates/old.tpl"])
        self.assertEqual(len(d["config"]["unreviewed"]), 1)

    def test_stale_truncated_sample_has_separate_complete_time_and_no_body(self):
        old = self.generation("1970-01-01T00:00:05Z")
        latest = self.generation("1970-01-01T08:00:06+08:00")
        latest["toolInput"] = latest["toolInput"][:-1]
        self.traces(latest, old)
        d = self.verify()
        self.assertTrue(d["sample"]["stale"])
        self.assertTrue(d["sample"]["truncated"])
        self.assertEqual(d["sample"]["latest_complete_at"], old["startedAt"])
        self.assertNotIn("sample secret", str(d))

    def test_flagged_input_or_output_truncation(self):
        for field, truncated in [("toolInput", True), ("toolOutput", False)]:
            self.traces(self.generation(attributes={"tracePayloadTruncated": True, "tracePayloadTruncatedFields": [field]}))
            sample = self.verify()["sample"]
            self.assertIs(sample["truncated"], truncated)
            self.assertIs(sample["stale"], False)

    def test_malformed_time_and_empty_system_message(self):
        self.traces(self.generation("bad", content=""))
        sample = self.verify()["sample"]
        self.assertIsNone(sample["stale"])
        self.assertIsNone(sample["system_chars"])
        self.assertIsNone(sample["started_at"])

    def test_utility_parent_recorded_later_and_marker_exit(self):
        self.traces(self.generation(content=slim.DEFAULT_MARKERS[0]),
                    self.generation("2021-01-01T00:00:00Z", parentId="parent"),
                    {"spanId": "parent", "name": "contentAnalyzer"})
        self.assertEqual(self.verify(1)["sample"]["marker_hits"], [0])

    def test_plan_guard_counts_each_live_source_not_history(self):
        good = "isSubAgent planFilePath must not make any edits"
        def product(path, value):
            slim.write_text(path, json.dumps({"prompts": [{"name": "system-reminder-planmode", "template": value}]}))
        product(self.bundle/"cli/product.json", good)
        product(self.home/"cache/acc-product-config-v3-test.json", "missing branch")
        product(self.home/"cache/conversation-product-spill/stale.json", good)
        self.assertEqual(self.verify()["plan_guard"], {"checked": 2, "with_guard": 1})

    def test_mode_specific_includes_do_not_pool_cache_or_conditional_content(self):
        prefix = slim._PLUGIN
        src = prefix + "welcomemode/work/prompt.tpl"
        templates = {
            src: """{% if workMode == "ask" %}read-only tools{% elif workMode == "plan" %}
                     {% include "interactionmode-plan/fragments/tool-use.md" %}
                     {% else %}{% include "prompt-common/fragments/agent-skills.md" %}{% endif %}
                     {% if feature %}{{ ClawMemory_1 }}{% endif %}{# {{ ClawMemory_2 }} #}
                     {% include dynamic %}""",
            prefix + "interactionmode/plan/fragments/tool-use.md": "<tool_use>",
            "cache/prompt-common/fragments/agent-skills.md": "Skill tool's catalog",
        }
        ask = slim.entry_evidence(templates, src, "ask")
        self.assertEqual(ask["present"], ["read_only"])
        self.assertEqual(ask["conditional"], ["ClawMemory_1"])
        self.assertEqual(ask["unresolved"], ["dynamic"])
        self.assertEqual(slim.entry_evidence(templates, src, "plan")["present"], ["tools"])
        self.assertFalse(slim.entry_evidence(templates, src, "craft")["present"])
        templates[prefix + "prompt-common/fragments/agent-skills.md"] = "Skill tool's catalog"
        self.assertEqual(slim.entry_evidence(templates, src, "expert")["present"], ["skills"])


if __name__ == "__main__":
    unittest.main()
