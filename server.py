import base64
import logging
import re
import threading

import ddddocr
from flask import Flask, jsonify, request

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("captcha")

app = Flask(__name__)

# beta=True 是更准的模型（也在包里，离线可用）；默认模型对洛谷验证码通常已够
_ocr = ddddocr.DdddOcr(show_ad=False)          # 想更准可改 DdddOcr(show_ad=False, beta=True)
_lock = threading.Lock()                       # ddddocr 推理非线程安全，串行化
_valid = re.compile(r"[^0-9A-Za-z]")


def recognize_bytes(img_bytes: bytes) -> str:
    with _lock:
        text = _ocr.classification(img_bytes) or ""
    # 过滤掉异常字符，避免把乱码填进输入框
    return _valid.sub("", text)


@app.route("/", methods=["POST", "OPTIONS"])
def index():
    if request.method == "OPTIONS":
        return ("", 204)

    data = request.get_json(silent=True) or {}
    image_b64 = data.get("image") or ""
    if not image_b64:
        return jsonify({"prediction": "", "error": "missing image"}), 400

    # 兼容带 data:image/...;base64, 前缀的情况（脚本本身不带，但更健壮）
    if image_b64.startswith("data:") and "," in image_b64:
        image_b64 = image_b64.split(",", 1)[1]

    try:
        img_bytes = base64.b64decode(image_b64)
    except Exception as e:
        return jsonify({"prediction": "", "error": f"bad base64: {e}"}), 400

    try:
        text = recognize_bytes(img_bytes)
        log.info("识别: %r (len=%d, %d bytes)", text, len(text), len(img_bytes))
        return jsonify({"prediction": text})
    except Exception as e:
        log.exception("识别失败")
        return jsonify({"prediction": "", "error": str(e)}), 500


@app.after_request
def cors(resp):
    # GM_xmlhttpRequest 不受 CORS 限制，但方便你用浏览器/curl 调试
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
    return resp


if __name__ == "__main__":
    # 只监听本机，别改成 0.0.0.0 暴露到局域网
    app.run(host="127.0.0.1", port=3636, threaded=True)