# 最小登录接口示例
from flask import Flask, request, jsonify

app = Flask(__name__)

# 硬编码的测试账号（仅用于演示）
TEST_USER = "admin"
TEST_PASS = "123456"


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()

    if not data:
        return jsonify({"success": False, "error": "请求体不能为空"}), 400

    username = data.get("username")
    password = data.get("password")

    if username == TEST_USER and password == TEST_PASS:
        return jsonify({"success": True})
    else:
        return jsonify({"success": False, "error": "账号或密码错误"}), 401


if __name__ == "__main__":
    app.run(debug=True, port=5000)