"""轻量 REST API 服务 - Flask"""
import logging
from flask import Flask, jsonify, request
from .config import Config
from .db import Database
from .scanner import Scanner

log = logging.getLogger(__name__)

app = Flask(__name__)
db = Database()
scanner = Scanner()


@app.route("/api/health", methods=["GET"])
def health():
    """健康检查"""
    return jsonify({"status": "ok", "service": "bsc-scanner-api"})


@app.route("/api/stats", methods=["GET"])
def stats():
    """扫描统计"""
    try:
        return jsonify(db.get_stats())
    except Exception as e:
        log.error("Failed to get stats: %s", e)
        return jsonify({"error": str(e)}), 500


@app.route("/api/leaderboard", methods=["GET"])
def leaderboard():
    """风险排行榜"""
    try:
        limit = request.args.get("limit", 20, type=int)
        limit = min(max(1, limit), 100)
        return jsonify(db.get_leaderboard(limit))
    except Exception as e:
        log.error("Failed to get leaderboard: %s", e)
        return jsonify({"error": str(e)}), 500


@app.route("/api/scan/<address>", methods=["GET"])
def get_scan(address):
    """获取指定地址的扫描结果"""
    try:
        address = address.strip().lower()
        history = db.get_scan_history(address)
        if not history:
            return jsonify({"error": "No scans found", "address": address}), 404
        return jsonify(history[0])
    except Exception as e:
        log.error("Failed to get scan for %s: %s", address, e)
        return jsonify({"error": str(e)}), 500


@app.route("/api/scan", methods=["POST"])
def submit_scan():
    """提交新扫描任务"""
    try:
        data = request.get_json()
        if not data or "address" not in data:
            return jsonify({"error": "Missing 'address' in request body"}), 400

        address = data["address"].strip().lower()
        use_ai = data.get("use_ai", True)
        save = data.get("save", True)

        report = scanner.scan(address, use_ai=use_ai, save=save)
        return jsonify(report), 201
    except Exception as e:
        log.error("Scan failed: %s", e)
        return jsonify({"error": str(e)}), 500


def run(host="0.0.0.0", port=5000, debug=False):
    """启动 API 服务"""
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    run()