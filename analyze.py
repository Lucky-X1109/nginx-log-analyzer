# -*- coding: utf-8 -*-
"""
Nginx 日志分析工具
第 1 步: 用正则解析每行日志, 统计状态码分布
"""
import os
import re
import requests
from collections import Counter
import argparse
import logging

logging.basicConfig(
    filename="analyze.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    encoding="utf-8",   # Windows默认编码不是UTF-8, 不写这个中文日志会乱码
)

# 正则拆解（对照一行真实日志看）:
# 192.168.1.11 - - [14/Dec/2026:09:00:00 +0800] "GET /static/app.js HTTP/1.1" 200 1243 "-" "Mozilla/5.0 ..."
# (?P<ip>\S+)      -> 给捕获组起名 ip, \S+ 表示连续非空白字符
# \S+ \S+          -> 跳过两个 "-"
# \[(?P<time>[^\]]+)\] -> 方括号里的时间, [^\]]+ 表示除 ] 外的任意字符
# "(?P<method>\S+) (?P<url>\S+) \S+" -> 引号里的 请求方法/路径/协议
# (?P<status>\d{3})    -> 三位数字状态码
# (?P<size>\d+)        -> 响应字节数


LOG_PATTERN = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<url>\S+) \S+" '
    r'(?P<status>\d{3}) (?P<size>\d+)'
)

def send_alert(text):
    webhook = os.environ.get("WEBHOOK_URL")

    if not  webhook:
        print("未配置 WEBHOOK_URL, 跳过远程推送")
        return
    payload = {"msgtype": "text","text":{"content":text}}
    try:
        resp = requests.post(webhook, json=payload,timeout=5)
        result = resp.json()
        if result.get("errcode") == 0:
            print("告警已推送到企业微信")
        else:
            print(f"推送失败: {result}")
    except requests.exceptions.RequestException as e:
        print(f"推送异常{e}")


def parse_args():
    parser = argparse.ArgumentParser(description="Nginx日志分析工具")
    parser.add_argument("--log", default="access.log", help="日志文件路径")
    parser.add_argument("--threshold", type=float, default=5.0, help="5xx错误率告警阈值(%%)")
    return parser.parse_args()



def main():
    status_counter = Counter()   # 自动计数的字典
    ip_counter = Counter()
    url_counter = Counter()
    scan_counter = Counter()
    bad_lines = 0                # 解析失败的行数（真实日志里总有脏数据）
    args = parse_args()
    logging.info("开始分析 %s, 阈值 %s", args.log, args.threshold)

    with open(args.log, encoding="utf-8") as f:
        for line in f:           # 逐行读, 大文件也不会撑爆内存
            m = LOG_PATTERN.search(line)
            if not m:
                bad_lines += 1
                continue
            if m.group("status") == "404":
                scan_counter[m.group("ip")] += 1
            status_counter[m.group("status")] += 1
            ip_counter[m.group("ip")] += 1
            url_counter[m.group("url")] += 1


    print("可疑扫描IP:")
    for ip, count in scan_counter.items():
        if count >= 30:
            ipmsg = (f"  {ip}: 404请求{count}次, 疑似路径扫描")
            print(ipmsg)
            send_alert(ipmsg)



    print("状态码分布:")
    for status, count in sorted(status_counter.items()):
        print(f"  {status}: {count}")

    print("IP前十:")
    for ip, count in ip_counter.most_common(10):
        print(f"  {ip}: {count}")

    print("URL前十:")
    for url, count in url_counter.most_common(10):
        print(f"  {url}: {count}")

    print(f"解析失败行数: {bad_lines}")
    if bad_lines > 0:
        logging.warning("解析失败 %d 行", bad_lines)   # 统计阶段一次性记录, 不放进逐行循环


    error = 0
    allsum = 0
    for status, count in sorted(status_counter.items()):
        if int(status) >= 500:
            error += count
        allsum += count
    if allsum == 0:
        print("日志为空，跳过分析")
        return
    errorall =  error / allsum * 100

    print(f"5xx错误率: {errorall:.2f}%")
    if errorall > args.threshold:
        logging.warning("5xx错误率 %.2f%% 超过阈值 %s", errorall, args.threshold)
        msg = (f"[告警] 5xx错误率 {errorall:.2f}% 超过阈值 {args.threshold}%, "f"5xx笔数 {error}, 总请求数 {allsum}")
        print(msg)
        send_alert(msg)










if __name__ == "__main__":
    main()
