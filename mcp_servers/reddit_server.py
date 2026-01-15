"""
Reddit MCP 服务器

使用 Reddit RSS API 和 JSON API（无需申请 User API）
支持：
1. RSS API - 搜索和获取帖子
2. JSON API - 获取评论和详细信息
"""

import logging
import time
import asyncio
import aiohttp
import feedparser
from typing import Dict, Any, List, Optional
from datetime import datetime
from urllib.parse import quote_plus

from models.business_models import RedditPostModel, RedditCommentModel
from agents.logging_config import RequestLogger


logger = logging.getLogger("mcp.reddit_server")


# ============================================================================
# Reddit RSS/JSON API Client (无需申请 User API)
# ============================================================================

class RedditRSSClient:
    """
    Reddit RSS/JSON API 客户端
    
    使用公开的 RSS 和 JSON API，无需申请 User API
    """

    def __init__(self, user_agent: str = "Mozilla/5.0", cookies: str = ""):
        """
        初始化客户端

        Args:
            user_agent: 用户代理字符串
            cookies: Reddit Cookie 字符串（可选，用于避免被反爬虫阻止）
        """
        self.user_agent = user_agent
        self.cookies = cookies
        self.base_url = "https://www.reddit.com"
        self.request_logger = RequestLogger(logger)
        self.session = None

    async def _ensure_session(self):
        """确保 aiohttp session 存在"""
        if self.session is None:
            headers = {
                "User-Agent": self.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                "Accept-Encoding": "gzip, deflate, br",
                "DNT": "1",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1"
            }
            
            # 如果提供了 Cookie，添加到 headers
            if self.cookies:
                headers["Cookie"] = self.cookies
            
            self.session = aiohttp.ClientSession(headers=headers)

    async def close(self):
        """关闭 session"""
        if self.session:
            await self.session.close()
            self.session = None

    async def search_submissions(
        self,
        query: str,
        sort: str = "relevance",
        time_filter: str = "all",
        limit: int = 100,
        subreddit: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        搜索Reddit帖子（使用 JSON API）

        Args:
            query: 搜索关键词
            sort: 排序方式 (relevance/hot/top/new/comments)
            time_filter: 时间范围 (all/hour/day/week/month/year)
            limit: 返回结果数量
            subreddit: 子版块名称（None表示全站搜索）

        Returns:
            帖子数据列表
        """
        await self._ensure_session()
        
        # 构建搜索 URL
        if subreddit:
            search_url = f"{self.base_url}/r/{subreddit}/search.json"
        else:
            search_url = f"{self.base_url}/search.json"

        params = {
            "q": query,
            "sort": sort,
            "t": time_filter,
            "limit": min(limit, 100),  # Reddit API 单次最多返回 100 条
            "restrict_sr": "on" if subreddit else "off"
        }

        # 记录请求日志
        self.request_logger.log_request(
            api_name="Reddit.JSON",
            method="GET",
            url=search_url,
            params=params
        )

        start_time = time.time()

        try:
            async with self.session.get(search_url, params=params) as response:
                duration_ms = (time.time() - start_time) * 1000
                
                if response.status != 200:
                    error_text = await response.text()
                    self.request_logger.log_response(
                        api_name="Reddit.JSON",
                        status=response.status,
                        error=error_text,
                        duration_ms=duration_ms
                    )
                    raise Exception(f"Reddit API error: {response.status} - {error_text}")

                data = await response.json()
                
                # 提取帖子数据
                submissions = []
                if "data" in data and "children" in data["data"]:
                    for child in data["data"]["children"]:
                        if child["kind"] == "t3":  # t3 = Link/Post
                            submissions.append(child["data"])

                self.request_logger.log_response(
                    api_name="Reddit.JSON",
                    status=200,
                    body={"submissions_count": len(submissions), "query": query},
                    duration_ms=duration_ms
                )

                return submissions

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            self.request_logger.log_response(
                api_name="Reddit.JSON",
                error=str(e),
                duration_ms=duration_ms
            )
            raise

    async def get_submission_comments(
        self,
        submission_id: str,
        subreddit: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        获取帖子的评论（使用 JSON API）

        Args:
            submission_id: 帖子ID
            subreddit: 子版块名称
            limit: 最大评论数

        Returns:
            评论数据列表
        """
        await self._ensure_session()
        
        # 构建评论 URL
        comments_url = f"{self.base_url}/r/{subreddit}/comments/{submission_id}.json"
        params = {"limit": limit}

        # 记录请求日志
        self.request_logger.log_request(
            api_name="Reddit.JSON",
            method="GET",
            url=comments_url,
            params=params
        )

        start_time = time.time()

        try:
            async with self.session.get(comments_url, params=params) as response:
                duration_ms = (time.time() - start_time) * 1000
                
                if response.status != 200:
                    error_text = await response.text()
                    self.request_logger.log_response(
                        api_name="Reddit.JSON",
                        status=response.status,
                        error=error_text,
                        duration_ms=duration_ms
                    )
                    raise Exception(f"Reddit API error: {response.status} - {error_text}")

                data = await response.json()
                
                # 提取评论数据
                comments = []
                if len(data) > 1 and "data" in data[1] and "children" in data[1]["data"]:
                    comments = self._flatten_comments(data[1]["data"]["children"], limit)

                self.request_logger.log_response(
                    api_name="Reddit.JSON",
                    status=200,
                    body={"comments_count": len(comments), "submission_id": submission_id},
                    duration_ms=duration_ms
                )

                return comments

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            self.request_logger.log_response(
                api_name="Reddit.JSON",
                error=str(e),
                duration_ms=duration_ms
            )
            raise

    def _flatten_comments(
        self,
        comment_tree: List[Dict],
        limit: int,
        depth: int = 0
    ) -> List[Dict[str, Any]]:
        """
        递归展开评论树

        Args:
            comment_tree: 评论树
            limit: 最大评论数
            depth: 当前深度

        Returns:
            扁平化的评论列表
        """
        comments = []
        
        for item in comment_tree:
            if len(comments) >= limit:
                break
                
            if item["kind"] == "t1":  # t1 = Comment
                comment_data = item["data"]
                comment_data["depth"] = depth
                comments.append(comment_data)
                
                # 递归处理回复
                if "replies" in comment_data and comment_data["replies"]:
                    if isinstance(comment_data["replies"], dict):
                        replies = comment_data["replies"].get("data", {}).get("children", [])
                        comments.extend(
                            self._flatten_comments(replies, limit - len(comments), depth + 1)
                        )
        
        return comments


# ============================================================================
# Reddit MCP Server
# ============================================================================


class RedditMCPServer:
    """
    Reddit MCP 服务器

    提供工具:
    - search_posts: 搜索帖子
    - get_post_comments: 获取评论
    - batch_get_comments: 批量获取评论
    
    使用 Reddit RSS/JSON API，无需申请 User API
    """

    def __init__(
        self,
        user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        request_delay: float = 1.0,
        cookies: str = "",
        # 保留这些参数以兼容旧代码，但不再使用
        client_id: str = "",
        client_secret: str = ""
    ):
        """
        初始化 Reddit MCP 服务器

        Args:
            user_agent: 用户代理字符串
            request_delay: 请求延迟(秒)
            cookies: Reddit Cookie 字符串（可选）
            client_id: (已废弃) 保留以兼容旧代码
            client_secret: (已废弃) 保留以兼容旧代码
        """
        self.user_agent = user_agent
        self.request_delay = request_delay
        self.cookies = cookies
        self._client = None

        logger.info("Reddit MCP Server initialized (using RSS/JSON API)")

    async def start(self):
        """启动服务器"""
        self._client = RedditRSSClient(
            user_agent=self.user_agent,
            cookies=self.cookies
        )
        logger.info("Reddit MCP Server started")

    async def stop(self):
        """停止服务器"""
        if self._client:
            await self._client.close()
        self._client = None
        logger.info("Reddit MCP Server stopped")

    # ========================================================================
    # MCP 工具实现
    # ========================================================================

    async def call_tool(self, tool_name: str, **kwargs) -> Any:
        """
        调用工具

        Args:
            tool_name: 工具名称
            **kwargs: 工具参数

        Returns:
            工具执行结果
        """
        if tool_name == "search_posts":
            return await self.search_posts(**kwargs)
        elif tool_name == "get_post_comments":
            return await self.get_post_comments(**kwargs)
        elif tool_name == "batch_get_comments":
            return await self.batch_get_comments(**kwargs)
        else:
            raise ValueError(f"Unknown tool: {tool_name}")

    async def search_posts(
        self,
        keyword: str,
        sort: str = "relevance",
        time_filter: str = "all",
        limit: int = 100,
        subreddit: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        搜索Reddit帖子

        Args:
            keyword: 搜索关键词
            sort: 排序方式 (relevance/hot/top/new/comments)
            time_filter: 时间范围 (all/hour/day/week/month/year)
            limit: 返回结果数量
            subreddit: 子版块名称（None表示全站搜索）

        Returns:
            {
                "success": true,
                "keyword": "关键词",
                "posts": [帖子列表],
                "total_count": 帖子总数,
                "execution_time": 执行时间
            }
        """
        start_time = datetime.now()

        try:
            submissions = await self._client.search_submissions(
                query=keyword,
                sort=sort,
                time_filter=time_filter,
                limit=limit,
                subreddit=subreddit
            )

            # 转换为模型
            posts = []
            for submission in submissions:
                post = RedditPostModel(
                    post_id=submission.get("id", ""),
                    title=submission.get("title", ""),
                    content=submission.get("selftext", ""),
                    url=submission.get("url", ""),
                    score=submission.get("score", 0),
                    upvote_ratio=submission.get("upvote_ratio", 0.0),
                    num_comments=submission.get("num_comments", 0),
                    created_utc=int(submission.get("created_utc", 0)),
                    subreddit=submission.get("subreddit", ""),
                    author=submission.get("author", "[deleted]"),
                    keyword_matched=keyword
                )
                posts.append(post.model_dump())

            execution_time = (datetime.now() - start_time).total_seconds()

            logger.info(f"Search complete: {len(posts)} posts in {execution_time:.2f}s")

            return {
                "success": True,
                "keyword": keyword,
                "posts": posts,
                "total_count": len(posts),
                "execution_time": execution_time
            }

        except Exception as e:
            logger.error(f"Search failed: {e}")
            return {
                "success": False,
                "keyword": keyword,
                "posts": [],
                "error": str(e),
                "execution_time": (datetime.now() - start_time).total_seconds()
            }

    async def get_post_comments(
        self,
        post_id: str,
        limit: int = 50,
        subreddit: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取帖子评论

        Args:
            post_id: 帖子 ID
            limit: 最大评论数
            subreddit: 子版块名称（如果未提供，会尝试从上下文获取）

        Returns:
            {
                "success": true,
                "post_id": "帖子ID",
                "comments": [评论列表],
                "total_count": 评论总数,
                "execution_time": 执行时间
            }
        """
        start_time = datetime.now()

        try:
            # 如果没有提供 subreddit，尝试从帖子数据中获取
            if not subreddit:
                # 这种情况下需要先获取帖子信息
                logger.warning(f"No subreddit provided for post {post_id}, attempting to fetch post info")
                # 简化处理：使用 "all" 作为默认值
                subreddit = "all"

            comments = await self._client.get_submission_comments(
                submission_id=post_id,
                subreddit=subreddit,
                limit=limit
            )

            # 转换为模型
            comment_list = []
            for comment in comments:
                comment_model = RedditCommentModel(
                    comment_id=comment.get("id", ""),
                    post_id=post_id,
                    body=comment.get("body", ""),
                    score=comment.get("score", 0),
                    created_utc=int(comment.get("created_utc", 0)),
                    author=comment.get("author", "[deleted]"),
                    parent_id=comment.get("parent_id", ""),
                    depth=comment.get("depth", 0)
                )
                comment_list.append(comment_model.model_dump())

            execution_time = (datetime.now() - start_time).total_seconds()

            logger.info(f"Got {len(comment_list)} comments in {execution_time:.2f}s")

            return {
                "success": True,
                "post_id": post_id,
                "comments": comment_list,
                "total_count": len(comment_list),
                "execution_time": execution_time
            }

        except Exception as e:
            logger.error(f"Get comments failed: {e}")
            return {
                "success": False,
                "post_id": post_id,
                "comments": [],
                "error": str(e),
                "execution_time": (datetime.now() - start_time).total_seconds()
            }

    async def batch_get_comments(
        self,
        post_ids: List[str],
        comments_per_post: int = 20,
        delay_between_requests: float = 2.0,
        posts_data: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        批量获取评论（串行以避免速率限制）

        Args:
            post_ids: 帖子 ID 列表
            comments_per_post: 每个帖子的评论数
            delay_between_requests: 请求之间的延迟（秒）
            posts_data: 帖子数据列表（用于获取 subreddit 信息）

        Returns:
            {
                "success": true,
                "results": {post_id: [评论列表]},
                "total_comments": 总评论数,
                "execution_time": 执行时间
            }
        """
        start_time = datetime.now()

        logger.info(f"Batch getting comments for {len(post_ids)} posts")

        # 创建 post_id 到 subreddit 的映射
        post_subreddit_map = {}
        if posts_data:
            for post in posts_data:
                post_id = post.get("post_id")
                subreddit = post.get("subreddit")
                if post_id and subreddit:
                    post_subreddit_map[post_id] = subreddit

        results_dict = {}
        total_comments = 0

        for idx, post_id in enumerate(post_ids):
            try:
                # 添加延迟
                if idx > 0:
                    await asyncio.sleep(delay_between_requests)

                # 获取 subreddit
                subreddit = post_subreddit_map.get(post_id)

                result = await self.get_post_comments(
                    post_id, 
                    comments_per_post,
                    subreddit=subreddit
                )

                if isinstance(result, dict) and result.get("success"):
                    comments = result.get("comments", [])
                    results_dict[post_id] = comments
                    total_comments += len(comments)
                    logger.info(f"Got {len(comments)} comments for post {post_id} ({idx + 1}/{len(post_ids)})")
                else:
                    logger.error(f"Failed to get comments for {post_id}: {result.get('error', 'Unknown error')}")
                    results_dict[post_id] = []

            except Exception as e:
                logger.error(f"Failed to get comments for {post_id}: {e}")
                results_dict[post_id] = []

        execution_time = (datetime.now() - start_time).total_seconds()

        logger.info(f"Batch complete: {total_comments} comments in {execution_time:.2f}s")

        return {
            "success": True,
            "results": results_dict,
            "total_comments": total_comments,
            "execution_time": execution_time
        }

    async def ping(self) -> bool:
        """健康检查"""
        return self._client is not None


# ============================================================================
# 服务器工厂
# ============================================================================

async def create_reddit_mcp_server(
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    request_delay: float = 1.0,
    cookies: str = "",
    # 保留这些参数以兼容旧代码
    client_id: str = "",
    client_secret: str = ""
) -> RedditMCPServer:
    """
    创建 Reddit MCP 服务器实例

    Args:
        user_agent: 用户代理字符串
        request_delay: 请求延迟
        cookies: Reddit Cookie 字符串（可选）
        client_id: (已废弃) 保留以兼容旧代码
        client_secret: (已废弃) 保留以兼容旧代码

    Returns:
        Reddit MCP 服务器实例
    """
    server = RedditMCPServer(
        user_agent=user_agent,
        request_delay=request_delay,
        cookies=cookies,
        client_id=client_id,
        client_secret=client_secret
    )
    await server.start()
    return server
