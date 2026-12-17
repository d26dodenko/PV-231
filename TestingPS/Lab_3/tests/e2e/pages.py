from playwright.sync_api import Page


class LoginPage:
    def __init__(self, page: Page):
        self.page = page
        self.username = page.get_by_label("Имя пользователя")
        self.password = page.get_by_label("Пароль")

    def sign_in(self, username: str):
        self.username.fill(username)
        self.password.fill("Lab3-local-472!")
        self.page.get_by_role("button", name="Войти").click()


class LobbyPage:
    def __init__(self, page: Page):
        self.page = page
        self.roulette = page.get_by_role("link", name="Рулетка", exact=True).and_(page.locator(".game"))
        self.logout = page.get_by_role("link", name="Выйти")
        self.balance = page.locator(".kpi__item").filter(has_text="Баланс").locator(".kpi__value")

    def deposit(self, amount: str):
        self.page.get_by_role("button", name="Пополнить").click()
        dialog = self.page.get_by_role("dialog")
        dialog.get_by_label("Amount").fill(amount)
        dialog.get_by_role("button", name="Deposit").click()


class RoulettePage:
    def __init__(self, page: Page):
        self.page = page
        self.title = page.get_by_role("heading", name="Рулетка")
        self.bet = page.locator("#id_bet")
        self.color = page.locator("#id_bet_on")
        self.number = page.locator("#rlNumber")
        self.result_color = page.locator("#rlColor")
        self.win = page.locator("#rlWin")
        self.balance = page.locator("#rlBalance")

    def save_bet(self, amount: str, color: str):
        self.bet.fill(amount)
        self.color.select_option(color)
        self.page.get_by_role("button", name="Сохранить ставку").click()
