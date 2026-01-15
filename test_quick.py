"""
快速测试 - 只测试3个帖子
"""

import asyncio
import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from agents.orchestrator import OrchestratorAgent
from agents.config import ConfigManager
from agents.context_store import ContextStore
from agents.logging_config import setup_logging
from mcp_servers.reddit_server import RedditMCPServer
from mcp_servers.llm_server import create_llm_mcp_server
from mcp_servers.storage_server import create_storage_mcp_server


async def test_quick():
    """快速测试 - 只分析3个帖子"""
    print("=" * 60)
    print("快速测试 - 只分析3个帖子")
    print("=" * 60)
    
    # 初始化
    config = ConfigManager()
    setup_logging(log_level='INFO')
    context_store = ContextStore()
    
    llm_config = config.get_llm_config()
    reddit_cookies = config.get('mcp.reddit.cookies', '')
    
    print(f"\n配置:")
    print(f"  模型: {llm_config.model_name}")
    print(f"  Base URL: {llm_config.base_url}")
    
    # 启动服务器
    print("\n启动服务器...")
    reddit_server = RedditMCPServer(
        user_agent=config.get('mcp.reddit.user_agent', 'Mozilla/5.0'),
        cookies=reddit_cookies
    )
    await reddit_server.start()
    
    llm_server = await create_llm_mcp_server(
        llm_config.api_key, 
        llm_config.base_url,
        llm_config.model_name
    )
    
    storage_server = await create_storage_mcp_server("agent_context/checkpoints")
    
    mcp_clients = {
        "reddit": reddit_server,
        "llm": llm_server,
        "storage": storage_server
    }
    
    # 创建编排器
    print("\n创建编排器...")
    orchestrator = OrchestratorAgent(config, context_store, mcp_clients)
    await orchestrator.start()
    
    # 临时修改配置：只分析3个帖子
    import os
    os.environ['ANALYZER_MAX_POSTS'] = '3'
    
    business_idea = "ai tools"
    print(f"\n开始验证: {business_idea}")
    print(f"模式: 超快速（1关键词 × 1页 × 3评论 × 只分析3个帖子）\n")
    
    result = await orchestrator.execute(
        task="validate_business_idea",
        context={},
        business_idea=business_idea,
        keyword_count=1,
        pages_per_keyword=1,
        comments_per_post=3,
        report_format="html",
        use_user_input_as_keyword=True
    )
    
    # 清理
    await orchestrator.stop()
    await reddit_server.stop()
    await llm_server.stop()
    await storage_server.stop()
    
    # 结果
    print("\n" + "=" * 60)
    if result.success:
        print("✓ 测试成功！")
        print(f"  执行时间: {result.execution_time:.2f}秒")
        
        step_results = result.data.get("step_results", {})
        report_data = step_results.get("generate_report", {}).get("data", {})
        report_path = report_data.get("saving", {}).get("path", "")
        
        if report_path:
            print(f"  报告: {report_path}")
        
        analysis_data = step_results.get("combined_analysis", {}).get("data", {})
        analysis = analysis_data.get("analysis", {})
        
        if analysis:
            print(f"  评分: {analysis.get('overall_score', 'N/A')}")
    else:
        print(f"✗ 测试失败: {result.error}")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_quick())
