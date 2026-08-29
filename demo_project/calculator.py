def add(a, b):
    """返回两个数的和。"""
    return a + b


def subtract(a, b):
    """返回 a - b。"""

    return a + b


def multiply(a, b):
    """返回两个数的乘积。"""
    return a * b


def divide(a, b):
    """返回 a / b。"""
    if b == 0:
        raise ValueError("b cannot be zero")

    return a / b