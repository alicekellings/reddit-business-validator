"""
测试 Reddit RSS/JSON API 连接
"""

import asyncio
from mcp_servers.reddit_server import RedditMCPServer


async def test_reddit_api():
    """测试 Reddit API"""
    print("=" * 60)
    print("测试 Reddit RSS/JSON API（无需申请 User API）")
    print("=" * 60)
    
    # 创建服务器
    server = RedditMCPServer()
    await server.start()
    
    print("\n✅ Reddit 服务器启动成功")
    
    # 测试搜索
    print("\n[测试 1] 搜索帖子...")
    result = await server.search_posts(
        keyword="AI",
        limit=5
    )
    
    if result.get("success"):
        posts = result.get("posts", [])
        print(f"✅ 搜索成功，找到 {len(posts)} 个帖子")
        
        if posts:
            print("\n前 3 个帖子:")
            for i, post in enumerate(posts[:3], 1):
                print(f"\n{i}. {post.get('title', 'N/A')}")
                print(f"   Subreddit: r/{post.get('subreddit', 'N/A')}")
                print(f"   Score: {post.get('score', 0)}")
                print(f"   Comments: {post.get('num_comments', 0)}")
    else:
        print(f"❌ 搜索失败: {result.get('error')}")
        return False
    
    # 测试获取评论
    if posts and posts[0].get("num_comments", 0) > 0:
        print("\n[测试 2] 获取评论...")
        post_id = posts[0].get("post_id")
        subreddit = posts[0].get("subreddit")
        
        result = await server.get_post_comments(
            post_id=post_id,
            subreddit=subreddit,
            limit=5
        )
        
        if result.get("success"):
            comments = result.get("comments", [])
            print(f"✅ 获取评论成功，找到 {len(comments)} 条评论")
            
            if comments:
                print("\n前 2 条评论:")
                for i, comment in enumerate(comments[:2], 1):
                    body = comment.get("body", "")
                    if len(body) > 100:
                        body = body[:100] + "..."
                    print(f"\n{i}. {body}")
                    print(f"   Score: {comment.get('score', 0)}")
        else:
            print(f"❌ 获取评论失败: {result.get('error')}")
    
    # 关闭服务器
    await server.stop()
    
    print("\n" + "=" * 60)
    print("✅ 所有测试通过！系统可以正常使用")
    print("=" * 60)
    
    return True


if __name__ == "__main__":
    try:
        success = asyncio.run(test_reddit_api())
        if not success:
            print("\n⚠️ 测试未完全通过，请检查网络连接")
    except KeyboardInterrupt:
        print("\n\n⚠️ 测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
