# -*- coding: utf-8 -*-
"""
简单测试频率限制功能，不依赖项目其他模块
"""
import threading
import time
from urllib.parse import urlparse


# 复制核心的频率限制逻辑用于测试
class SimpleRateLimiter:
    def __init__(self):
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

    def simulate_request(self, url, rate_limit=None):
        """
        模拟请求，只测试频率限制逻辑
        """
        domain = self._get_domain_from_url(url)
        return self._check_rate_limit(domain, rate_limit)


def test_default_rate_limit():
    """
    测试默认频率限制（30次/分钟）
    """
    print("\n=== 测试默认频率限制（30次/分钟） ===")
    limiter = SimpleRateLimiter()
    success_count = 0
    denied_count = 0
    
    # 尝试发送35次请求到同一个域名
    for i in range(35):
        allowed = limiter.simulate_request('https://www.example.com')
        if allowed:
            success_count += 1
        else:
            denied_count += 1
        time.sleep(0.1)  # 间隔0.1秒发送一次
    
    print(f"成功请求数: {success_count}")
    print(f"被拒绝请求数: {denied_count}")
    print(f"预期结果: 约30次请求被允许，5次被拒绝")


def test_custom_rate_limit():
    """
    测试自定义频率限制
    """
    print("\n=== 测试自定义频率限制（5次/分钟） ===")
    limiter = SimpleRateLimiter()
    success_count = 0
    denied_count = 0
    
    # 尝试发送10次请求，设置自定义限制为5次/分钟
    for i in range(10):
        allowed = limiter.simulate_request('https://www.example.org', rate_limit=5)
        if allowed:
            success_count += 1
        else:
            denied_count += 1
        time.sleep(0.1)  # 间隔0.1秒发送一次
    
    print(f"成功请求数: {success_count}")
    print(f"被拒绝请求数: {denied_count}")
    print(f"预期结果: 5次请求被允许，5次被拒绝")


def test_different_domains():
    """
    测试不同域名的独立频率限制
    """
    print("\n=== 测试不同域名的独立频率限制 ===")
    limiter = SimpleRateLimiter()
    
    # 测试example.com域名（默认限制）
    domain1_count = 0
    for i in range(6):
        allowed = limiter.simulate_request('https://www.example.com')
        if allowed:
            domain1_count += 1
        time.sleep(0.1)
    
    # 测试example.net域名（默认限制）
    domain2_count = 0
    for i in range(6):
        allowed = limiter.simulate_request('https://www.example.net')
        if allowed:
            domain2_count += 1
        time.sleep(0.1)
    
    print(f"domain1请求成功数: {domain1_count}")
    print(f"domain2请求成功数: {domain2_count}")
    print(f"预期结果: 两个域名都能成功发送6次请求，互不影响")


def test_expired_records():
    """
    测试过期记录清理
    """
    print("\n=== 测试过期记录清理 ===")
    limiter = SimpleRateLimiter()
    
    # 发送3次请求
    initial_count = 0
    for i in range(3):
        allowed = limiter.simulate_request('https://www.example.com')
        if allowed:
            initial_count += 1
    
    # 等待2秒
    print("等待2秒...")
    time.sleep(2)
    
    # 再发送3次请求
    after_wait_count = 0
    for i in range(3):
        allowed = limiter.simulate_request('https://www.example.com')
        if allowed:
            after_wait_count += 1
    
    print(f"初始请求成功数: {initial_count}")
    print(f"等待后请求成功数: {after_wait_count}")
    print("预期结果: 所有请求都被允许，因为没有超过30次/分钟的限制")


if __name__ == "__main__":
    test_default_rate_limit()
    test_custom_rate_limit()
    test_different_domains()
    test_expired_records()
