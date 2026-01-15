"""
测试智谱 AI API Key 是否有效
"""

from openai import OpenAI

# 直接使用提供的 Key 测试
api_key = "b9b1f6eceee74c75b1e3ac42c9ef50e1.fo2HnrXkcCY362hz"
base_url = "https://open.bigmodel.cn/api/paas/v4/"
model_name = "GLM-4-Flash"

print("=" * 70)
print("智谱 AI API 测试")
print("=" * 70)
print(f"API Key: {api_key[:20]}...")
print(f"Base URL: {base_url}")
print(f"Model: {model_name}")
print("=" * 70)

if not api_key:
    print("❌ 错误：未找到 OPENAI_API_KEY")
    exit(1)

try:
    # 创建客户端
    print("\n🔧 创建 OpenAI 客户端...")
    client = OpenAI(
        api_key=api_key,
        base_url=base_url
    )
    
    # 测试简单的对话
    print(f"📡 发送测试请求到 {model_name}...")
    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "user", "content": "你好，请回复：测试成功"}
        ],
        max_tokens=50
    )
    
    # 输出结果
    print("\n✅ API 调用成功！")
    print("=" * 70)
    print("响应内容:")
    print(response.choices[0].message.content)
    print("=" * 70)
    print(f"使用 tokens: {response.usage.total_tokens}")
    print(f"模型: {response.model}")
    print("\n🎉 智谱 AI API Key 有效！可以正常使用。")
    
except Exception as e:
    print("\n❌ API 调用失败！")
    print("=" * 70)
    print(f"错误类型: {type(e).__name__}")
    print(f"错误信息: {str(e)}")
    print("=" * 70)
    
    # 详细错误分析
    error_str = str(e)
    if "401" in error_str or "Unauthorized" in error_str:
        print("\n💡 问题分析：")
        print("   - API Key 可能无效或已过期")
        print("   - 请检查智谱 AI 控制台：https://open.bigmodel.cn/usercenter/apikeys")
        print("   - 确认 API Key 格式正确")
    elif "404" in error_str:
        print("\n💡 问题分析：")
        print("   - Base URL 可能不正确")
        print("   - 当前 URL:", base_url)
        print("   - 智谱 AI 正确 URL: https://open.bigmodel.cn/api/paas/v4/")
    elif "model" in error_str.lower():
        print("\n💡 问题分析：")
        print("   - 模型名称可能不正确")
        print("   - 当前模型:", model_name)
        print("   - 可用模型: glm-4-plus, glm-4-flash, glm-4")
    else:
        print("\n💡 建议：")
        print("   - 检查网络连接")
        print("   - 查看智谱 AI 官方文档")
        print("   - 或尝试使用其他 LLM 服务（DeepSeek、OpenAI）")
    
    exit(1)
