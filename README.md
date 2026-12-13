# Traffic Web

智慧交通信号灯监控页面。后端通过华为云 IoTDA SDK 查询设备影子，再通过 Socket.IO 将数据发送到浏览器，展示路口场景和信号灯状态。

## 功能

- 展示路口 3D 场景、当前相位、剩余时间、运行模式和周期 ID。
- 显示浏览器与后端的连接状态，以及页面内事件记录。
- 浏览器连接时查询一次设备影子；后台每轮查询结束后等待 1 秒，有数据时推送更新。

```text
信号灯控制端 → 华为云 IoTDA → Flask 后端 → Socket.IO → 浏览器
```

本项目负责状态监测，不负责 YOLO 推理、车流统计和配时计算，也不传输真实监控视频。视觉算法由独立的 CrossTrafficDetect 项目实现。

## 运行方法

需要 Python 和 pip。在项目根目录创建虚拟环境：

```bash
python -m venv .venv
```

Windows PowerShell 激活环境：

```powershell
.\.venv\Scripts\Activate.ps1
```

安装依赖：

```bash
python -m pip install flask flask-socketio python-dotenv huaweicloudsdkcore huaweicloudsdkiotda
```

在项目根目录创建本地 `.env` 文件，填写自己的配置。以下均为占位值：

```dotenv
HUAWEICLOUD_SDK_AK=YOUR_ACCESS_KEY
HUAWEICLOUD_SDK_SK=YOUR_SECRET_KEY
HUAWEICLOUD_PROJECT_ID=YOUR_PROJECT_ID
HUAWEICLOUD_REGION_ID=cn-south-1
HUAWEICLOUD_IOTDA_ENDPOINT=https://YOUR_IOTDA_API_ENDPOINT
HUAWEICLOUD_IOTDA_DEVICE_ID=YOUR_DEVICE_ID
FLASK_SECRET_KEY=REPLACE_WITH_A_RANDOM_SECRET
FLASK_DEBUG=false
```

AK、SK、项目 ID、IoTDA 接口地址和设备 ID 为必填项。区域默认是 `cn-south-1`，应与实际资源一致。接口地址填写对应实例的 IoTDA API 地址，不是设备 MQTT 接入地址。

启动服务：

```bash
python app.py
```

浏览器打开 <http://127.0.0.1:5000>。程序监听 `0.0.0.0:5000`；局域网访问时使用运行电脑的 IP，并确保防火墙允许连接。

## 数据字段

设备需要向 IoTDA 上报以下属性，页面按属性名读取：

| 字段 | 用途 |
| --- | --- |
| `current_phase` | 当前信号灯相位，用于更新灯态 |
| `phase_remaining` | 当前相位剩余时间，单位为秒 |
| `run_mode` | 当前运行模式 |
| `current_cycle_id` | 当前周期 ID |

后端目前读取设备影子列表第一项的 `reported.properties`，没有按服务 ID 筛选。请确保目标属性位于该项中。设备影子是最近一次上报状态，不代表设备一定在线。

## 文件说明

```text
traffic_web/
├── app.py                  # Flask 服务、IoTDA 查询和 Socket.IO 推送
├── templates/
│   └── index.html          # 监控页面、3D 场景和数据更新
├── .env                    # 本地配置，不应提交
└── README.md
```

页面直接加载 Three.js 和 Socket.IO 的 CDN 脚本，不需要 npm 构建；浏览器需要能够访问相应 CDN。

## 常见问题与注意事项

- **启动提示缺少环境变量**：检查 `.env` 的位置和必填项，修改后重启程序。
- **页面没有数据或不更新**：检查设备上报、设备 ID、影子字段位置及 AK/SK 权限，并查看后端查询错误。查询为空时，后台不会推送更新，页面可能保留旧数据。
- **页面场景或连接异常**：检查浏览器控制台，确认 CDN 脚本加载成功。
- **密钥保护**：不要提交 `.env`。`.gitignore` 已忽略 `.env`、`.env.*` 和 `.venv/`，并保留 `.env.example` 作为可提交的配置示例；凭据只保留在后端，不能放进 HTML。
- **部署范围**：当前使用开发服务器，未实现登录鉴权，Socket.IO 允许任意来源连接。适合本地演示，不应直接暴露公网；正式部署前需补充鉴权、HTTPS、访问限制和生产服务配置。
