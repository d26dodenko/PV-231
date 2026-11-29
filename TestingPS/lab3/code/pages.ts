import type { Page } from "@playwright/test";

export type Account = { fullName: string; email: string; password: string };

export class AuthPage {
  constructor(private readonly page: Page) {}

  async register(account: Account) {
    await this.page.goto("/signup");
    await this.page.getByPlaceholder("Name", { exact: true }).fill(account.fullName);
    await this.page.getByPlaceholder("Email", { exact: true }).fill(account.email);
    await this.page.getByPlaceholder("Password", { exact: true }).fill(account.password);
    await this.page.getByRole("button", { name: "Sign Up", exact: true }).click();
  }

  async login(account: Account) {
    await this.page.goto("/login");
    await this.page.getByLabel("Email").fill(account.email);
    await this.page.getByLabel("Password").fill(account.password);
    await this.page.getByRole("button", { name: "Login", exact: true }).click();
    await this.page.getByRole("button", { name: "Logout", exact: true }).waitFor();
  }

  async logout() {
    await this.page.getByRole("button", { name: "Logout", exact: true }).click();
  }
}

export class CatalogPage {
  constructor(private readonly page: Page) {}

  card(title: string) {
    return this.page.getByRole("article").filter({ has: this.page.getByRole("heading", { name: title, exact: true }) });
  }

  async search(query: string) {
    await this.page.goto("/products");
    await this.page.getByRole("searchbox", { name: "Search products" }).fill(query);
  }

  async addToCart(title: string, size: string) {
    await this.page.goto("/products");
    const card = this.card(title);
    await card.getByRole("combobox").selectOption(size);
    const added = this.page.waitForResponse((response) =>
      response.url().endsWith("/api/cart/add") && response.status() === 201,
    );
    await card.getByRole("button", { name: "Add to cart" }).click();
    await added;
  }
}

export class CartPage {
  constructor(private readonly page: Page) {}

  async open() {
    await this.page.getByRole("navigation").getByRole("link", { name: /^Cart/ }).first().click();
  }

  async checkout() {
    await this.page.getByRole("button", { name: "Proceed to Checkout" }).click();
  }
}

export class CheckoutPage {
  constructor(private readonly page: Page) {}

  async placeOrder(email: string) {
    const values = {
      "First name": "Demo", "Last name": "Buyer", Email: email,
      Address: "1 Test Street", City: "Testville", "Pin code": "123456",
    };
    for (const [label, value] of Object.entries(values)) {
      await this.page.getByLabel(new RegExp("^" + label, "i")).fill(value);
    }
    await this.page.getByRole("button", { name: "Place Order" }).click();
  }
}
