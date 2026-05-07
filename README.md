# 酒店房间信息维护应用

这是一个基于表格内容生成的本地应用，用于维护酒店房间基础信息和每日房态信息。后端使用 Python 标准库 + SQLite，前端使用 Vue 3、Element Plus 和 Vite。

## 功能

- 每日房态大屏：按日期查看和维护房间状态、是否入住、订单渠道、客人、开票价、实收、天数和备注。
- 房间基础信息：维护房号、房型、楼层和基础备注；床型和窗户跟随房型默认配置。
- 房间排序：房间列表支持拖动排序，排序会保存到 SQLite。
- 房型价格：维护房型、推荐/挂牌价、渠道价、预计实收和钟点价。
- SQLite 数据库：每日记录按日期保存，不覆盖历史。

## 启动

首次使用或依赖变化后先进入前端目录安装依赖：

```powershell
cd frontend
npm install
```

构建前端页面到 `frontend/dist/`：

```powershell
npm run build
cd ..
```

在本目录执行：

```powershell
python app.py
```

然后打开：

```text
http://127.0.0.1:8000
```

如果要使用指定端口：

```powershell
$env:HOTEL_ROOM_PORT = "8080"
python app.py
```

## 前端开发

开发前端时建议开两个终端：

```powershell
python app.py
```

```powershell
cd frontend
npm run dev
```

然后访问 Vite 开发地址：

```text
http://127.0.0.1:5173
```

Vite 会把 `/api` 请求代理到 `http://127.0.0.1:8000`。发布或本地正式使用前在 `frontend/` 中执行 `npm run build`，构建产物会输出到 `frontend/dist/`，再由 `python app.py` 直接提供页面。

## 数据来源

初始数据来自 `C:\Users\liuhanchuan\Desktop\新建 XLS 工作表.xls`：

- 左侧房号、房型、状态被整理为房间基础信息和 `2026-05-07` 每日房态。
- 右侧“挂牌 / 美团 / 预计”被整理为房型价格。
- 渠道订单记录中的美团、携程、客人、开票价、实收和备注已尽量关联到对应房号。

数据库文件首次启动时自动生成在：

```text
data/hotel_rooms.db
```
