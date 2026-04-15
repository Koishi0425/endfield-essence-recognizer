import httpx

from endfield_essence_recognizer.core.config import get_server_config
from endfield_essence_recognizer.utils.log import logger


class HotkeyClient:
    """A minimal HTTP client for sending commands to the local FastAPI server."""

    def __init__(self):
        config = get_server_config()
        # 使用127.0.0.1而非localhost，避免DNS解析问题和VPN干扰
        self.base_url = f"http://127.0.0.1:{config.api_port}/api"
        # 设置较短的超时时间，并禁用代理以避免VPN干扰
        self.client = httpx.Client(
            timeout=3.0,
            proxies=None,  # 明确禁用代理，防止VPN劫持本地流量
        )

    def post(
        self, endpoint: str, json: dict | None = None, key_pressed: str = ""
    ) -> None:
        """Send a POST request to the backend."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        caller = f"Hotkey '{key_pressed}'" if key_pressed else "HotkeyClient"
        try:
            response = self.client.post(url, json=json)
            response.raise_for_status()
            logger.debug(f"成功发送请求到 {url}")
        except httpx.ConnectError as e:
            # 连接失败，可能是服务器未启动或被防火墙/VPN阻止
            logger.error(
                f"{caller} 无法连接到服务器 ({url})。\n"
                f"可能原因：\n"
                f"  1. 程序未正常运行\n"
                f"  2. VPN软件处于全局模式，请切换到规则模式或暂时退出\n"
                f"  3. 防火墙阻止了本地连接\n"
                f"错误详情: {e}"
            )
        except httpx.HTTPStatusError as e:
            # this means the server returned an error response
            # we expect that server has logged the error details
            # we only log as the hotkey client
            response_body = e.response.text
            status_code = e.response.status_code
            logger.warning(
                f"{caller} 发送请求到 {url} 后发生错误：{status_code}, 响应内容: {response_body}"
            )
        except httpx.TimeoutException as e:
            logger.error(
                f"{caller} 请求超时 ({url})。\n"
                f"可能原因：\n"
                f"  1. 服务器繁忙\n"
                f"  2. VPN干扰导致网络延迟\n"
                f"建议：关闭VPN或切换到规则模式后重试"
            )
        except Exception as e:
            logger.warning(f"{caller} 发送请求到 {url} 失败: {e}")

    def close(self):
        """Close the HTTP client."""
        self.client.close()


_client = None


def get_hotkey_client() -> HotkeyClient:
    """Get the global HotkeyClient instance."""
    global _client
    if _client is None:
        _client = HotkeyClient()
    return _client
