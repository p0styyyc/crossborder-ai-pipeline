import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

def test_all_mcp_tools_register():
    """Regression: tools defined after `mcp.run()` never register when the
    server is run directly. All 13 tools must be listed."""
    import mcp_server
    tools = asyncio.run(mcp_server.mcp.list_tools())
    names = {t.name for t in tools}
    assert names == {
        "screen_products", "analyze_ads", "generate_listing", "ops_report",
        "optimize_keywords", "check_main_image", "ingest_amazon_ads",
        "ingest_amazon_sales", "generate_copy", "interpret_report",
        "rag_search", "rag_answer", "run_agent",
    }
