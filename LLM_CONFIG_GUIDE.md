# LLM 配置指南

本系统支持多种 LLM 服务商，只要它们提供兼容 OpenAI API 格式的接口。

## 支持的服务商

### 1. 智谱 AI (GLM) - 推荐 🌟

**优势：**
- 国内服务，访问速度快
- 价格实惠
- 中文理解能力强

**配置步骤：**

1. 注册账号：https://open.bigmodel.cn/
2. 获取 API Key：https://open.bigmodel.cn/usercenter/apikeys
3. 编辑 `.env` 文件：

```bash
OPENAI_API_KEY="your_zhipu_api_key_here"
OPENAI_BASE_URL="https://open.bigmodel.cn/api/paas/v4/"
LLM_MODEL_NAME="glm-4-plus"
```

**可用模型：**
- `glm-4-plus` - 最强性能（推荐）
- `glm-4-flash` - 快速响应
- `glm-4` - 标准版本

---

### 2. DeepSeek

**优势：**
- 性价比高
- 推理能力强

**配置步骤：**

1. 注册账号：https://platform.deepseek.com/
2. 获取 API Key：https://platform.deepseek.com/api_keys
3. 编辑 `.env` 文件：

```bash
OPENAI_API_KEY="your_deepseek_api_key_here"
OPENAI_BASE_URL="https://api.deepseek.com/v1"
LLM_MODEL_NAME="deepseek-chat"
```

---

### 3. OpenAI (官方)

**优势：**
- 性能最强
- 功能最全

**配置步骤：**

1. 注册账号：https://platform.openai.com/
2. 获取 API Key：https://platform.openai.com/api-keys
3. 编辑 `.env` 文件：

```bash
OPENAI_API_KEY="sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
OPENAI_BASE_URL="https://api.openai.com/v1"
LLM_MODEL_NAME="gpt-4o"
```

**可用模型：**
- `gpt-4o` - 最新多模态模型（推荐）
- `gpt-4-turbo` - 高性能版本
- `gpt-3.5-turbo` - 经济版本

---

### 4. 其他兼容服务

任何提供 OpenAI 兼容 API 的服务都可以使用，例如：
- API2D
- OpenAI-SB
- 自建代理

**配置方法：**

```bash
OPENAI_API_KEY="your_api_key"
OPENAI_BASE_URL="https://your-proxy-url.com/v1"
LLM_MODEL_NAME="your_model_name"
```

---

## 快速配置

### 方法 1：复制示例文件

```bash
# 使用智谱 AI
copy .env.zhipu.example .env

# 或使用 DeepSeek
copy .env.deepseek.example .env
```

然后编辑 `.env` 文件，填入你的 API Key。

### 方法 2：直接编辑 .env

打开 `.env` 文件，修改以下三行：

```bash
OPENAI_API_KEY="your_api_key_here"          # 你的 API Key
OPENAI_BASE_URL="https://..."               # API 地址
LLM_MODEL_NAME="model_name"                 # 模型名称（可选）
```

---

## 测试配置

配置完成后，重启 Web 服务器：

```bash
# 停止当前服务器（Ctrl+C）
# 重新启动
python web_app.py
```

然后访问 http://localhost:5000 测试。

---

## 常见问题

### Q: 如何知道配置是否正确？

A: 在 Web 界面输入任意业务创意，点击"开始分析"。如果进度条能超过 10%，说明配置正确。

### Q: 提示 401 Unauthorized 错误？

A: API Key 不正确或已过期，请检查：
1. API Key 是否正确复制
2. API Key 是否有效
3. 账户是否有余额

### Q: 提示 404 Not Found 错误？

A: Base URL 不正确，请检查：
1. URL 是否完整（包含 https://）
2. URL 末尾是否有 `/v1` 或 `/v4`
3. 是否与服务商文档一致

### Q: 哪个服务商最推荐？

A: 
- **国内用户**：智谱 AI (GLM) - 速度快，价格低
- **追求性能**：OpenAI GPT-4o - 效果最好
- **性价比**：DeepSeek - 便宜且效果不错

---

## 价格参考（仅供参考）

| 服务商 | 模型 | 输入价格 | 输出价格 |
|--------|------|----------|----------|
| 智谱 AI | glm-4-plus | ¥0.05/千tokens | ¥0.05/千tokens |
| DeepSeek | deepseek-chat | ¥0.001/千tokens | ¥0.002/千tokens |
| OpenAI | gpt-4o | $2.5/百万tokens | $10/百万tokens |

*价格可能变动，请以官网为准*

---

## 需要帮助？

如果配置遇到问题，请检查：
1. `.env` 文件是否在项目根目录
2. API Key 是否正确（没有多余空格）
3. 网络是否能访问对应的 API 地址
4. 查看控制台日志中的详细错误信息
