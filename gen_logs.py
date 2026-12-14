# -*- coding: utf-8 -*-
"""
模拟 Nginx 访问日志生成器（练习用脚手架，不需要你修改）
运行方式: python gen_logs.py
会在当前目录生成 access.log，共 5000 行，其中故意埋了：
  1. 一个高频访问 IP（10.0.0.99）
  2. 一个扫描器 IP（203.0.113.66），大量请求不存在的路径产生 404
  3. 一段时间内的 500 错误爆发（模拟线上故障）
你的分析脚本要能把这三个异常都找出来。
"""
import random
from datetime import datetime, timedelta

random.seed(42)  # 固定随机种子，每次生成的日志一样，方便调试对照

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

NORMAL_IPS = ["192.168.1.%d" % i for i in range(10, 60)]
URLS = ["/", "/index.html", "/api/user", "/api/order", "/static/app.js",
        "/static/logo.png", "/login", "/api/product/list"]
SCAN_PATHS = ["/admin.php", "/.env", "/wp-login.php", "/phpmyadmin/",
              "/backup.zip", "/.git/config", "/config.yaml"]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"


def fmt_time(dt):
    """格式化成 Nginx 日志时间: 14/Dec/2026:10:00:01 +0800"""
    return "%02d/%s/%d:%02d:%02d:%02d +0800" % (
        dt.day, MONTHS[dt.month - 1], dt.year, dt.hour, dt.minute, dt.second)


def make_line(ip, dt, url, status):
    size = random.randint(100, 8000)
    return '%s - - [%s] "GET %s HTTP/1.1" %d %d "-" "%s"' % (
        ip, fmt_time(dt), url, status, size, UA)


def main():
    lines = []
    start = datetime(2026, 12, 14, 9, 0, 0)

    for i in range(5000):
        dt = start + timedelta(seconds=i * 2)  # 每 2 秒一条请求
        r = random.random()

        if r < 0.08:
            # 8%: 高频 IP，正常访问但量大
            ip, url, status = "10.0.0.99", random.choice(URLS), 200
        elif r < 0.14:
            # 6%: 扫描器 IP，请求敏感路径， mostly 404
            ip = "203.0.113.66"
            url = random.choice(SCAN_PATHS)
            status = 404
        elif 1500 <= i < 1900 and random.random() < 0.7:
            # 第 1500~1900 条之间: 500 错误爆发（模拟服务故障时段）
            ip = random.choice(NORMAL_IPS)
            url = random.choice(URLS)
            status = 500
        else:
            # 其余: 正常流量，少量 404
            ip = random.choice(NORMAL_IPS)
            url = random.choice(URLS)
            status = 404 if random.random() < 0.03 else 200

        lines.append(make_line(ip, dt, url, status))

    with open("access.log", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("已生成 access.log，共 %d 行" % len(lines))
    print("埋入的异常: 高频IP 10.0.0.99 / 扫描器 203.0.113.66 / 一段500错误爆发")


if __name__ == "__main__":
    main()