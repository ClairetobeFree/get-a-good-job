# 求职小助手

Electron + Vue 3 + FastAPI 的本地桌面求职工具。项目文档：

- [设计与架构](backend/docs/DESIGN.md)
- [后台 API 接口说明](backend/docs/API.md)
- [系统测试用例](backend/docs/TEST_CASES.md)

## 目录
```
backend/    FastAPI（档案 / 职位 / AI 分析 / 模型 / 天气 / 地图）
frontend/   Vue 3 + Vite + Element Plus
electron/   桌面壳：启动 Python 子进程、注入 API 地址
```

## 开发运行
```bash
npm run install:all          # 需要 Node 18+、Python 3.10+
npm run dev                  # 启动 Vite + Electron（Electron 会自动拉起后端）
```
仅调试后端或在浏览器里调前端：
```bash
npm run dev:backend          # 127.0.0.1:8765
npm run dev:frontend         # http://localhost:5173
```
后端接口文档，启动后端服务后访问：http://127.0.0.1:8765/docs

## 首次使用
1. 启动后进入初始化向导：目标岗位、所在城市必填，其余可选。
2. 「设置 → AI 模型」添加模型（内置 DeepSeek/通义/智谱/Moonshot/OpenAI/Anthropic 预设），点「测试」确认连通，顶栏可全局切换。
3. 「设置 → 地图/天气」填写高德（Web 服务 Key、JS Key、JS 安全密钥）与和风天气（API Host、Key）。

## 51job 抓取
刷新职位时，后端通过 `backend/app/services/fetch51job.py` 抓取并统一字段，按 `job_id` 去重后写入本地 SQLite。刷新会替换所选城市的未收藏职位快照，收藏职位由 `star` 字段标记并保留。

## 打包（后续）
1. `pyinstaller --onefile --name jobhelper-backend backend/run.py`，产物放入 electron-builder 的 `extraResources`（目标目录 `backend/`）。
2. `npm run build:frontend`，用 electron-builder 打包 `electron/` 与 `frontend/dist`。

## 已知限制
- 桌面端无系统级精确定位，默认用高德 IP 定位（城市级），可一键切换为档案里的居住地址。
- BOSS 直聘 / 智联 / 猎聘的跳转 URL 规则需要你实际点击验证。
- 高德 POI 通过关键词（图书馆/公园/停车场/商场/咖啡馆）检索，如需更精确可改用 POI 类型码。
- 通勤过滤目前只作为事实输入给 AI；尚未按通勤硬过滤职位列表（见设计文档 P1）。

## 开发声明
- 本项目代码及相关文档**仅供个人求职参考、技术交流与学习使用**，严禁用于任何商业用途或非法用途。
