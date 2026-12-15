"""This module contains gherkin steps to run acceptance tests featuring
providers management in onezone web GUI.
"""

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2017-2018 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import time
from collections.abc import Iterator

import requests
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.remote.webdriver import WebDriver

from tests import OP_REST_PORT
from tests.gui.constants import WAIT_BACKEND, WAIT_FRONTEND
from tests.gui.steps.common.common import get_onezone_subpage
from tests.gui.type_definitions import Clipboard
from tests.gui.utils import OZLoggedIn, Popups
from tests.gui.utils.generic import transform
from tests.gui.utils.text import ELEMENTS_SEQUENCE_PATTERN, parse_elements_sequence
from tests.gui.utils.web_elem_utils import hover_and_click
from tests.type_definitions import Hosts, SeleniumDrivers
from tests.utils.bdd_utils import parsers, wt
from tests.utils.onenv_utils import run_onenv_command
from tests.utils.rest_utils import get_provider_rest_path, http_get
from tests.utils.user_utils import Users
from tests.utils.utils import repeat_failed

TIMEOUT_FOR_PROVIDER_GOING_OFFLINE = 300
TIMEOUT_FOR_PROVIDER_GOING_ONLINE = 120


@repeat_failed(timeout=WAIT_FRONTEND)
def open_provider_popover_on_world_map(
    selenium: SeleniumDrivers, browser_id: str, provider_name: str
) -> None:
    driver = selenium[browser_id]
    providers_page = get_onezone_subpage(driver, "providers")
    providers_page.providers_list[provider_name].web_elem.click()


@repeat_failed(timeout=WAIT_FRONTEND)
def click_visit_provider(driver: WebDriver) -> None:
    Popups(driver).provider_map_popover.visit_provider.click()


@wt(
    parsers.re(
        r"user of (?P<browser_id>\S+) sees that provider popup for "
        r"provider \*(?P<provider>[^*\r\n]+)\* has appeared on world map$"
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_popup_for_provider_has_appeared_on_map(
    selenium: SeleniumDrivers,
    browser_id: str,
    provider: str,
    hosts: Hosts,
) -> None:
    driver = selenium[browser_id]
    displayed_name = Popups(driver).provider_map_popover.provider_name
    expected_name = hosts[provider]["name"]
    assert displayed_name == expected_name, (
        f'Map popup displayed provider "{displayed_name}" instead of "{expected_name}"'
    )


@wt(parsers.parse('user of {browser_id} sees the details popup for provider "{provider}"'))
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_provider_details_popup(
    selenium: SeleniumDrivers, browser_id: str, provider: str, hosts: Hosts
) -> None:
    driver = selenium[browser_id]
    displayed_name = Popups(driver).provider_details.properties["name"].value
    expected_name = hosts[provider]["name"]
    assert displayed_name == expected_name, (
        f'Details popup displayed provider "{displayed_name}" instead of "{expected_name}"'
    )


@wt(
    parsers.parse(
        "user of {browser_id} sees that hostname in displayed "
        'provider popup matches that of "{host}" provider'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_provider_hostname_matches_known_domain(
    selenium: SeleniumDrivers, browser_id: str, host: str, hosts: Hosts
) -> None:
    driver = selenium[browser_id]
    displayed_domain = Popups(driver).provider_map_popover.provider_hostname
    domain = hosts[host]["hostname"]
    assert displayed_domain == domain, (
        f"displayed {displayed_domain} provider hostname instead of expected {domain}"
    )


@wt(
    parsers.parse(
        "user of {browser_id} sees that hostname in displayed "
        'provider popup matches test hostname of provider "{provider}"'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_provider_hostname_matches_test_hostname(
    selenium: SeleniumDrivers,
    browser_id: str,
    provider: str,
    hosts: Hosts,
    displays: dict[str, str],
    clipboard: Clipboard,
) -> None:
    driver = selenium[browser_id]
    expected_domain = f"{hosts[provider]['hostname']}.test"
    page = get_onezone_subpage(driver, "providers")
    page.providers_list[0].click()
    _click_copy_hostname(driver)
    displayed_domain = clipboard.paste(display=displays[browser_id])
    assert displayed_domain == expected_domain, (
        f"displayed {displayed_domain} provider hostname instead of expected {expected_domain}"
    )


@repeat_failed(timeout=WAIT_FRONTEND)
def _click_copy_hostname(driver: WebDriver) -> None:
    Popups(driver).provider_map_popover.click_copy_hostname_icon()


@wt(
    parsers.re(
        r"user of (?P<browser_id>.+?) does not see provider "
        r"popover on Onezone world map"
    )
)
def assert_no_provider_popup_on_world_map(selenium: SeleniumDrivers, browser_id: str) -> None:
    driver = selenium[browser_id]
    try:
        _ = Popups(driver).provider_map_popover
    except NoSuchElementException:
        pass
    else:
        raise AssertionError("found provider popover on world map")


@wt(parsers.parse("user of {browser_id} clicks on Onezone world map"))
@repeat_failed(timeout=WAIT_FRONTEND)
def click_on_world_map(selenium: SeleniumDrivers, browser_id: str) -> None:
    OZLoggedIn(selenium[browser_id]).providers.map_point.click()


@wt(parsers.parse('user of {browser_id} sees that provider "{provider}" in Onezone is working'))
@repeat_failed(timeout=WAIT_BACKEND)
def assert_provider_working_in_oz_panel(
    selenium: SeleniumDrivers, browser_id: str, provider: str, hosts: Hosts
) -> None:
    driver = selenium[browser_id]
    provider = hosts[provider]["name"]
    page = get_onezone_subpage(driver, "providers")
    providers = page.providers_list
    assert provider in providers, f'no provider "{provider}" found on providers list'
    providers[provider].click()
    assert page.is_working(), f'provider icon in Onezone for "{provider}" is not green'


def click_on_provider_in_providers_sidebar_with_provider_name(
    selenium: SeleniumDrivers, browser_id: str, provider_name: str
) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).providers.providers_list[provider_name].click()


@wt(parsers.parse('user of {browser_id} clicks on provider "{provider}" in providers sidebar'))
@repeat_failed(timeout=WAIT_BACKEND)
def click_on_provider_in_data_sidebar(
    selenium: SeleniumDrivers, browser_id: str, provider: str, hosts: Hosts
) -> None:
    provider = hosts[provider]["name"]
    click_on_provider_in_providers_sidebar_with_provider_name(selenium, browser_id, provider)


@wt(
    parsers.parse(
        'user of {browser_id} sees that "{provider}" provider is not '
        "in providers list in data sidebar"
    )
)
@repeat_failed(timeout=WAIT_BACKEND)
def assert_provider_is_not_in_providers_list_in_data_sidebar(
    selenium: SeleniumDrivers, browser_id: str, provider: str, hosts: Hosts
) -> None:
    driver = selenium[browser_id]
    provider = hosts[provider]["name"]
    providers_list = OZLoggedIn(driver).providers.providers_list
    assert provider not in providers_list, f"{provider} is in providers list in data sidebar"


@wt(
    parsers.re(
        r"user of (?P<browser_id>.+?) clicks on "
        r"(?P<option>Visit provider|Toggle home provider) button on provider popover"
    )
)
@repeat_failed(timeout=WAIT_BACKEND)
def click_on_visit_provider_in_provider_popover(
    selenium: SeleniumDrivers, browser_id: str, option: str
) -> None:
    driver = selenium[browser_id]
    getattr(Popups(driver).provider_map_popover, transform(option)).click()


@wt(
    parsers.parse(
        'user of {browser_id} sees "{space_name}" is on the spaces list on provider popover'
    )
)
@repeat_failed(timeout=WAIT_BACKEND)
def assert_space_is_in_spaces_list_in_provider_popover(
    selenium: SeleniumDrivers, browser_id: str, space_name: str
) -> None:
    driver = selenium[browser_id]
    spaces_list = Popups(driver).provider_map_popover.spaces_list
    assert space_name in spaces_list


@wt(
    parsers.parse(
        "user of {browser_id} sees that spaces counter for "
        '"{provider}" provider displays {number} in data sidebar'
    )
)
@repeat_failed(timeout=WAIT_BACKEND)
def assert_number_of_supported_spaces_in_data_sidebar(
    selenium: SeleniumDrivers, browser_id: str, provider: str, number: str, hosts: Hosts
) -> None:
    driver = selenium[browser_id]
    provider = hosts[provider]["name"]
    supported_spaces_number = (
        OZLoggedIn(driver).providers.providers_list[provider].supported_spaces_number
    )
    assert number == supported_spaces_number, f"number of supported spaces is not equal {number}"


@wt(
    parsers.parse(
        "user of {browser_id} sees that length of spaces list on provider popover is {number}"
    )
)
def assert_len_of_spaces_list_in_provider_popover(
    selenium: SeleniumDrivers, browser_id: str, number: str
) -> None:
    driver = selenium[browser_id]
    spaces_list = Popups(driver).provider_map_popover.spaces_list
    assert int(number) == len(spaces_list), f"number of supported spaces is not equal {number}"


@wt(
    parsers.re(
        r'user of (?P<browser_id>.+) opens "(?P<provider>oneprovider-[0-9]+)"'
        r" provider menu on space providers data page"
    )
)
def click_on_menu_button_of_provider_on_providers_list(
    selenium: SeleniumDrivers, browser_id: str, provider: str, hosts: Hosts
) -> None:
    button = "menu button"
    click_space_provider_row_button(selenium, browser_id, provider, hosts, button)


@wt(
    parsers.re(
        r"user of (?P<browser_id>.+) clicks (?P<button>information button|menu button)"
        r' for "(?P<provider>[^"]+)" provider on space providers data page'
    )
)
def click_space_provider_row_button(
    selenium: SeleniumDrivers,
    browser_id: str,
    provider: str,
    hosts: Hosts,
    button: str,
) -> None:
    driver = selenium[browser_id]
    provider_name = hosts[provider]["name"]
    provider_row = OZLoggedIn(driver).data.providers_page.providers_list[provider_name]
    if button == "information button":
        hover_and_click(driver, provider_row.flippable_info_icon)
    else:
        provider_row.menu_button.click()


def click_on_cease_support_in_menu_of_provider_on_providers_list(
    driver: WebDriver,
) -> None:
    Popups(driver).menu_popup_with_text.cease_support_from_providers_list_menu.click()


@wt(
    parsers.parse(
        'user of {browser_id} waits until provider "{provider_name}" goes offline on providers map'
    )
)
def wait_until_provider_goes_offline_by_gui(
    selenium: SeleniumDrivers, browser_id: str, hosts: Hosts, provider_name: str
) -> None:
    driver = selenium[browser_id]
    provider = hosts[provider_name]["name"]
    page = get_onezone_subpage(driver, "providers")
    time.sleep(0.5)
    provider_record = page.providers_list[provider]
    provider_record.click()
    start = time.time()
    while page.is_working():
        time.sleep(0.5)
        if time.time() > start + TIMEOUT_FOR_PROVIDER_GOING_OFFLINE:
            raise TimeoutError(
                f"Provider did not go offline within {TIMEOUT_FOR_PROVIDER_GOING_OFFLINE}s."
            )


def wait_until_provider_goes_online_by_rest(hosts: Hosts, provider_name: str, users: Users) -> None:
    user = "admin"
    provider_hostname = hosts[provider_name]["hostname"]
    start = time.time()
    exception_message = ""
    while time.time() < start + TIMEOUT_FOR_PROVIDER_GOING_ONLINE:
        time.sleep(0.5)
        try:
            res = http_get(
                ip=provider_hostname,
                port=OP_REST_PORT,
                path=get_provider_rest_path("health"),
                auth=(user, users[user].password),
            )
            if res.status_code == requests.codes["ok"]:
                return
        except requests.exceptions.ConnectionError as e:
            exception_message = str(e)
    raise TimeoutError(
        "Provider is still not working after "
        f"{TIMEOUT_FOR_PROVIDER_GOING_ONLINE}s. "
        f"Last response from health check request: {res} "
        f"Exception from request: {exception_message}"
    )


def _start_and_wait_for_providers(hosts: Hosts, provider_list: list[str], users: Users) -> None:
    start_providers(hosts, provider_list)
    for provider in provider_list:
        wait_until_provider_goes_online_by_rest(hosts, provider, users)


@wt(
    parsers.re(
        rf"providers? named (?P<provider_list>{ELEMENTS_SEQUENCE_PATTERN}) "
        r"(?:is|are) stopped"
    ),
    converters={
        "provider_list": parse_elements_sequence,
    },
)
def wt_stop_providers(provider_list: list[str], hosts: Hosts, users: Users) -> Iterator[None]:
    _stop_providers(hosts, provider_list)
    yield
    _start_and_wait_for_providers(hosts, provider_list, users)


def _stop_providers(hosts: Hosts, provider_list: list[str]) -> None:
    for provider in provider_list:
        pod_name = hosts[provider]["pod_name"]
        run_onenv_command("service", ["stop", pod_name])


@repeat_failed(timeout=WAIT_BACKEND)
def start_providers(hosts: Hosts, provider_list: list[str]) -> None:
    for provider in provider_list:
        pod_name = hosts[provider]["pod_name"]
        run_onenv_command("service", ["start", pod_name])
