# Railway 部署指南

## 步骤1：上传代码到GitHub

1. 确保 `.gitignore` 已经配置好
2. 删除本地的敏感文件：
   ```bash
   rm -rf logs/* agent_context/* reports/*
   ```
3. 提交代码到GitHub

## 步骤2：在Railway创建项目

1. 访问 https://railway.app
2. 点击 "New Project"
3. 选择 "Deploy from GitHub repo"
4. 选择你的仓库

## 步骤3：配置环境变量

在Railway项目的 Variables 页面添加以下环境变量：

### 必需的环境变量：

```
OPENAI_API_KEY=你的智谱AI密钥
OPENAI_BASE_URL=https://open.bigmodel.cn/api/paas/v4/
LLM_MODEL_NAME=GLM-4-Flash
REDDIT_COOKIES=你的Reddit Cookie
```

### 可选的环境变量：

```
ANALYZER_MAX_POSTS=20
SCRAPER_PAGES_PER_KEYWORD=2
SCRAPER_COMMENTS_PER_NOTE=20
REPORT_OUTPUT_DIR=reports
```

## 步骤4：部署设置

Railway会自动检测到：
- `requirements.txt` - 安装依赖
- `Procfile` 或 `railway.toml` - 启动命令
- Python版本（从代码自动检测）

## 步骤5：访问应用

部署成功后，Railway会提供一个URL，例如：
```
https://your-app.railway.app
```

## 注意事项

1. **不要**把 `.env` 文件上传到GitHub
2. **不要**把API密钥写在代码里
3. 所有敏感信息都在Railway的环境变量中配置
4. 每次push代码，Railway会自动重新部署

## 费用估算

- Hobby套餐：$5/月
- 包含$5使用额度
- 你的应用预计每月消耗 $3-5
- 基本在免费额度内

## 监控

在Railway Dashboard可以看到：
- 实时日志
- CPU/内存使用情况
- 部署历史
- 流量统计
