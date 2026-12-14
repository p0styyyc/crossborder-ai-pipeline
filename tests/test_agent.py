import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import agent

def test_intent_routing():
    assert agent.detect_intent("分析广告 ACOS")[0] == "analyze_ads"
    assert agent.detect_intent("generate the ops report")[0] == "ops_report"
    assert agent.detect_intent("帮我选品")[1] == "ProductResearchAgent"

def test_unknown_intent_refuses():
    out = agent.run("write me a poem")
    assert out["status"] == "refused" and out["capabilities"]

def test_spend_actions_flagged_for_human_confirmation():
    out = agent.run("分析广告")
    assert out["validation"]["flag"] == "REQUIRES_HUMAN_CONFIRMATION"

def test_trace_is_returned():
    out = agent.run("生成运营报告")
    assert out["trace"]["plan"] and out["trace"]["agent"] == "ReportingAgent"
