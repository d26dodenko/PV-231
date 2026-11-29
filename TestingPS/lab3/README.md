# Лабораторная работа № 3

## «Автоматизация UI-тестов и построение CI/CD-пайплайна с блокирующими quality gates»

Освоить UI-автоматизацию, паттерны проектирования тестов, встраивание тестов в пайплайн непрерывной интеграции и настройку блокирующих quality gates, при которых падение тестов останавливает сборку и релиз.

---

**Выполнил:** Василенко Илья, ПВ-231.

**Ветка:** `Vasilenko_Ilya`.

**Объект тестирования:** учебный интернет-магазин «Точка» — Python, SQLite и JavaScript. Реализованы регистрация, вход, поиск, корзина, оформление заказа и выход. Магазин запускается локально и не принимает реальные платежи.

---

## Задание

### Часть 1. UI-автоматизация

Для автоматизации использован Playwright и паттерн Page Object. Каждый объект содержит действия своей страницы, а сценарии проверяют ожидаемый результат. Ниже приведены реальные фрагменты исходников и скриншоты отчётов их запуска.

#### Регистрация пользователя

Код `RegisterPage` — фрагмент `tests/e2e/pages.cjs`:

```javascript
const { expect } = require('playwright/test');

class RegisterPage {
  constructor(page) { this.page = page; }
  async goto() { await this.page.goto('/signup'); }
  async register({ name, email, password }) {
    await this.page.getByLabel('Имя', { exact: true }).fill(name);
    await this.page.getByLabel('Email', { exact: true }).fill(email);
    await this.page.getByLabel('Пароль', { exact: true }).fill(password);
    await this.page.getByRole('button', { name: 'Зарегистрироваться', exact: true }).click();
  }
}
```

Код тестов — фрагмент `tests/e2e/scenarios/shop.spec.cjs`:

```javascript
const { randomUUID } = require('node:crypto');
const { test, expect, address } = require('../fixtures.cjs');
const { RegisterPage, LoginPage, CatalogPage, CartPage, CheckoutPage, Navbar } = require('../pages.cjs');

test('E2E-01 регистрация нового пользователя через UI', async ({ page }) => {
  const register = new RegisterPage(page); await register.goto();
  await register.register({ name: 'Илья Василенко', email: `new-${randomUUID()}@example.com`, password: 'Password123' });
  await expect(page).toHaveURL('/login');
  await expect(page.getByRole('status')).toHaveText('Аккаунт создан. Войдите в магазин');
});
```


Успешный прогон теста регистрации нового пользователя:

![Успешный прогон теста регистрации нового пользователя](images/1.png)

**Результат:** после отправки формы открывается `/login`, появляется сообщение «Аккаунт создан. Войдите в магазин». Email с UUID исключает конфликт данных при повторных запусках.

#### Авторизация

Код `LoginPage` — фрагмент `tests/e2e/pages.cjs`:

```javascript
const { expect } = require('playwright/test');

class LoginPage {
  constructor(page) { this.page = page; }
  async goto() { await this.page.goto('/login'); }
  async login({ email, password }) {
    await this.page.getByLabel('Email', { exact: true }).fill(email);
    await this.page.getByLabel('Пароль', { exact: true }).fill(password);
    await this.page.getByRole('button', { name: 'Войти в аккаунт', exact: true }).click();
  }
}
```

Код тестов — фрагмент `tests/e2e/scenarios/shop.spec.cjs`:

```javascript
const { randomUUID } = require('node:crypto');
const { test, expect, address } = require('../fixtures.cjs');
const { RegisterPage, LoginPage, CatalogPage, CartPage, CheckoutPage, Navbar } = require('../pages.cjs');

async function signIn(page, account) {
  const login = new LoginPage(page); await login.goto(); await login.login(account);
  await expect(page).toHaveURL('/products');
  await expect(page.getByRole('button', { name: 'Выйти', exact: true })).toBeVisible();
}

test('E2E-02 вход в систему и сохранение сессии при перезагрузке', async ({ page, account }) => {
  await signIn(page, account); await page.reload();
  await expect(page.getByRole('button', { name: 'Выйти', exact: true })).toBeVisible();
  await expect(page.locator('nav')).toContainText(account.name);
});

test('E2E-07 повторный email и неверный пароль показывают ошибку', async ({ page, account }) => {
  const register = new RegisterPage(page); await register.goto(); await register.register(account);
  await expect(page.getByRole('status')).toHaveText('Пользователь с таким email уже существует');
  await expect(page).toHaveURL('/signup');
  const login = new LoginPage(page); await login.goto(); await login.login({ ...account, password: 'Wrong123' });
  await expect(page.getByRole('status')).toHaveText('Неверный email или пароль');
  await expect(page).toHaveURL('/login');
});
```


Успешный прогон теста входа в систему:

![Успешный прогон теста входа в систему](images/2.png)


Успешный прогон негативных проверок форм:

![Успешный прогон негативных проверок форм](images/3.png)

**Результат:** правильный пароль открывает каталог, в навигации отображается пользователь и кнопка выхода. После перезагрузки сессия сохраняется. Повторный email и неверный пароль вызывают предусмотренные сообщения об ошибке; соответствующий тест при этом проходит, поскольку отказ ожидаемый.

Пользователь для негативного сценария создаётся fixture до начала теста. Проверка не зависит от того, запускался ли ранее другой сценарий регистрации.

#### Поиск товара, корзина, оформление заказа и выход из системы

Код `CatalogPage` — фрагмент `tests/e2e/pages.cjs`:

```javascript
const { expect } = require('playwright/test');

class CatalogPage {
  constructor(page) { this.page = page; }
  async goto() { await this.page.goto('/products'); }
  async search(value) {
    await this.page.getByLabel('Найти в каталоге').fill(value);
    await this.page.getByRole('button', { name: 'Найти', exact: true }).click();
  }
  product(id) { return this.page.getByTestId(`product-${id}`); }
  async add(id) {
    await this.product(id).getByRole('button', { name: 'В корзину', exact: true }).click();
    await expect(this.page.getByRole('status')).toHaveText('Товар добавлен в корзину');
  }
}
```

Код `CartPage` — фрагмент `tests/e2e/pages.cjs`:

```javascript
const { expect } = require('playwright/test');

class CartPage {
  constructor(page) { this.page = page; }
  async goto() { await this.page.goto('/cart'); }
  item(id) { return this.page.getByTestId(`cart-item-${id}`); }
  async quantity(id, amount) {
    await this.item(id).getByLabel('Количество', { exact: true }).fill(String(amount));
    await this.item(id).getByRole('button', { name: 'Обновить', exact: true }).click();
    await expect(this.item(id).getByLabel('Количество', { exact: true })).toHaveValue(String(amount));
  }
  async remove(id) { await this.item(id).getByRole('button', { name: 'Удалить', exact: true }).click(); }
  async checkout() { await this.page.getByRole('link', { name: 'Оформить заказ', exact: true }).click(); }
}
```

Код `CheckoutPage` — фрагмент `tests/e2e/pages.cjs`:

```javascript
const { expect } = require('playwright/test');

class CheckoutPage {
  constructor(page) { this.page = page; }
  async fillShipping(address) {
    await this.page.getByLabel('Получатель', { exact: true }).fill(address.name);
    await this.page.getByLabel('Город', { exact: true }).fill(address.city);
    await this.page.getByLabel('Адрес', { exact: true }).fill(address.address);
    await this.page.getByLabel('Индекс', { exact: true }).fill(address.postal_code);
  }
  async placeOrder() { await this.page.getByRole('button', { name: 'Подтвердить заказ', exact: true }).click(); }
}
```

Код `Navbar` — фрагмент `tests/e2e/pages.cjs`:

```javascript
const { expect } = require('playwright/test');

class Navbar {
  constructor(page) { this.page = page; }
  async logout() { await this.page.getByRole('button', { name: 'Выйти', exact: true }).click(); }
}
```

Код тестов — фрагмент `tests/e2e/scenarios/shop.spec.cjs`:

```javascript
const { randomUUID } = require('node:crypto');
const { test, expect, address } = require('../fixtures.cjs');
const { RegisterPage, LoginPage, CatalogPage, CartPage, CheckoutPage, Navbar } = require('../pages.cjs');

async function signIn(page, account) {
  const login = new LoginPage(page); await login.goto(); await login.login(account);
  await expect(page).toHaveURL('/products');
  await expect(page.getByRole('button', { name: 'Выйти', exact: true })).toBeVisible();
}

test('E2E-03 поиск действительно фильтрует каталог', async ({ page }) => {
  const catalog = new CatalogPage(page); await catalog.goto();
  await expect(page.locator('article.product')).toHaveCount(6);
  await catalog.search('НАУШНИКИ');
  await expect(page.locator('article.product')).toHaveCount(1);
  await expect(catalog.product(1).getByRole('heading')).toHaveText('Наушники Studio');
  await catalog.search('несуществующий товар');
  await expect(page.getByText('Товары не найдены', { exact: true })).toBeVisible();
});

test('E2E-04 добавление в корзину, количество и итог', async ({ page, account }) => {
  await signIn(page, account);
  const catalog = new CatalogPage(page); await catalog.add(1);
  const cart = new CartPage(page); await cart.goto();
  await expect(cart.item(1)).toContainText('Наушники Studio');
  await expect(page.getByTestId('total')).toContainText(/2\s*790/);
  await cart.quantity(1, 3);
  await expect(page.getByTestId('total')).toContainText(/7\s*470/);
  await expect(page.getByTestId('delivery')).toContainText(/0/);
});

test('E2E-05 заказ сохраняется и очищает корзину', async ({ page, account }) => {
  await signIn(page, account);
  await new CatalogPage(page).add(1);
  const cart = new CartPage(page); await cart.goto(); await cart.checkout();
  const checkout = new CheckoutPage(page); await checkout.fillShipping(address); await checkout.placeOrder();
  await expect(page).toHaveURL(/\/placed\?order=\d+/);
  await expect(page.getByRole('heading', { name: 'Заказ успешно оформлен', exact: true })).toBeVisible();
  await expect(page.getByTestId('total')).toContainText(/2\s*790/);
  await page.screenshot({ path: 'reports/order-success.png', fullPage: true });
  await page.goto('/orders'); await expect(page.getByRole('article')).toContainText('Наушники Studio');
  await cart.goto(); await expect(page.getByText('Корзина пуста', { exact: true })).toBeVisible();
});

test('E2E-06 выход закрывает доступ к корзине', async ({ page, account }) => {
  await signIn(page, account); await new Navbar(page).logout();
  await expect(page).toHaveURL('/login');
  await page.goto('/cart'); await expect(page).toHaveURL('/login');
  await expect(page.getByRole('button', { name: 'Выйти', exact: true })).toHaveCount(0);
});

test('E2E-08 удаление последнего товара делает корзину пустой', async ({ page, account }) => {
  await signIn(page, account); await new CatalogPage(page).add(2);
  const cart = new CartPage(page); await cart.goto(); await cart.remove(2);
  await expect(page.getByText('Корзина пуста', { exact: true })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Оформить заказ', exact: true })).toHaveCount(0);
});
```


Успешный прогон теста поиска товара:

![Успешный прогон теста поиска товара](images/4.png)

Поиск проверяется по изменению результатов: из шести товаров остаётся одна карточка наушников, а отсутствующий запрос возвращает пустой результат. Открытие каталога без фильтрации не считается проверкой поиска.


Успешный прогон добавления товара и изменения количества в корзине:

![Успешный прогон добавления товара и изменения количества в корзине](images/5.png)

Проверяются название товара, количество, итоговая сумма и бесплатная доставка при достижении порога 5 000 ₽. Для одного товара стоимостью 2 490 ₽ итог с доставкой равен 2 790 ₽; для трёх таких товаров — 7 470 ₽.


Успешный прогон оформления заказа:

![Успешный прогон оформления заказа](images/6.png)


Страница магазина после успешного оформления заказа:

![Страница магазина после успешного оформления заказа](images/12.png)

Заказ должен появиться в истории, а корзина — очиститься. Проверяется не только переход на страницу успеха, но и сохранённое состояние приложения.


Успешный прогон выхода из системы:

![Успешный прогон выхода из системы](images/7.png)


Успешный прогон удаления последнего товара из корзины:

![Успешный прогон удаления последнего товара из корзины](images/8.png)

#### Упавший прогон и анализ ошибки

Для демонстрации отказа отдельно запущен тест с заведомо неверным ожиданием. Обычный прогон исключает этот файл.

Код `tests/e2e/scenarios/failure-probe.spec.cjs`:


```javascript
// Только демонстрационный запуск: DEMO_UI_FAILURE=1. Основной прогон исключает этот файл.
const { test, expect } = require('../fixtures.cjs');
test('DEMO заведомо неверное ожидание заголовка', async ({ page }) => {
  await page.goto('/products');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Заведомо неверный заголовок');
});
```


Упавший прогон теста с неверным ожиданием заголовка:

![Упавший прогон теста с неверным ожиданием заголовка](images/9.png)

**Причина:** тест ожидал «Заведомо неверный заголовок», а приложение показало «Техника на каждый день.». Playwright дождался окончания таймаута и завершил тест с ошибкой `toHaveText` и кодом возврата 1. Сохранены скриншот, error context и trace.

**Исправление:** в обычном сценарии проверяется фактический заголовок или конкретный результат действия. Демонстрационный файл включается только явно и не входит в основной набор восьми тестов. Это контролируемый отказ проверки, а не заявление о найденном дефекте магазина.

В отчёте Playwright на скриншоте показаны ожидаемый и фактический текст, таймаут и строка ошибки.

#### Общий результат UI-тестов


Общий отчёт успешного прогона Playwright:

![Общий отчёт успешного прогона Playwright](images/11.png)

**Результат:** 8 passed, 0 failed, 0 skipped, 0 flaky. Сценарии выполнены в Chromium-совместимом Google Chrome через Playwright 1.62.1.

В подготовительной среде HTTP-подключения к localhost заблокированы. Поэтому этот локальный прогон использовал WSGI-адаптер через stdin/stdout: запросы обрабатывали настоящий Python-сервер и настоящая SQLite, без подмены бизнес-логики и ответов. Обычный запуск и CI настроены на HTTP; его результат должен быть подтверждён после загрузки. Скриншоты выше — настоящие страницы Playwright HTML report, а не нарисованные результаты.

#### Подготовка тестовых данных

Fixture создаёт нового пользователя с уникальным email. Для регистрации используется UI; при подготовке остальных сценариев пользователь создаётся через API, после чего вход выполняется через интерфейс. Для каждого запуска используется отдельная тестовая БД.

Код `tests/e2e/fixtures.cjs`:


```javascript
const { test: base, expect } = require('playwright/test');
const { randomUUID } = require('node:crypto');
const { startBridge } = require('./bridge.cjs');

const test = base.extend({
  bridge: [async ({ context }, use) => {
    if (process.env.LAB3_TRANSPORT !== 'stdio') { await use(null); return; }
    const bridge = startBridge();
    await context.route('http://shop.test/**', async route => {
      const request = route.request();
      const result = await bridge.call({ url: request.url(), method: request.method(),
        headers: await request.allHeaders(), body: request.postDataBuffer()?.toString('base64') || '' });
      await route.fulfill({ status: result.status, headers: result.headers, body: Buffer.from(result.body, 'base64') });
    });
    await use(bridge); bridge.stop();
  }, { auto: true }],
  account: async ({ request, bridge }, use) => {
    const account = { name: 'Илья Василенко', email: `lab3-${randomUUID()}@example.com`, password: 'Password123' };
    if (bridge) {
      const response = await bridge.call({ url: 'http://shop.test/api/session', method: 'GET' });
      const { csrf } = JSON.parse(Buffer.from(response.body, 'base64').toString());
      const result = await bridge.call({ url: 'http://shop.test/api/register', method: 'POST',
        headers: { 'content-type': 'application/json', 'x-csrf-token': csrf,
                   cookie: response.headers['Set-Cookie'].split(';')[0] },
        body: Buffer.from(JSON.stringify(account)).toString('base64') });
      expect(result.status).toBe(200);
    } else {
      const session = await request.get('/api/session'); expect(session.ok()).toBeTruthy();
      const { csrf } = await session.json();
      const registration = await request.post('/api/register', { data: account, headers: { 'X-CSRF-Token': csrf } });
      expect(registration.ok()).toBeTruthy();
    }
    await use(account);
  },
});
const address = { name: 'Илья Василенко', city: 'Белгород', address: 'ул. Учебная, 10', postal_code: '308000' };
module.exports = { test, expect, address };
```

### Часть 2. Пирамида тестирования

Пирамида включает три уровня:


Пирамида тестирования реализованного магазина:

![Пирамида тестирования реализованного магазина](images/10.png)

| Уровень | Количество | Доля | Что проверяется и почему |
|---|---:|---:|---|
| Unit | 55 | 67,9% | Валидация, граничные значения, денежные расчёты и пароли. Выполняются быстро без БД и браузера, поэтому образуют основание пирамиды. |
| Integration | 18 | 22,2% | Маршруты API вместе с SQLite: пользователи, сессии, CSRF, изоляция корзин, сохранение заказов. Проверяют взаимодействие компонентов. |
| E2E | 8 | 9,9% | Основные пользовательские пути через интерфейс. Их меньше, поскольку запуск браузера и поддержка сценариев дороже. |
| **Всего** | **81** | **100%** | Демонстрационный заведомо падающий тест в количество не включён. |

Распределение рассчитано по фактически реализованным тестам. Отдельные правила проверяются на нижнем уровне, связи компонентов — на среднем, а работа системы с точки зрения пользователя — на верхнем.

Unit-тесты находятся в test_domain.py, интеграционные — в test_api.py. Локально успешно выполнены все **73 Python-проверки**.

### Часть 3. CI/CD и quality gates

#### Конфигурация GitHub Actions

Ниже приведена конфигурация для файла `.github/workflows/ci.yml` **в корне репозитория**. Он запускается при каждом push, pull request и вручную через workflow_dispatch. Push в `Vasilenko_Ilya` также запускает проверки.

Код `.github/workflows/ci.yml`:


```yaml
name: Lab3

on:
  push:
  pull_request:
  workflow_dispatch:
    inputs:
      failure:
        description: 'Демонстрация блокировки (none = обычный прогон)'
        type: choice
        default: none
        options: [none, unit, coverage, security, e2e]

permissions:
  contents: read

concurrency:
  group: lab3-${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true

defaults:
  run:
    working-directory: TestingPS/lab3

env:
  PYTHONUTF8: '1'
  PIP_DISABLE_PIP_VERSION_CHECK: '1'
  LAB3_DEMO: ${{ github.event_name == 'workflow_dispatch' && inputs.failure || github.event_name == 'push' && contains(github.event.head_commit.message, '[lab3-demo:unit]') && 'unit' || github.event_name == 'push' && contains(github.event.head_commit.message, '[lab3-demo:coverage]') && 'coverage' || github.event_name == 'push' && contains(github.event.head_commit.message, '[lab3-demo:security]') && 'security' || github.event_name == 'push' && contains(github.event.head_commit.message, '[lab3-demo:e2e]') && 'e2e' || 'none' }}

jobs:
  unit:
    name: Lab3 / unit
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: pip
          cache-dependency-path: TestingPS/lab3/requirements-dev.txt
      - run: python -m pip install -r requirements-dev.txt
      - name: Lint
        run: python -m ruff check shop tests scripts
      - name: Unit tests and domain coverage >= 80%
        run: python -m pytest tests/unit -v --cov=shop.domain --cov-branch --cov-fail-under=80 --cov-report=term-missing --cov-report=xml:reports/unit-coverage.xml --cov-report=html:reports/unit-coverage --junitxml=reports/unit.xml
      - name: Prepare failing unit test
        if: ${{ env.LAB3_DEMO == 'unit' }}
        run: python scripts/demo_gate.py unit
      - name: Demonstrate unit failure
        if: ${{ env.LAB3_DEMO == 'unit' }}
        run: python -m pytest .tmp/gate-demo/test_failure.py -v --junitxml=reports/unit-failure.xml
      - name: Prepare uncovered code
        if: ${{ env.LAB3_DEMO == 'coverage' }}
        run: python scripts/demo_gate.py coverage
      - name: Demonstrate coverage failure
        if: ${{ env.LAB3_DEMO == 'coverage' }}
        run: python -m pytest .tmp/gate-demo/test_coverage.py --cov=.tmp/gate-demo --cov-branch --cov-fail-under=80 --cov-report=term-missing --cov-report=xml:reports/coverage-failure.xml
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: lab3-unit-reports
          path: TestingPS/lab3/reports/
          if-no-files-found: error
          retention-days: 14

  security:
    name: Lab3 / security
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - uses: actions/setup-node@v4
        with:
          node-version: '24'
          cache: npm
          cache-dependency-path: TestingPS/lab3/package-lock.json
      - run: python -m pip install -r requirements-dev.txt
      - run: npm ci --ignore-scripts
      - run: mkdir -p reports
      - name: Bandit blocks HIGH severity findings (including critical risks)
        run: python -m bandit -r shop -lll -f json -o reports/bandit.json
      - name: Audit Python dependencies (any known vulnerability blocks)
        run: python -m pip_audit -r requirements-dev.txt -f json -o reports/pip-audit.json
      - name: Audit JavaScript dependencies (critical blocks)
        run: npm audit --audit-level=critical --json > reports/npm-audit.json
      - name: Prepare isolated vulnerable dependency manifest
        if: ${{ env.LAB3_DEMO == 'security' }}
        run: python scripts/demo_gate.py security
      - name: Resolve demo lockfile without installing vulnerable code
        if: ${{ env.LAB3_DEMO == 'security' }}
        run: npm install --package-lock-only --ignore-scripts --no-audit --prefix .tmp/gate-demo
      - name: Demonstrate real critical vulnerability blocking
        if: ${{ env.LAB3_DEMO == 'security' }}
        run: npm audit --prefix .tmp/gate-demo --audit-level=critical --json > reports/security-failure.json
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: lab3-security-reports
          path: TestingPS/lab3/reports/
          if-no-files-found: error
          retention-days: 14

  integration:
    name: Lab3 / integration
    needs: unit
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: python -m pip install -r requirements-dev.txt
      - name: API + SQLite and combined application coverage >= 80%
        run: python -m pytest tests/unit tests/integration -v --cov=shop --cov-branch --cov-fail-under=80 --cov-report=term-missing --cov-report=xml:reports/coverage.xml --cov-report=html:reports/coverage --junitxml=reports/python.xml
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: lab3-integration-coverage
          path: TestingPS/lab3/reports/
          if-no-files-found: error
          retention-days: 14

  e2e:
    name: Lab3 / e2e
    needs: [integration, security]
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - uses: actions/setup-node@v4
        with:
          node-version: '24'
          cache: npm
          cache-dependency-path: TestingPS/lab3/package-lock.json
      - run: npm ci --ignore-scripts
      - run: npm run lint:ui
      - run: npx playwright install --with-deps chromium
      - name: Run E2E
        run: npm run test:e2e
      - name: Demonstrate failed UI assertion
        if: ${{ env.LAB3_DEMO == 'e2e' }}
        env:
          DEMO_UI_FAILURE: '1'
        run: npx playwright test failure-probe
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: lab3-playwright-reports
          path: |
            TestingPS/lab3/playwright-report/
            TestingPS/lab3/test-results/
            TestingPS/lab3/reports/
          if-no-files-found: error
          retention-days: 14

  build:
    name: Lab3 / build
    needs: [unit, integration, security, e2e]
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: python scripts/build.py
      - uses: actions/upload-artifact@v4
        with:
          name: lab3-build
          path: TestingPS/lab3/dist/shop.zip
          if-no-files-found: error

  release:
    name: Lab3 / release
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: lab3-build
          path: release
      - name: Promote tested artifact (educational release, no deployment)
        uses: actions/upload-artifact@v4
        with:
          name: lab3-release-candidate
          path: release/shop.zip
          if-no-files-found: error

  required:
    name: Lab3 / required
    if: always()
    needs: [unit, security, integration, e2e, build, release]
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: Require every stage to succeed, including skipped and cancelled states
        working-directory: .
        env:
          RESULTS: ${{ toJSON(needs) }}
        run: python -c "import json,os,sys; states=json.loads(os.environ['RESULTS']); print(states); sys.exit(any(item['result'] != 'success' for item in states.values()))"
```

#### Настроенные quality gates

| Проверка | Условие блокировки | Последствие |
|---|---|---|
| Ruff | Найдены ошибки Python | Unit job падает, следующие стадии блокируются. |
| Unit / integration | Хотя бы один тест не прошёл | Build и release не запускаются. |
| Coverage | Покрытие с учётом ветвей ниже 80% | pytest-cov возвращает ненулевой код, дальнейшая сборка блокируется. |
| Bandit | Найдена проблема HIGH | Security падает. У Bandit нет отдельного уровня CRITICAL. |
| pip-audit | Найдена известная уязвимость | Security падает; политика строже требования о critical. |
| npm audit | Найдена critical vulnerability | Security падает. |
| Playwright | Упал E2E-сценарий | Build и release пропускаются. |
| `Lab3 / required` | Любая стадия не имеет результата success | Итоговая обязательная проверка красная, в том числе при skipped/cancelled. |

У `build` явно указаны зависимости от unit, integration, security и e2e. У `release` — зависимость от build. Ошибки не подавляются с помощью `|| true`, `continue-on-error` или успешного `echo`.

В unit job измеряется покрытие чистой логики `shop.domain`. В integration job unit и integration запускаются совместно для измерения покрытия **всего пакета `shop`**. В обоих случаях действует реальный порог 80%.

Локальное дополнительное измерение встроенным `trace`:

| Модуль | Покрыто / исполняемых строк | Покрытие строк |
|---|---:|---:|
| `domain.py` | 61 / 61 | 100,00% |
| `store.py` | 114 / 115 | 99,13% |
| `app.py` | 119 / 136 | 87,50% |
| **Всего** | **294 / 312** | **94,23%** |

Это покрытие строк, а не результат pytest-cov или измерение ветвей. Результат измерения приведён в таблице выше. Значение pytest-cov и выполнение CI подтверждаются своим GitHub Actions run после push.

#### Подтверждение блокировки сборки и релиза

В workflow предусмотрены отдельные демонстрации отказов:

| Режим | Что происходит | Ожидаемый результат в GitHub Actions |
|---|---|---|
| `unit` | Запускается изолированный тест `2 + 2 == 5`. | Unit failed → build skipped → release skipped → required failed. |
| `coverage` | Проверяется модуль с непокрытыми функциями. | Coverage < 80% → job failed → build/release skipped. |
| `security` | npm audit проверяет отдельный lockfile с `minimist@0.0.8`. | Обнаруженная critical блокирует security и сборку; пакет не устанавливается и не исполняется. |
| `e2e` | Запускается показанное выше неверное ожидание заголовка. | E2E failed → build/release skipped, сохранены screenshot и trace. |

Демонстрации включаются явно через параметр `failure` либо маркер `[lab3-demo:...]` в сообщении push-коммита. Обычный push без маркера и любой PR не добавляют намеренные ошибки.

**Состояние подтверждений:** локальное падение UI-теста получено и показано выше. Скриншоты GitHub Actions «unit failed → build skipped», coverage gate и critical gate ещё не получены, поскольку commit/push по просьбе студента не выполнялись. Это подготовленные механизмы, а не утверждение об уже успешной демонстрации на GitHub.

#### Публикация отчётов и артефактов

Отчёты загружаются даже после падения тестов с `if: always()` и хранятся 14 дней:

| Артефакт | Содержимое |
|---|---|
| `lab3-unit-reports` | JUnit unit, XML и HTML покрытия domain. |
| `lab3-integration-coverage` | JUnit Python и покрытие всего приложения. |
| `lab3-security-reports` | JSON Bandit, pip-audit и npm audit. |
| `lab3-playwright-reports` | HTML, JSON, JUnit, screenshots и failure trace. |
| `lab3-build` | ZIP магазина, созданный после всех проверок. |
| `lab3-release-candidate` | Тот же проверенный ZIP на стадии учебного релиза, без развёртывания в интернет. |

#### Badge в README.md

[![Lab3 CI](https://github.com/d26dodenko/PV-231/actions/workflows/ci.yml/badge.svg?branch=Vasilenko_Ilya)](https://github.com/d26dodenko/PV-231/actions/workflows/ci.yml?query=branch%3AVasilenko_Ilya)

Badge покажет настоящий статус после загрузки workflow и первого прогона. До этого отсутствие статуса не является подтверждением провала или успеха CI.

#### Branch protection

Чтобы красный CI запрещал merge в `main`, владелец или администратор общего репозитория должен сделать **`Lab3 / required`** обязательной проверкой в правиле защиты main и запретить обход правила. YAML самостоятельно не включает эту настройку. Существующие правила и проверки остальных студентов должны сохраняться.

Настройки репозитория при подготовке не менялись. Защита main считается неподтверждённой до её включения администратором.

### Выводы о роли автоматизации в CI/CD

Автоматические тесты позволяют повторять основные проверки после изменения кода. Unit быстро проверяют отдельные правила, integration находят ошибки взаимодействия API и БД, E2E подтверждают работу интерфейса для пользователя. Блокирующие quality gates останавливают упаковку и подготовку релиза, если тесты не прошли, покрытие недостаточно или обнаружены опасные зависимости. Итоговая проверка учитывает также пропущенные и отменённые стадии. Для запрета слияния на уровне GitHub дополнительно требуется активная защита main.

## Контрольные вопросы

### 1. Что такое пирамида тестирования и почему она важна?

Это распределение тестов по уровням: много быстрых unit, меньше integration и ещё меньше E2E. Так ошибки правил обнаруживаются быстро, связи компонентов проверяются отдельно, а небольшое число браузерных сценариев подтверждает работу системы целиком. Такой подход уменьшает время проверки и облегчает поиск причины сбоя.

### 2. Какие паттерны автоматизации UI вы знаете?

**Page Object** объединяет локаторы и действия страницы. **Page Component** выделяет повторяемую часть интерфейса, например навигацию. **Screenplay** описывает участников, их задачи и проверки результата. **Factory/Builder** помогают создавать тестовые данные. В этой работе применены Page Object, общий компонент Navbar и fixtures для подготовки окружения; fixture является механизмом организации тестов, а не GoF-паттерном.

### 3. Что такое quality gates и зачем они нужны?

Это обязательные условия перехода к следующей стадии: тесты должны пройти, покрытие должно быть не ниже заданного порога, критические уязвимости не допускаются. Gate должен завершать проверку ошибкой и блокировать зависимые стадии. Простого предупреждения в журнале недостаточно.

### 4. Почему unit запускаются на каждый коммит, integration — после сборки, а E2E — перед релизом?

Unit быстрее и дешевле, поэтому их запускают как можно раньше. Integration требуют работоспособных компонентов и зависимостей. E2E дороже, поэтому их обычно выполняют после быстрых проверок и до релиза. Это распространённый порядок, а не запрет проверять все уровни на каждый push или PR.

В данном Python-стенде предварительная компиляция не требуется: integration идут после unit, затем E2E, затем финальная упаковка build и release. Поэтому выполняется отдельное требование задания «unit упал → build skipped». Если приложению нужна компиляция, можно выделить ранний compile шаг и оставить финальный релиз заблокированным всеми проверками.
