# 酒店房态维护应用

一个可在本地运行的酒店房间与每日房态维护工具。后端使用 Python 标准库 + SQLite，前端使用 Vue 3、Vue Router、Element Plus、Tailwind CSS 和 Vite。

## 功能概览

- 每日房态：按日期维护房间状态、入住标记、订单渠道、客人、开票价、实收、天数/续住、订单房型和备注。
- 房间基础信息：维护房号、房型、楼层、备注，支持拖动排序；床型和窗户跟随房型配置，不在房间列表中单独修改。
- 房型价格：维护房型、床型说明、默认窗户、挂牌价、渠道价、预计实收、钟点价。
- 订单渠道：维护每日房态中可选择的订单来源。
- 状态管理：房间、房型、订单渠道都支持启用、停用、删除；有历史数据或被引用的数据建议停用保留历史。
- 本地数据：使用 SQLite 保存数据，默认数据库文件为 `data/hotel_rooms.db`。

## 项目结构

```text
hotel-room-maintenance/
├─ app.py                 # Python 后端与静态文件服务
├─ start.bat              # Windows 一键启动脚本
├─ package.ps1            # Windows 打包脚本
├─ data/
│  ├─ hotel_rooms.db      # SQLite 数据库
│  └─ seed.json           # 首次初始化数据
└─ frontend/
   ├─ src/                # Vue 前端源码
   ├─ dist/               # 前端构建产物
   └─ package.json
```

## 正式运行

如果已经存在 `frontend/dist/`，直接在项目根目录启动：

```powershell
python app.py
```

或双击：

```text
start.bat
```

然后访问：

```text
http://127.0.0.1:8000
```

如果 8000 端口被占用，可以指定端口：

```powershell
$env:HOTEL_ROOM_PORT = "8080"
python app.py
```

## 前端开发

首次开发前安装依赖：

```powershell
cd frontend
npm install
```

开发时建议开两个终端。

终端 1，启动后端：

```powershell
python app.py
```

终端 2，启动前端开发服务：

```powershell
cd frontend
npm run dev
```

访问：

```text
http://127.0.0.1:5173
```

Vite 会把 `/api` 请求代理到 `http://127.0.0.1:8000`。

## 构建前端

正式运行或打包前，需要构建前端：

```powershell
cd frontend
npm run build
cd ..
```

构建产物会输出到：

```text
frontend/dist/
```

后端 `app.py` 会直接托管这个目录。

## 打包发给别人

在项目根目录执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\package.ps1
```

打包完成后会生成：

```text
release/hotel-room-maintenance-local.zip
```

把这个 zip 发给别人即可。对方解压后双击 `start.bat`，浏览器会自动打开本地应用。

使用者电脑只需要安装 Python 3.10 或更高版本，不需要安装 Node.js，也不需要安装前端依赖。

## 打包数据选项

默认打包会包含当前数据库：

```text
data/hotel_rooms.db
```

适合把当前已经维护好的房间、房型、渠道、房态数据一起发给别人。

如果想打包一个不包含当前数据库、首次启动时重新根据 `data/seed.json` 初始化的版本，执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\package.ps1 -FreshData
```

## 数据迁移与备份

所有业务数据都保存在：

```text
data/hotel_rooms.db
```

备份数据时复制这个文件即可。换电脑迁移时，把旧电脑的 `data/hotel_rooms.db` 覆盖到新电脑同名位置即可。

建议在大量修改前先备份一份数据库，例如：

```powershell
Copy-Item data\hotel_rooms.db data\hotel_rooms.backup.db
```

## 常见问题

### 访问 `/api/channels` 提示接口不存在

通常是后端没有重启，或运行的不是当前目录下的 `app.py`。停止旧窗口后重新执行：

```powershell
python app.py
```

### 页面样式没有更新

如果使用 `python app.py` 正式运行，需要先重新构建前端：

```powershell
cd frontend
npm run build
cd ..
python app.py
```

如果仍然看到旧样式，可以在浏览器中强制刷新。

### 端口被占用

换一个端口启动：

```powershell
$env:HOTEL_ROOM_PORT = "8080"
python app.py
```

### 删除失败

房间、房型、订单渠道如果已经有历史房态记录或被其他数据引用，后端会阻止删除。此时建议使用“停用”，这样不会影响历史数据。
