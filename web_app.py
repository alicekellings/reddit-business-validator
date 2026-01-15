"""
业务创意验证系统 - Web 界面
使用 Flask 提供 Web UI
"""

import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file
from threading import Thread
import sys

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


app = Flask(__name__)

# 全局状态
current_task = {
    "running": False,
    "progress": 0,
    "message": "等待开始...",
    "result": None,
    "error": None
}


async def run_validation(business_idea, keyword_count, pages_per_keyword, comments_per_post, use_fast_mode):
    """执行验证任务"""
    global current_task
    
    try:
        # 初始化配置
        config = ConfigManager()
        setup_logging(log_level='INFO')
        context_store = ContextStore()
        
        # 获取配置
        llm_config = config.get_llm_config()
        reddit_cookies = config.get('mcp.reddit.cookies', '')
        
        current_task["message"] = "初始化系统..."
        current_task["progress"] = 5
        
        # 启动 MCP 服务器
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
        
        current_task["message"] = "系统初始化完成"
        current_task["progress"] = 10
        
        # 创建编排器
        orchestrator = OrchestratorAgent(config, context_store, mcp_clients)
        await orchestrator.start()
        
        # 设置进度回调 - 改进版本，显示更清晰的阶段
        def progress_callback(update):
            # 根据不同步骤分配进度区间
            step = update.step
            base_progress = 10
            
            if step == "scrape_data" or "scraping" in step:
                # 数据抓取: 10-30%
                current_task["progress"] = base_progress + int(update.progress * 20)
                current_task["message"] = f"📥 抓取Reddit数据: {update.message}"
            elif step == "analyzing_posts" or "analyze_posts" in step:
                # 帖子分析: 30-70%
                current_task["progress"] = 30 + int(update.progress * 40)
                current_task["message"] = f"🔍 分析帖子内容: {update.message}"
            elif step == "analyze_comments" in step or "tag" in step:
                # 评论标签分析: 70-85%
                current_task["progress"] = 70 + int(update.progress * 15)
                current_task["message"] = f"🏷️ 分析评论标签: {update.message}"
            elif step == "combined_analysis" in step:
                # 综合分析: 85-95%
                current_task["progress"] = 85 + int(update.progress * 10)
                current_task["message"] = f"📊 生成综合分析: {update.message}"
            elif step == "generate_report" in step or "report" in step:
                # 生成报告: 95-100%
                current_task["progress"] = 95 + int(update.progress * 5)
                current_task["message"] = f"📝 生成报告: {update.message}"
            else:
                # 其他步骤
                current_task["progress"] = base_progress + int(update.progress * 90)
                current_task["message"] = update.message
        
        orchestrator.set_progress_callback(progress_callback)
        
        current_task["message"] = f"开始验证: {business_idea}"
        current_task["progress"] = 15
        
        # 执行验证
        result = await orchestrator.execute(
            task="validate_business_idea",
            context={},
            business_idea=business_idea,
            keyword_count=keyword_count,
            pages_per_keyword=pages_per_keyword,
            comments_per_post=comments_per_post,
            report_format="html",
            use_user_input_as_keyword=use_fast_mode
        )
        
        # 清理资源
        await orchestrator.stop()
        await reddit_server.stop()
        await llm_server.stop()
        await storage_server.stop()
        
        # 处理结果
        if result.success:
            current_task["progress"] = 100
            current_task["message"] = "验证完成！"
            
            # 提取报告路径
            step_results = result.data.get("step_results", {})
            report_data = step_results.get("generate_report", {}).get("data", {})
            report_path = report_data.get("saving", {}).get("path", "")
            
            # 只提取文件名，不要完整路径
            if report_path:
                from pathlib import Path
                report_filename = Path(report_path).name
            else:
                report_filename = ""
            
            # 提取关键信息
            analysis_data = step_results.get("combined_analysis", {}).get("data", {})
            analysis = analysis_data.get("analysis", {})
            
            current_task["result"] = {
                "success": True,
                "report_path": report_filename,  # 只返回文件名
                "score": analysis.get("overall_score", "N/A"),
                "summary": analysis.get("market_validation_summary", ""),
                "execution_time": result.execution_time
            }
        else:
            current_task["error"] = result.error
            current_task["message"] = f"验证失败: {result.error}"
            
    except Exception as e:
        current_task["error"] = str(e)
        current_task["message"] = f"发生错误: {str(e)}"
        current_task["progress"] = 0
    finally:
        current_task["running"] = False


def run_async_task(business_idea, keyword_count, pages_per_keyword, comments_per_post, use_fast_mode):
    """在新线程中运行异步任务"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(
        run_validation(business_idea, keyword_count, pages_per_keyword, comments_per_post, use_fast_mode)
    )
    loop.close()


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/start', methods=['POST'])
def start_validation():
    """开始验证"""
    global current_task
    
    if current_task["running"]:
        return jsonify({"error": "已有任务正在运行"}), 400
    
    data = request.json
    business_idea = data.get('business_idea', '').strip()
    
    if not business_idea:
        return jsonify({"error": "业务创意不能为空"}), 400
    
    # 获取参数
    use_fast_mode = data.get('fast_mode', True)
    keyword_count = 1 if use_fast_mode else 3
    pages_per_keyword = 1 if use_fast_mode else 2
    comments_per_post = 5 if use_fast_mode else 20
    
    # 重置状态
    current_task = {
        "running": True,
        "progress": 0,
        "message": "准备开始...",
        "result": None,
        "error": None
    }
    
    # 在后台线程运行
    thread = Thread(
        target=run_async_task,
        args=(business_idea, keyword_count, pages_per_keyword, comments_per_post, use_fast_mode)
    )
    thread.daemon = True
    thread.start()
    
    return jsonify({"success": True, "message": "任务已启动"})


@app.route('/api/status')
def get_status():
    """获取当前状态"""
    return jsonify(current_task)


@app.route('/api/report/<path:filename>')
def get_report(filename):
    """获取报告文件"""
    report_path = Path("reports") / filename
    if report_path.exists():
        return send_file(report_path)
    return jsonify({"error": "报告不存在"}), 404


@app.route('/api/reports')
def list_reports():
    """列出所有报告"""
    reports_dir = Path("reports")
    if not reports_dir.exists():
        return jsonify([])
    
    reports = []
    for file in reports_dir.glob("*.html"):
        reports.append({
            "name": file.name,
            "size": file.stat().st_size,
            "created": datetime.fromtimestamp(file.stat().st_ctime).strftime("%Y-%m-%d %H:%M:%S")
        })
    
    # 按创建时间倒序
    reports.sort(key=lambda x: x["created"], reverse=True)
    return jsonify(reports)


if __name__ == '__main__':
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║         业务创意验证系统 - Web 界面                              ║
║         Business Idea Validator - Web UI                     ║
║                                                              ║
║         访问地址: http://localhost:5000                        ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)
    # 支持Railway动态端口
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port, threaded=True)
