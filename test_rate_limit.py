# -*- coding: utf-8 -*-
"""
测试频率限制功能
"""
import time
import sys
import os

# 将项目根目录添加到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 直接导入SunRequests类
from adata.common.utils.sunrequests import SunRequests

# 创建一个实例
sun_requests = SunRequests()


def test_default_rate_limit():
    """
    测试默认频率限制（30次/分钟）
    """
    print("\n=== 测试默认频率限制（30次/分钟） ===")
    success_count = 0
    start_time = time.time()
    
    # 尝试发送35次请求到同一个域名
    for i in range(35):
        print(f"发送第 {i+1} 次请求...")
        res = sun_requests.request('get', 'https://www.example.com', times=1)
        if res:
            success_count += 1
        time.sleep(0.1)  # 间隔0.1秒发送一次
    
    end_time = time.time()
    print(f"总耗时: {end_time - start_time:.2f} 秒")
    print(f"成功发送请求数: {success_count}")
    print(f"预期结果: 约30次请求成功（可能略多，因为测试间隔较短）")
    


def test_custom_rate_limit():
    """
    测试自定义频率限制
    """
    print("\n=== 测试自定义频率限制（5次/分钟） ===")
    success_count = 0
    start_time = time.time()
    
    # 尝试发送10次请求，设置自定义限制为5次/分钟
    for i in range(10):
        print(f"发送第 {i+1} 次请求...")
        res = sun_requests.request('get', 'https://www.example.org', times=1, rate_limit=5)
        if res:
            success_count += 1
        time.sleep(0.1)  # 间隔0.1秒发送一次
    
    end_time = time.time()
    print(f"总耗时: {end_time - start_time:.2f} 秒")
    print(f"成功发送请求数: {success_count}")
    print(f"预期结果: 约5次请求成功")
    


def test_different_domains():
    """
    测试不同域名的独立频率限制
    """
    print("\n=== 测试不同域名的独立频率限制 ===")
    
    # 测试example.com域名（默认限制）
    print("\n测试域名1: example.com")
    domain1_count = 0
    for i in range(6):
        res = sun_requests.request('get', 'https://www.example.com', times=1)
        if res:
            domain1_count += 1
        time.sleep(0.1)
    print(f"domain1请求成功数: {domain1_count}")
    
    # 测试example.net域名（默认限制）
    print("\n测试域名2: example.net")
    domain2_count = 0
    for i in range(6):
        res = sun_requests.request('get', 'https://www.example.net', times=1)
        if res:
            domain2_count += 1
        time.sleep(0.1)
    print(f"domain2请求成功数: {domain2_count}")
    
    print(f"预期结果: 两个域名都能成功发送多次请求，互不影响")


if __name__ == "__main__":
    test_default_rate_limit()
    test_custom_rate_limit()
    test_different_domains()
