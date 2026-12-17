import re
from pathlib import Path

import pytest
from playwright.sync_api import expect

from pages import LobbyPage, LoginPage, RoulettePage


@pytest.fixture
def browser_player(transactional_db, player):
    return player


@pytest.fixture
def signed_in(page, live_server, browser_player):
    page.goto(live_server.url)
    LoginPage(page).sign_in(browser_player.username)
    expect(page).to_have_url(live_server.url + "/")
    return LobbyPage(page)


def test_guest_redirects_to_login(page, live_server):
    page.goto(live_server.url + "/games/roulette/")
    expect(page).to_have_url(re.compile(r"/accounts/login/\?next=/games/roulette/$"))
    expect(LoginPage(page).username).to_be_visible()


def test_player_signs_in(signed_in):
    expect(signed_in.logout).to_be_visible()
    expect(signed_in.balance).to_have_text(re.compile(r"100[.,]00"))


def test_player_finds_roulette_in_lobby(signed_in, roulette_table):
    signed_in.roulette.click()
    roulette = RoulettePage(signed_in.page)
    expect(roulette.title).to_be_visible()
    expect(roulette.bet).to_have_value("2.00")


def test_player_saves_stake(signed_in, roulette_table):
    signed_in.roulette.click()
    roulette = RoulettePage(signed_in.page)
    roulette.save_bet("5.00", "BLACK")
    roulette.page.reload()
    expect(roulette.bet).to_have_value("5.00")
    expect(roulette.color).to_have_value("BLACK")


def test_player_deposits_to_test_wallet(signed_in):
    signed_in.deposit("20.00")
    expect(signed_in.balance).to_have_text(re.compile(r"120[.,]00"))


def test_player_gets_payout(page, signed_in, roulette_table, output_path):
    page.clock.install()
    signed_in.roulette.click()
    roulette = RoulettePage(page)
    roulette.save_bet("5.00", "RED")
    page.clock.run_for(5000)
    expect(roulette.number).to_have_text("1")
    expect(roulette.result_color).to_have_text("Красное")
    expect(roulette.win).to_have_text("10.00")
    screenshot = Path(output_path) / "roulette-result.png"
    screenshot.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=screenshot)
    page.get_by_role("link", name="Лобби").click()
    expect(signed_in.balance).to_have_text(re.compile(r"105[.,]00"))


def test_player_logs_out_and_loses_access(signed_in, live_server):
    signed_in.logout.click()
    expect(LoginPage(signed_in.page).username).to_be_visible()
    signed_in.page.goto(live_server.url)
    expect(signed_in.page).to_have_url(re.compile(r"/accounts/login/\?next=/$"))


class StaleTableBalance(AssertionError):
    pass


@pytest.mark.xfail(strict=True, raises=StaleTableBalance, reason="D-01 из ЛР №2: после спина виден баланс до расчёта")
def test_table_balance_updates_after_payout(page, signed_in, roulette_table):
    page.clock.install()
    signed_in.roulette.click()
    roulette = RoulettePage(page)
    roulette.save_bet("5.00", "RED")
    page.clock.run_for(5000)
    expect(roulette.win).to_have_text("10.00")
    try:
        expect(roulette.balance).to_have_text(re.compile(r"105[.,]00"), timeout=1500)
    except AssertionError as error:
        if re.fullmatch(r"100[.,]00", roulette.balance.inner_text()):
            raise StaleTableBalance(str(error)) from error
        raise
