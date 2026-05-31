# A股短线助手

个人本地 Web App，用于盘后筛选 A 股强势板块、生成 5 支观察股、进行 5 个交易日跟踪，并给出半自动权重修正建议。它定位为个人研究辅助工具，帮助整理样例行情、评分结果、观察名单和跟踪反馈。

## 功能边界

- 只输出观察名单和研究辅助信息，不构成投资建议，也不保证收益或胜率。
- 第一版使用固定样例数据跑通功能；AkShare provider 已封装，后续可切换真实公开数据源。
- 不连接券商账户，不自动交易，不对外提供服务。
- 前端依赖保持 Node 14 兼容：Vite 4、Vue 3、TypeScript 4.9、vue-tsc 1.2。

## 后端启动

```powershell
cd backend
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

健康检查：

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

## 前端启动

```powershell
cd frontend
npm install
npm run dev
```

浏览器访问：

```text
http://127.0.0.1:5173/
```

## 测试与构建

后端测试：

```powershell
cd backend
.\.venv\Scripts\python -m pytest -q
```

前端构建：

```powershell
cd frontend
npm run build
```

## 中文显示

如 PowerShell 输出中文乱码，建议在当前终端先设置 UTF-8：

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
```
