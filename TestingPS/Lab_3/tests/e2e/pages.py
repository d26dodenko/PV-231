"""Page Object Model для E2E-тестов магазина «Буква»."""


class AccountPage:
    """Страницы регистрации, входа и выхода."""

    def __init__(self, page, base_url):
        self.page = page
        self.base_url = base_url

    def open_register(self):
        self.page.goto(f"{self.base_url}/register")
        return self

    def register(self, name, email, password):
        self.page.fill('input[name="name"]', name)
        self.page.fill('input[name="email"]', email)
        self.page.fill('input[name="password"]', password)
        self.page.get_by_test_id("register-submit").click()
        return self

    def login(self, email, password):
        self.page.goto(f"{self.base_url}/login")
        self.page.fill('input[name="email"]', email)
        self.page.fill('input[name="password"]', password)
        self.page.get_by_test_id("login-submit").click()
        return self

    def logout(self):
        self.page.get_by_test_id("logout-button").click()
        return self

    def flash_texts(self):
        return self.page.get_by_test_id("flash").all_inner_texts()

    def greeting(self):
        return self.page.get_by_test_id("user-greeting")


class CatalogPage:
    """Страница каталога: поиск и добавление книги в корзину."""

    def __init__(self, page, base_url):
        self.page = page
        self.base_url = base_url

    def open(self):
        self.page.goto(f"{self.base_url}/")
        return self

    def search(self, query):
        self.page.fill('input[name="q"]', query)
        self.page.get_by_test_id("search-button").click()
        return self

    def product_titles(self):
        return self.page.locator(".product-card h3").all_inner_texts()

    def add_to_cart(self, title):
        card = self.page.locator(".product-card").filter(has_text=title)
        card.get_by_test_id("add-to-cart").click()
        return self

    def cart_link_text(self):
        return self.page.get_by_test_id("cart-link").inner_text()


class CartPage:
    """Страница корзины: количество, промокод, оформление."""

    def __init__(self, page, base_url):
        self.page = page
        self.base_url = base_url

    def open(self):
        self.page.goto(f"{self.base_url}/cart")
        return self

    def update_quantity(self, title, quantity):
        row = self.page.locator('[data-testid="cart-item"]').filter(has_text=title)
        row.locator('input[name="qty"]').fill(str(quantity))
        row.get_by_role("button", name="Обновить").click()
        return self

    def remove(self, title):
        row = self.page.locator('[data-testid="cart-item"]').filter(has_text=title)
        row.get_by_role("button", name="Удалить").click()
        return self

    def apply_promo(self, code):
        self.page.fill('input[name="code"]', code)
        self.page.get_by_role("button", name="Применить").click()
        return self

    def checkout(self):
        self.page.get_by_test_id("checkout-button").click()
        return self

    def confirm_order(self):
        self.page.get_by_test_id("confirm-order").click()
        return self

    def total(self):
        return self.page.get_by_test_id("cart-total").inner_text()

    def payable(self):
        return self.page.get_by_test_id("payable-total").inner_text()

    def discount(self):
        return self.page.get_by_test_id("discount").inner_text()


class OrderPage:
    """Страница оформленного заказа."""

    def __init__(self, page):
        self.page = page

    def title(self):
        return self.page.get_by_test_id("order-title").inner_text()

    def total(self):
        return self.page.get_by_test_id("order-total").inner_text()
