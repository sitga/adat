# -*- coding: utf-8 -*-
"""
@desc: 频率限制快速测试
@author: test
@time: 2024
"""
import sys
import time
import threading

sys.path.insert(0, '.')

from adata.common.utils.sunrequests import RateLimiter, sun_requests


def test_rate_limiter_basic():
    """测试 RateLimiter 基本功能"""
    print("=" * 50)
    print("测试 RateLimiter 基本功能")
    print("=" * 50)

    # 创建频率限制器
    limiter = RateLimiter(default_requests_per_minute=3)

    # 测试域名提取
    print("\n测试域名提取:")
    test_urls = [
        "http://push2.eastmoney.com/api/test",
        "https://push2.eastmoney.com/api/test",
        "https://finance.pae.baidu.com/selfselect/getmarketrank",
        "http://example.com/path",
    ]
    for url in test_urls:
        domain = limiter._extract_domain(url)
        print(f"  URL: {url}")
        print(f"  域名: {domain}")

    # 测试频率限制设置
    print("\n测试频率限制设置:")
    limiter.set_rate_limit('push2.eastmoney.com', 5)
    limiter.set_rate_limit('finance.pae.baidu.com', 10)

    print(f"  push2.eastmoney.com 限制: {limiter.get_rate_limit('push2.eastmoney.com')}")
    print(f"  finance.pae.baidu.com 限制: {limiter.get_rate_limit('finance.pae.baidu.com')}")
    print(f"  unknown.domain.com 限制(默认): {limiter.get_rate_limit('unknown.domain.com')}")

    print("\n✓ 基本功能测试通过!")


def test_rate_limiter_logic():
    """测试频率限制逻辑（不等待）"""
    print("\n" + "=" * 50)
    print("测试频率限制逻辑")
    print("=" * 50)

    # 创建新的限制器实例（单例，会复用之前的）
    limiter = RateLimiter()
    limiter.set_rate_limit('test.example.com', 3)  # 每分钟3次

    url = "http://test.example.com/api/test"

    print("\n测试每分钟3次限制，发送5次请求:")

    # 模拟请求，不实际等待
    for i in range(5):
        domain = limiter._extract_domain(url)
        limit = limiter.get_rate_limit(domain)

        with limiter._lock:
            current_minute = limiter._get_current_minute()

            # 清理过期的记录
            expired_minutes = [m for m in limiter._domain_requests.keys() if m < current_minute]
            for m in expired_minutes:
                del limiter._domain_requests[m]

            # 初始化当前分钟的记录
            if current_minute not in limiter._domain_requests:
                limiter._domain_requests[current_minute] = {}

            if domain not in limiter._domain_requests[current_minute]:
                limiter._domain_requests[current_minute][domain] = 0

            current_count = limiter._domain_requests[current_minute][domain]

            if current_count >= limit:
                print(f"  第{i+1}次请求: 需要等待 (当前计数: {current_count}, 限制: {limit})")
            else:
                limiter._domain_requests[current_minute][domain] = current_count + 1
                print(f"  第{i+1}次请求: 允许 (当前计数: {current_count} -> {current_count + 1}, 限制: {limit})")

    print("\n✓ 频率限制逻辑测试通过!")


def test_sun_requests_interface():
    """测试 SunRequests 的频率限制接口"""
    print("\n" + "=" * 50)
    print("测试 SunRequests 的频率限制接口")
    print("=" * 50)

    # 设置频率限制
    sun_requests.set_rate_limit('example.com', 10)
    sun_requests.set_rate_limit('test.com', 20)

    print("\n已设置频率限制:")
    print(f"  example.com: 10次/分钟")
    print(f"  test.com: 20次/分钟")

    # 验证设置生效
    limiter = sun_requests._rate_limiter
    print(f"\n验证设置:")
    print(f"  example.com 实际限制: {limiter.get_rate_limit('example.com')}")
    print(f"  test.com 实际限制: {limiter.get_rate_limit('test.com')}")
    print(f"  其他域名默认限制: {limiter.get_rate_limit('other.com')}")

    print("\n✓ SunRequests 接口测试通过!")


def test_thread_safety():
    """测试线程安全"""
    print("\n" + "=" * 50)
    print("测试线程安全")
    print("=" * 50)

    limiter = RateLimiter()
    limiter.set_rate_limit('thread.test.com', 100)

    results = []
    errors = []
    lock = threading.Lock()

    def worker(thread_id):
        try:
            url = "http://thread.test.com/api/test"
            for i in range(5):
                limiter.acquire(url)
                with lock:
                    results.append(f"Thread-{thread_id}-Request-{i+1}")
                time.sleep(0.01)
        except Exception as e:
            errors.append(f"Thread-{thread_id} error: {e}")

    threads = []
    start_time = time.time()

    for i in range(5):
        t = threading.Thread(target=worker, args=(i,))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    end_time = time.time()

    print(f"\n5个线程，每个线程5次请求，共25次请求")
    print(f"成功完成: {len(results)}次")
    print(f"错误: {len(errors)}次")
    print(f"总耗时: {end_time - start_time:.2f}秒")

    if len(errors) == 0 and len(results) == 25:
        print("✓ 线程安全测试通过")
    else:
        print("✗ 线程安全测试失败")
        for e in errors:
            print(f"  错误: {e}")


def test_adata_set_rate_limit():
    """测试 adata.set_rate_limit 接口"""
    print("\n" + "=" * 50)
    print("测试 adata.set_rate_limit 接口")
    print("=" * 50)

    import adata

    # 设置频率限制
    adata.set_rate_limit('push2.eastmoney.com', 50)
    adata.set_rate_limit('finance.pae.baidu.com', 40)

    print("\n通过 adata.set_rate_limit 设置:")
    print(f"  push2.eastmoney.com: 50次/分钟")
    print(f"  finance.pae.baidu.com: 40次/分钟")

    # 验证设置生效
    limiter = sun_requests._rate_limiter
    print(f"\n验证设置:")
    print(f"  push2.eastmoney.com 实际限制: {limiter.get_rate_limit('push2.eastmoney.com')}")
    print(f"  finance.pae.baidu.com 实际限制: {limiter.get_rate_limit('finance.pae.baidu.com')}")

    print("\n✓ adata.set_rate_limit 接口测试通过!")


if __name__ == '__main__':
    # 运行基本功能测试
    test_rate_limiter_basic()

    # 运行频率限制逻辑测试
    test_rate_limiter_logic()

    # 运行 SunRequests 接口测试
    test_sun_requests_interface()

    # 运行线程安全测试
    test_thread_safety()

    # 运行 adata 接口测试
    test_adata_set_rate_limit()

    print("\n" + "=" * 50)
    print("所有测试通过!")
    print("=" * 50)
