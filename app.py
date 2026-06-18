import os
from threading import Thread

from dotenv import load_dotenv
from flask import Flask, render_template
from flask_socketio import SocketIO, emit

from huaweicloudsdkcore.exceptions import exceptions
from huaweicloudsdkcore.region.region import Region
from huaweicloudsdkiotda.v5 import *
from huaweicloudsdkcore.auth.credentials import BasicCredentials, DerivedCredentials

load_dotenv()

ak = os.environ.get("HUAWEICLOUD_SDK_AK", "")
sk = os.environ.get("HUAWEICLOUD_SDK_SK", "")

project_id = os.environ.get("HUAWEICLOUD_PROJECT_ID", "")
region_id = os.environ.get("HUAWEICLOUD_REGION_ID", "cn-south-1")
endpoint = os.environ.get("HUAWEICLOUD_IOTDA_ENDPOINT", "")
device_id = os.environ.get("HUAWEICLOUD_IOTDA_DEVICE_ID", "")

if not all([ak, sk, project_id, endpoint, device_id]):
    raise RuntimeError(
        "缺少必要的环境变量，请检查 .env 文件中是否配置了以下变量：\n"
        "HUAWEICLOUD_SDK_AK, HUAWEICLOUD_SDK_SK, HUAWEICLOUD_PROJECT_ID,\n"
        "HUAWEICLOUD_IOTDA_ENDPOINT, HUAWEICLOUD_IOTDA_DEVICE_ID"
    )

region_obj = Region(region_id, endpoint)
credentials = BasicCredentials(ak, sk, project_id)
credentials.with_derived_predicate(DerivedCredentials.get_default_derived_predicate())

client = IoTDAClient.new_builder() \
    .with_credentials(credentials) \
    .with_region(region_obj) \
    .build()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", os.urandom(24))
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")


def get_device_shadow():
    """每次从 IoTDA 获取设备影子，并返回 reported.properties。"""
    try:
        request = ShowDeviceShadowRequest(device_id=device_id)
        response = client.show_device_shadow(request)
        shadow_dict = response.to_dict()

        shadow_list = shadow_dict.get("shadow", [])
        if not shadow_list:
            return {}

        reported = shadow_list[0].get("reported", {})
        properties = reported.get("properties", {})
        return properties or {}

    except exceptions.ClientRequestException as e:
        print("查询设备影子失败")
        print(e.status_code)
        print(e.request_id)
        print(e.error_code)
        print(e.error_msg)
        return {}
    except Exception as e:
        print("查询设备影子出现异常:", e)
        return {}


def background_thread():
    """后台线程：每 1 秒获取一次影子数据，并推送给网页。"""
    while True:
        data = get_device_shadow()
        print("当前影子数据:", data)

        if data:
            socketio.emit("shadow_update", data)

        socketio.sleep(1)


@app.route("/")
def index():
    return render_template("index.html")


@socketio.on("connect")
def handle_connect():
    print("Client connected")
    emit("shadow_update", get_device_shadow())


@socketio.on("disconnect")
def handle_disconnect():
    print("Client disconnected")


if __name__ == "__main__":
    thread = Thread(target=background_thread)
    thread.daemon = True
    thread.start()

    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=debug_mode,
        use_reloader=False,
        allow_unsafe_werkzeug=True
    )