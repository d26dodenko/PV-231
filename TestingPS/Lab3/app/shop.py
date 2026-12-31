class ShopService:
    def __init__(self):
        self.users = {}
        self.products = [
            {"id": 1, "name": "Laptop", "price": 1000.0},
            {"id": 2, "name": "Mouse", "price": 25.0},
            {"id": 3, "name": "Keyboard", "price": 75.0},
        ]
        self.cart = []
        self.current_user = None

    def register(self, email: str, password: str) -> bool:
        if not email or "@" not in email or len(password) < 6:
            return False
        if email in self.users:
            return False
        self.users[email] = password
        return True

    def login(self, email: str, password: str) -> bool:
        if self.users.get(email) == password:
            self.current_user = email
            return True
        return False

    def search(self, query: str) -> list:
        q = query.lower().strip()
        return [p for p in self.products if q in p["name"].lower()]

    def add_to_cart(self, product_id: int) -> bool:
        for p in self.products:
            if p["id"] == product_id:
                self.cart.append(p)
                return True
        return False

    def checkout(self) -> float:
        if not self.current_user or not self.cart:
            return 0.0
        total = sum(item["price"] for item in self.cart)
        self.cart.clear()
        return total

    def logout(self) -> None:
        self.current_user = None

        