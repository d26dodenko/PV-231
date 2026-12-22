def add(a: float, b: float) -> float:
    return a + b

def divide(a: float, b: float) -> float:
    if b == 0:
        raise ValueError("Деление на ноль")
    return a / b

def calculate_discount(price: float, percent: float) -> float:
    if price < 0 or not 0 <= percent <= 100:
        raise ValueError("Некорректная цена или скидка")
    if percent >= 50:
        return price * (1 - percent / 100)
    return price * (1 - percent / 100)
