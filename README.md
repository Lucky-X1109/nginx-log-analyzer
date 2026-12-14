# Nginx 日志分析告警工具

一个 Python 编写的命令行运维小工具：解析 Nginx 访问日志，统计访问分布，自动检测 5xx 错误率异常与 404 路径扫描行为，并将告警推送到企业微信群机器人。

## 功能

- **日志解析**：正则逐行解析 Nginx combined 格式日志，脏行跳过并计数，支持大文件（逐行流式读取，不整体加载进内存）
- **多维统计**：状态码分布、访问量 Top 10 IP、Top 10 URL
- **错误率告警**：5xx 错误率超过阈值（默认 5%，可配置）触发告警
- **扫描检测**：单 IP 404 请求数 ≥ 30 判定为疑似路径扫描并告警
- **企业微信推送**：告警经群机器人 webhook 推送，本地打印与远程推送双通道；未配置 webhook 时优雅降级为本地输出
- **运行留痕**：logging 记录分析开始、脏行、告警事件到 `analyze.log`（UTF-8）

## 环境要求

- Python 3.8+
- 依赖：`requests`（其余均为标准库）

```bash
pip install requests
```

## 使用方法

```bash
# 默认分析当前目录 access.log，阈值 5%
python analyze.py

# 指定日志文件与阈值
python analyze.py --log /var/log/nginx/access.log --threshold 3.5

# 查看参数说明
python analyze.py --help
```

### 配置企业微信告警（可选）

1. 企业微信群 → 群设置 → 群机器人 → 添加机器人，获取 webhook 地址
2. 通过环境变量 `WEBHOOK_URL` 传入（凭据不写入代码，不提交仓库）：

```bash
# Windows cmd
set WEBHOOK_URL=https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=你的key
python analyze.py

# Linux / macOS
export WEBHOOK_URL="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=你的key"
python analyze.py
```

未配置时脚本正常运行，仅跳过远程推送。

## 输出示例

```
可疑扫描IP:
  203.0.113.66: 404请求314次, 疑似路径扫描
状态码分布:
  200: 4311
  404: 442
  500: 247
IP前十:
  10.0.0.99: 391
  ...
5xx错误率: 4.94%
[告警] 5xx错误率 4.94% 超过阈值 4.0%, 5xx笔数 247, 总请求数 5000
```

告警同时推送到企业微信群（配置 webhook 后）。

## 测试数据

`gen_logs.py` 生成 5000 行模拟日志，内置三类异常用于验证：高频访问 IP、404 扫描器 IP、一段时间的 500 错误爆发。

```bash
python gen_logs.py   # 生成 access.log
```

验证结果：扫描器 `203.0.113.66` 被准确识别（314 次 404），高频但正常的 IP 未被误报；错误率 4.94% 在阈值 5.0 下不告警、4.0 下告警，双侧验证通过。

## 项目结构

```
├── analyze.py     # 主工具
├── gen_logs.py    # 模拟日志生成器（测试用）
├── access.log     # 测试日志（gitignore）
├── analyze.log    # 运行日志（gitignore）
└── README.md
```

## 设计要点

- **收集与判断分离**：逐行循环只计数，统计判断在循环外一次性完成，避免同一异常重复告警（告警轰炸）
- **凭据与代码分离**：webhook 走环境变量，仓库中不含任何 key
- **健壮性**：请求带 timeout；网络异常捕获不中断主流程；空日志防除零；脏行跳过不崩溃
- **可配置**：日志路径、告警阈值均支持命令行参数，适配不同环境无需改代码

## 踩坑记录（开发过程真实遇到的问题）

1. **多 Python 环境**：pip 装库与运行脚本的解释器不一致导致 `ModuleNotFoundError`，用 `python -m pip install` 保证同环境
2. **正则捕获值是字符串**：`"500" >= 500` 抛 TypeError，数值比较前先 `int()`；argparse 用 `type=float` 在入口转型
3. **argparse help 文本中的 `%`**：help 字符串含 `(%)` 导致 `--help` 崩溃，需写成 `(%%)` 转义
4. **Windows 日志编码**：logging 默认非 UTF-8，中文乱码，basicConfig 显式 `encoding="utf-8"`
5. **告警位置**：判断放进逐行循环导致同一 IP 重复告警数百次，移到统计阶段一次性输出