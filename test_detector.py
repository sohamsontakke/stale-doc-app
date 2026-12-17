import detector


def test_offline_demo():
    results = detector.run("demo")
    flagged = {r["name"] for r in results if not r["ok"]}
    assert flagged == {"start_server", "settings.yaml", "DEMO_API_KEY"}


class FakeLLM:
    def with_structured_output(self, schema):
        self.schema = schema
        return self

    def invoke(self, prompt):
        if self.schema is detector.Claims:
            return detector.Claims(items=[detector.Claim(kind="code", name="start_server", line="x")])
        return detector.Verdicts(items=[detector.Verdict(id=0, verdict="fine", reason="test", fix="")])


def test_llm_can_clear_a_flag():
    assert detector.run("demo", FakeLLM())[0]["verdict"] == "fine"
