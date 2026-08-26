import os
import sys
import subprocess
import time

tools_dir = os.path.dirname(os.path.abspath(__file__))
cpolar_exe = os.path.join(tools_dir, "cpolar.exe")
yml_path = os.path.expanduser("~/.cpolar/cpolar.yml")

print("=" * 60)
print("     cpolar 极速内网穿透服务 (已锁定 cn_top 高速节点)")
print("=" * 60)
print()

# 清理残留进程
subprocess.run(["taskkill", "/F", "/IM", "cpolar.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)

print("正在启动 cpolar 穿透 (端口 3000)...")
print("-" * 60)
print("请稍候 2~5 秒窗口变为 [online] 后：")
print("下方将显示分配的专属公网网址：")
print("👉 Forwarding: https://xxxx.r34.cpolar.top -> http://localhost:3000")
print("将该 https 网址复制到【钉钉开发者后台 -> 应用首页地址】即可！")
print("-" * 60)
print()

try:
    # 锁定经测试 100% 连通的 cn_top 高速节点
    subprocess.run([cpolar_exe, "http", "-region=cn_top", "3000"])
except KeyboardInterrupt:
    print("\n穿透服务已停止。")