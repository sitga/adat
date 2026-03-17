# -*- coding: utf-8 -*-
"""
极简测试脚本，只测试核心频率限制逻辑
"""
import time
from urllib.parse import urlparse


class MinimalRateLimiter:
    def __init__(self):
        self._request_records = {}  # {domain: [request_time1, request_time2, ...]}
        self._default_limit = 3  # 默认3次/分钟，便于快速测试

    def check_rate_limit(self, url, limit=None):
        """
        检查URL是否超过频率限制
        """
        limit = limit or self._default_limit
        current_time = time.time()
        
        # 提取域名
        parsed_url = urlparse(url)
        domain = parsed_url.netloc
        
        # 清理过期记录
        if domain in self._request_records:
            self._request_records[domain] = [t for t in self._request_records[domain] 
                                           if current_time - t < 60]
        
        # 检查限制
        records = self._request_records.get(domain, [])
        if len(records) >= limit:
            return False
        
        # 更新记录
        records.append(current_time)
        self._request_records[domain] = records
        
        return True


# 测试核心功能
print("=== 极简频率限制测试 ===")
limiter = MinimalRateLimiter()

# 测试1: 默认限制（3次/分钟）
print("\n测试1: 默认限制（3次/分钟）")
for i in range(5):
    allowed = limiter.check_rate_limit('https://www.example.com')
    print(f"请求 {i+1}: {'允许' if allowed else '拒绝'}")

# 测试2: 不同域名
print("\n测试2: 不同域名")
allowed1 = limiter.check_rate_limit('https://www.example.com')
allowed2 = limiter.check_rate_limit('https://www.example.org')
print(f"example.com: {'允许' if allowed1 else '拒绝'}")
print(f"example.org: {'允许' if allowed2 else '拒绝'}")

# 测试3: 自定义限制
print("\n测试3: 自定义限制（2次/分钟）")
for i in range(4):
    allowed = limiter.check_rate_limit('https://www.example.net', limit=2)
    print(f"请求 {i+1}: {'允许' if allowed else '拒绝'}")

print("\n=== 测试完成 ===")
