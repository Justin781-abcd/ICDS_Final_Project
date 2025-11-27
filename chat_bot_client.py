#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
机器人客户端：像普通 client 一样连到 chat_server，
只是不显示 GUI，而是自动调用 ai_client.ask_llm() 回消息。
"""

import socket
import json
import select
import time

from chat_utils import *      # 用 mysend, myrecv, CHAT_PORT
from ai_client import ask_llm # 用你刚才写好的 LLM 调用


BOT_NAME = "AI_Bot"   # 机器人在系统里的用户名，client 里要用 c AI_Bot 连它


def login(sock):
    """让机器人登录到服务器"""
    login_msg = json.dumps({"action": "login", "name": BOT_NAME})
    mysend(sock, login_msg)

    reply = myrecv(sock)
    if not reply:
        print("[AI] server closed during login")
        return False

    try:
        resp = json.loads(reply)
    except Exception as e:
        print("[AI] login response not JSON:", reply, e)
        return False

    if resp.get("action") == "login" and resp.get("status") == "ok":
        print(f"[AI] logged in as {BOT_NAME}")
        return True
    else:
        print("[AI] login failed:", resp)
        return False


def main():
    # 1. 连接服务器
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect(("127.0.0.1", CHAT_PORT))
    print(f"[AI] connected to server at 127.0.0.1:{CHAT_PORT}")

    # 2. 登录
    if not login(sock):
        sock.close()
        return

    print(f"[AI] waiting for messages... (在 GUI 里用 who -> c {BOT_NAME})")

    # 3. 主循环：收消息 -> 调 LLM -> 回消息
    while True:
        read, _, _ = select.select([sock], [], [], 0.1)
        if sock in read:
            data = myrecv(sock)
            if not data:
                print("[AI] server closed connection")
                break

            try:
                msg = json.loads(data)
            except Exception as e:
                print("[AI] got non-JSON:", data, e)
                continue

            action = msg.get("action", "")

            if action == "exchange":
                from_user = msg.get("from", "")
                text = msg.get("message", "")
                print(f"[AI] from {from_user}: {text}")

                # 3.1 调你的 LLM
                try:
                    reply_text = ask_llm(text)
                except Exception as e:
                    reply_text = f"调用 LLM 出错啦：{e}"

                # 3.2 再通过服务器发回去
                out = json.dumps({
                    "action": "exchange",
                    "from": BOT_NAME,
                    "message": reply_text
                })
                mysend(sock, out)
                print(f"[AI] replied: {reply_text}")

            elif action == "connect":
                print("[AI] connect msg:", msg)

            elif action == "disconnect":
                print("[AI] got disconnect, but staying online")

            else:
                # 其它命令先打印出来，方便以后扩展
                print("[AI] other msg:", msg)

        time.sleep(0.05)

    sock.close()


if __name__ == "__main__":
    main()
