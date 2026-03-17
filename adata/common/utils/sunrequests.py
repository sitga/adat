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


class SunRequests(object):
    def __init__(self, sun_proxy: SunProxy = None) -> None:
        super().__init__()
        self.sun_proxy = sun_proxy
        # 频率限制相关属性
        self._request_records = {}  # 存储每个域名的请求记录，格式：{domain: [request_time1, request_time2, ...]}
        self._records_lock = threading.Lock()  # 线程安全锁
        self._default_limit = 30  # 默认每分钟请求限制次数

    def _clean_expired_records(self, domain):
        """
        清理指定域名的过期请求记录（超过1分钟的记录）
        """
        current_time = time.time()
        with self._records_lock:
            if domain in self._request_records:
                # 只保留最近1分钟内的请求记录
                self._request_records[domain] = [t for t in self._request_records[domain] 
                                               if current_time - t < 60]

    def _check_rate_limit(self, domain, limit=None):
        """
        检查指定域名是否超过频率限制
        :param domain: 域名
        :param limit: 自定义限制次数，默认使用类的默认限制
        :return: True表示可以请求，False表示超过限制
        """
        limit = limit or self._default_limit
        current_time = time.time()
        
        with self._records_lock:
            # 清理过期记录
            self._clean_expired_records(domain)
            
            # 获取当前域名的请求记录
            records = self._request_records.get(domain, [])
            
            # 检查是否超过限制
            if len(records) >= limit:
                return False
            
            # 更新请求记录
            records.append(current_time)
            self._request_records[domain] = records
            
        return True

    def _get_domain_from_url(self, url):
        """
        从URL中提取域名
        :param url: URL地址
        :return: 域名
        """
        parsed_url = urlparse(url)
        return parsed_url.netloc

    def request(self, method='get', url=None, times=3, retry_wait_time=1588, proxies=None, wait_time=None, rate_limit=None, **kwargs):
        """
        简单封装的请求，参考requests，增加循环次数和次数之间的等待时间
        :param proxies: 代理配置
        :param method: 请求方法： get；post
        :param url: url
        :param times: 次数，int
        :param retry_wait_time: 重试等待时间，毫秒
        :param wait_time: 等待时间：毫秒；表示每个请求的间隔时间，在请求之前等待sleep，主要用于防止请求太频繁的限制。
        :param rate_limit: 频率限制：每分钟请求次数，默认30次
        :param kwargs: 其它 requests 参数，用法相同
        :return: res
        """
        # 1. 获取设置代理
        proxies = self.__get_proxies(proxies)
        # 2. 请求数据结果
        res = None
        
        # 提取域名
        domain = self._get_domain_from_url(url)
        
        for i in range(times):
            # 检查频率限制
            if not self._check_rate_limit(domain, rate_limit):
                # 如果超过限制，等待一段时间后重试
                time.sleep(1)  # 等待1秒后重试
                continue
                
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
