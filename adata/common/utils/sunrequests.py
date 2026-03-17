# -*- coding: utf-8 -*-
"""
代理:https://jahttp.zhimaruanjian.com/getapi/

@desc: adata 请求工具类
@author: 1nchaos
@time:2023/3/30
@log: 封装请求次数
"""

import threading
import time
from urllib.parse import urlparse

import requests


class SunProxy(object):
    _data = {}
    _instance_lock = threading.Lock()

    def __init__(self):
        pass

    def __new__(cls, *args, **kwargs):
        if not hasattr(SunProxy, "_instance"):
            with SunProxy._instance_lock:
                if not hasattr(SunProxy, "_instance"):
                    SunProxy._instance = object.__new__(cls)

    @classmethod
    def set(cls, key, value):
        cls._data[key] = value

    @classmethod
    def get(cls, key):
        return cls._data.get(key)

    @classmethod
    def delete(cls, key):
        if key in cls._data:
            del cls._data[key]


class RateLimiter(object):
    """
    频率限制器
    基于域名进行频率限制，默认每分钟30次请求
    """
    _instance = None
    _instance_lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._instance_lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, default_requests_per_minute=30):
        if hasattr(self, '_initialized'):
            return
        self._initialized = True
        self._default_limit = default_requests_per_minute
        self._domain_limits = {}
        self._domain_requests = {}
        self._lock = threading.Lock()

    def set_rate_limit(self, domain: str, requests_per_minute: int):
        """
        设置指定域名的频率限制
        :param domain: 域名，例如 'push2.eastmoney.com'
        :param requests_per_minute: 每分钟最大请求次数
        """
        with self._lock:
            self._domain_limits[domain] = requests_per_minute

    def get_rate_limit(self, domain: str) -> int:
        """
        获取指定域名的频率限制
        """
        return self._domain_limits.get(domain, self._default_limit)

    def _get_current_minute(self) -> int:
        """获取当前时间戳的分钟数"""
        return int(time.time()) // 60

    def _extract_domain(self, url: str) -> str:
        """从URL中提取域名"""
        try:
            parsed = urlparse(url)
            return parsed.netloc.lower()
        except Exception:
            return url.lower()

    def acquire(self, url: str):
        """
        获取请求许可，如果超过频率限制则等待
        :param url: 请求的URL
        """
        domain = self._extract_domain(url)
        limit = self.get_rate_limit(domain)

        with self._lock:
            current_minute = self._get_current_minute()

            # 清理过期的记录
            expired_minutes = [m for m in self._domain_requests.keys() if m < current_minute]
            for m in expired_minutes:
                del self._domain_requests[m]

            # 初始化当前分钟的记录
            if current_minute not in self._domain_requests:
                self._domain_requests[current_minute] = {}

            if domain not in self._domain_requests[current_minute]:
                self._domain_requests[current_minute][domain] = 0

            current_count = self._domain_requests[current_minute][domain]

            if current_count >= limit:
                # 需要等待到下一分钟
                wait_seconds = 60 - (int(time.time()) % 60) + 1
                time.sleep(wait_seconds)
                # 递归调用，等待后重新获取许可
                return self.acquire(url)

            # 增加计数
            self._domain_requests[current_minute][domain] = current_count + 1


class SunRequests(object):
    def __init__(self, sun_proxy: SunProxy = None) -> None:
        super().__init__()
        self.sun_proxy = sun_proxy
        self._rate_limiter = RateLimiter()

    def set_rate_limit(self, domain: str, requests_per_minute: int):
        """
        设置指定域名的频率限制
        :param domain: 域名，例如 'push2.eastmoney.com'
        :param requests_per_minute: 每分钟最大请求次数
        """
        self._rate_limiter.set_rate_limit(domain, requests_per_minute)

    def request(self, method='get', url=None, times=3, retry_wait_time=1588, proxies=None, wait_time=None, **kwargs):
        """
        简单封装的请求，参考requests，增加循环次数和次数之间的等待时间
        :param proxies: 代理配置
        :param method: 请求方法： get；post
        :param url: url
        :param times: 次数，int
        :param retry_wait_time: 重试等待时间，毫秒
        :param wait_time: 等待时间：毫秒；表示每个请求的间隔时间，在请求之前等待sleep，主要用于防止请求太频繁的限制。
        :param kwargs: 其它 requests 参数，用法相同
        :return: res
        """
        # 0. 频率限制检查
        if url:
            self._rate_limiter.acquire(url)

        # 1. 获取设置代理
        proxies = self.__get_proxies(proxies)
        # 2. 请求数据结果
        res = None
        for i in range(times):
            if wait_time:
                time.sleep(wait_time / 1000)
            res = requests.request(method=method, url=url, proxies=proxies, **kwargs)
            if res.status_code in (200, 404):
                return res
            time.sleep(retry_wait_time / 1000)
            if i == times - 1:
                return res
        return res

    def __get_proxies(self, proxies):
        """
        获取代理配置
        """
        if proxies is None:
            proxies = {}
        is_proxy = SunProxy.get('is_proxy')
        ip = SunProxy.get('ip')
        proxy_url = SunProxy.get('proxy_url')
        if not ip and is_proxy and proxy_url:
            ip = requests.get(url=proxy_url).text.replace('\r\n', '') \
                .replace('\r', '').replace('\n', '').replace('\t', '')
        if is_proxy and ip:
            proxies = {'https': f"http://{ip}", 'http': f"http://{ip}"}
        return proxies


sun_requests = SunRequests()
