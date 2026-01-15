"""
完整流程测试 - 不使用Web界面
直接测试从Reddit抓取到LLM分析的完整流程
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from agents.orchestrator import OrchestratorAgent
from agents.config import ConfigManager
from agents.context_store import ContextStore
from agents.logging_config import setup_logging
from mcp_servers.reddit_server import RedditMCPServer
from mcp_servers.llm_server import create_llm_mcp_server
from mcp_servers.storage_server import create_storage_mcp_server


async def test_full_flow():
    """测试完整流程"""
    print("=" * 60)
    print("开始测试完整流程")
    print("=" * 60)
    
    # 1. 初始化配置
    print("\n[1/6] 初始化配置...")
    config = ConfigManager()
    setup_logging(log_level='INFO')
    context_store = ContextStore()
    
    # 获取配置
    llm_config = config.get_llm_config()
    reddit_cookies = config.get('mcp.reddit.cookies', '')
    
    print(f"  ✓ LLM模型: {llm_config.model_name}")
    print(f"  ✓ API Base URL: {llm_config.base_url}")
    print(f"  ✓ API Key: {llm_config.api_key[:20]}...")
    
    # 2. 启动 MCP 服务器
    print("\n[2/6] 启动 MCP 服务器...")
    reddit_server = RedditMCPServer(
        user_agent=config.get('mcp.reddit.user_agent', 'Mozilla/5.0'),
        cookies=reddit_cookies
    )
    await reddit_server.start()
    print("  ✓ Reddit 服务器已启动")
    
    llm_server = await create_llm_mcp_server(
        llm_config.api_key, 
        llm_config.base_url,
        llm_config.model_name
    )
    print("  ✓ LLM 服务器已启动")
    
    storage_server = await create_storage_mcp_server("agent_context/checkpoints")
    print("  ✓ Storage 服务器已启动")
    
    mcp_clients = {
        "reddit": reddit_server,
        "llm": llm_server,
        "storage": storage_server
    }
    
    # 3. 测试 LLM 连接
    print("\n[3/6] 测试 LLM API 连接...")
    test_result = await llm_server.test_connection()
    if test_result["success"]:
        print(f"  ✓ LLM API 连接成功")
        print(f"    响应时间: {test_result['execution_time']:.2f}秒")
    else:
        print(f"  ✗ LLM API 连接失败: {test_result['message']}")
        return
    
    # 4. 测试 Reddit 抓取
    print("\n[4/6] 测试 Reddit 数据抓取...")
    test_keyword = "ai tools"
    search_result = await reddit_server.call_tool(
        "search_posts",
        keyword=test_keyword,
        limit=5
    )
    
    if search_result.get("success"):
        posts = search_result.get("posts", [])
        print(f"  ✓ 成功抓取 {len(posts)} 个帖子")
        if posts:
            print(f"    示例: {posts[0]['title'][:50]}...")
    else:
        print(f"  ✗ Reddit 抓取失败: {search_result.get('error')}")
        return
    
    # 5. 测试 LLM 分析单个帖子
    print("\n[5/6] 测试 LLM 分析单个帖子...")
    if posts:
        test_post = posts[0]
        prompt = f"""
分析以下Reddit帖子，判断它是否与"ai tools"相关，并提取关键信息。

标题: {test_post['title']}
内容: {test_post.get('selftext', '')[:200]}

请以JSON格式返回:
{{
    "relevant": true/false,
    "sentiment": "positive/negative/neutral",
    "key_points": ["要点1", "要点2"]
}}
"""
        
        analysis_result = await llm_server.call_tool(
            "generate_text",
            prompt=prompt,
            max_tokens=500
        )
        
        if analysis_result["success"]:
            print(f"  ✓ LLM 分析成功")
            print(f"    响应长度: {len(analysis_result['text'])} 字符")
            print(f"    响应时间: {analysis_result['execution_time']:.2f}秒")
            print(f"    响应内容预览: {analysis_result['text'][:150]}...")
        else:
            print(f"  ✗ LLM 分析失败: {analysis_result.get('error')}")
            return
    
    # 6. 运行完整验证流程（快速模式）
    print("\n[6/6] 运行完整验证流程（快速模式）...")
    orchestrator = OrchestratorAgent(config, context_store, mcp_clients)
    await orchestrator.start()
    
    business_idea = "ai tools"
    print(f"  业务创意: {business_idea}")
    print(f"  模式: 快速模式（1关键词 × 1页 × 5评论）")
    print(f"  开始执行...")
    
    result = await orchestrator.execute(
        task="validate_business_idea",
        context={},
        business_idea=business_idea,
        keyword_count=1,
        pages_per_keyword=1,
        comments_per_post=5,
        report_format="html",
        use_user_input_as_keyword=True
    )
    
    # 清理资源
    await orchestrator.stop()
    await reddit_server.stop()
    await llm_server.stop()
    await storage_server.stop()
    
    # 7. 显示结果
    print("\n" + "=" * 60)
    print("测试结果")
    print("=" * 60)
    
    if result.success:
        print("✓ 验证流程执行成功！")
        print(f"  执行时间: {result.execution_time:.2f}秒")
        
        # 提取报告路径
        step_results = result.data.get("step_results", {})
        report_data = step_results.get("generate_report", {}).get("data", {})
        report_path = report_data.get("saving", {}).get("path", "")
        
        if report_path:
            print(f"  报告路径: {report_path}")
        
        # 提取关键信息
        analysis_data = step_results.get("combined_analysis", {}).get("data", {})
        analysis = analysis_data.get("analysis", {})
        
        if analysis:
            print(f"  总体评分: {analysis.get('overall_score', 'N/A')}")
            print(f"  市场验证摘要: {analysis.get('market_validation_summary', 'N/A')[:100]}...")
    else:
        print(f"✗ 验证流程失败: {result.error}")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    asyncio.run(test_full_flow())
