"""
最小登录接口示例

提供简单的登录验证功能。
"""


def login(username: str, password: str) -> dict:
    """
    验证用户凭据。

    Args:
        username: 用户名
        password: 密码

    Returns:
        包含验证结果的字典
    """
    # 硬编码的测试凭据
    if username == "admin" and password == "123456":
        return {"success": True}
    else:
        return {"success": False, "message": "用户名或密码错误"}


# 可选：Flask HTTP handler 示例
if __name__ == "__main__":
    # 最小 Flask 应用用于测试
    from flask import Flask, request, jsonify

    app = Flask(__name__)

    @app.route("/login", methods=["POST"])
    def login_handler():
        data = request.get_json() or {}
        result = login(data.get("username", ""), data.get("password", ""))
        if result["success"]:
            return jsonify(result)
        else:
            return jsonify(result), 401

    if __name__ == "__main__":
        app.run(debug=True, port=5000)