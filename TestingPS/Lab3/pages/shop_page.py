from playwright.sync_api import Page


class ShopPage:
    def __init__(self, page: Page, base_url: str = "http://localhost:3000"):
        self.page = page
        self.base_url = base_url

        # Locators (Page Object Model)
        self.register_link = page.locator("a[href*='register'], button:has-text('Register')")
        self.login_link = page.locator("a[href*='login'], button:has-text('Login')")
        self.email_input = page.locator("input[type='email'], input[name='email']")
        self.password_input = page.locator("input[type='password'], input[name='password']")
        self.submit_button = page.locator("button[type='submit']")
        self.search_input = page.locator("input[type='search'], input[placeholder*='Search']")
        self.add_to_cart_button = page.locator("button:has-text('Add to cart'), button:has-text('Add')")
        self.cart_link = page.locator("a[href*='cart'], button:has-text('Cart')")
        self.checkout_button = page.locator("button:has-text('Checkout'), button:has-text('Place Order')")
        self.logout_button = page.locator("button:has-text('Logout'), a:has-text('Logout')")

    def open(self):
        self.page.goto(self.base_url)

    def register(self, email: str, password: str):
        self.register_link.first.click()
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.submit_button.click()

    def login(self, email: str, password: str):
        self.login_link.first.click()
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.submit_button.click()

    def search_product(self, query: str):
        self.search_input.fill(query)
        self.search_input.press("Enter")

    def add_first_product_to_cart(self):
        self.add_to_cart_button.first.click()

    def checkout(self):
        self.cart_link.first.click()
        self.checkout_button.click()

    def logout(self):
        self.logout_button.first.click()