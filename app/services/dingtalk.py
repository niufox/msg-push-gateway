"""
Webhook sender for DingTalk, 浙政钉, and WeCom.

DingTalk/浙政钉: HMAC-SHA256 signing with timestamp
WeCom: no signing needed
"""

import base64
import hashlib
import hmac
import json
import time

import httpx


def sign(secret: str, timestamp: int) -> str:
    """Generate DingTalk webhook signature."""
    string_to_sign = f"{timestamp}\n{secret}"
    h = hmac.new(secret.encode("utf-8"), string_to_sign.encode("utf-8"), hashlib.sha256)
    return base64.b64encode(h.digest()).decode("utf-8")


async def send_webhook(url: str, secret: str, msg_type: str, content: str, title: str = "") -> dict:
    """
    Send message to a webhook URL.
    Returns {"status": ..., "response": ..., "error": ...}
    """
    # Build payload based on platform detected from URL or content
    is_dingtalk_like = "dingtalk" in url.lower() or "zjg" in url.lower() or "zhejiang" in url.lower()

    if msg_type == "text":
        if is_dingtalk_like:
            payload = {"msgtype": "text", "text": {"content": content}}
        else:
            # WeCom
            payload = {"msgtype": "text", "text": {"content": content}}
    else:
        # markdown
        md_title = title or "消息"
        if is_dingtalk_like:
            payload = {"msgtype": "markdown", "markdown": {"title": md_title, "text": content}}
        else:
            payload = {"msgtype": "markdown", "markdown": {"content": content}}

    request_url = url
    if secret and is_dingtalk_like:
        ts = int(time.time() * 1000)
        sign_val = sign(secret, ts)
        separator = "&" if "?" in url else "?"
        request_url = f"{url}{separator}timestamp={ts}&sign={sign_val}"

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(request_url, json=payload)
            resp_text = resp.text[:500] if resp.text else ""

            # Check DingTalk/WeCom business-level error codes
            is_biz_ok = resp.is_success
            if resp.is_success and resp_text and is_dingtalk_like:
                try:
                    body = json.loads(resp_text)
                    errcode = body.get("errcode", 0)
                    if errcode != 0:
                        is_biz_ok = False
                        resp_text = f"errcode={errcode}: {body.get('errmsg', 'unknown')}"
                except (json.JSONDecodeError, AttributeError):
                    pass

            if is_biz_ok:
                return {"status": "success", "response": resp_text, "error": None}
            else:
                return {"status": "failed", "response": resp_text, "error": f"HTTP {resp.status_code}: {resp_text}"}
    except httpx.TimeoutException:
        return {"status": "failed", "response": None, "error": "请求超时"}
    except httpx.RequestError as e:
        return {"status": "failed", "response": None, "error": f"网络错误: {str(e)}"}
    except Exception as e:
        return {"status": "failed", "response": None, "error": f"未知错误: {str(e)}"}
