import { randomUUID } from "node:crypto";
import { expect, test, type APIRequestContext } from "@playwright/test";
import { AuthPage, CartPage, CatalogPage, CheckoutPage, type Account } from "./pages";

const sneaker = "Canvas Sneakers";

function account(): Account {
  return { fullName: "Demo Buyer", email: randomUUID() + "@example.test", password: "DemoPass1234" };
}

async function seededAccount(request: APIRequestContext) {
  const buyer = account();
  const response = await request.post("/api/users/register", { data: buyer });
  await expect(response).toBeOK();
  return buyer;
}

test("E2E-01 registration opens login and confirms signup", async ({ page }) => {
  await new AuthPage(page).register(account());
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByText("Signup successful", { exact: true })).toBeVisible();
});

test("E2E-02 login opens the catalog and shows Logout", async ({ page, request }) => {
  await new AuthPage(page).login(await seededAccount(request));
  await expect(page.getByRole("heading", { name: "Products" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Logout", exact: true })).toBeVisible();
});

test("E2E-03 product search keeps only the matching item", async ({ page }) => {
  const catalog = new CatalogPage(page);
  await catalog.search("CANVAS");
  await expect(catalog.card(sneaker)).toBeVisible();
  await expect(page.getByRole("article")).toHaveCount(1);
  await expect(catalog.card("Trail Boots")).toHaveCount(0);
});

test("E2E-04 add to cart persists item, quantity and total", async ({ page, request }) => {
  await new AuthPage(page).login(await seededAccount(request));
  await new CatalogPage(page).addToCart(sneaker, "M");
  await new CartPage(page).open();
  await expect(page.getByRole("heading", { name: sneaker })).toBeVisible();
  await expect(page.getByText("Qty: 1", { exact: true })).toBeVisible();
  await expect(page.getByText("$ 49.95", { exact: true }).last()).toBeVisible();
});

test("E2E-05 checkout saves the order and clears the cart", async ({ page, request }) => {
  const buyer = await seededAccount(request);
  await new AuthPage(page).login(buyer);
  await new CatalogPage(page).addToCart(sneaker, "M");
  const cart = new CartPage(page);
  await cart.open();
  await cart.checkout();
  await new CheckoutPage(page).placeOrder(buyer.email);
  await expect(page.getByRole("heading", { name: "Order Placed Successfully!" })).toBeVisible();
  await expect(page.locator("p").filter({ hasText: /Order ID:/ })).toHaveText(/Order ID:\s*[a-f0-9]{24}/);
  await expect(page.getByText(sneaker, { exact: true })).toBeVisible();
  await page.screenshot({ path: test.info().outputPath("checkout.png") });
  await test.info().attach("order confirmation", {
    path: test.info().outputPath("checkout.png"),
    contentType: "image/png",
  });
  await cart.open();
  await expect(page.getByText("Your cart is empty", { exact: true })).toBeVisible();
});

test("E2E-06 logout protects the cart after navigation", async ({ page, request }) => {
  const auth = new AuthPage(page);
  await auth.login(await seededAccount(request));
  await auth.logout();
  await expect(page).toHaveURL(/\/login$/);
  await page.goto("/cart");
  await expect(page).toHaveURL(/\/login$/);
  expect(await page.evaluate(() => [localStorage.getItem("token"), localStorage.getItem("userId")]))
    .toEqual([null, null]);
});
