"""This module contains gherkin steps to run acceptance tests featuring
spaces management in onezone web GUI.
"""

__author__ = "Agnieszka Warchol"
__copyright__ = "Copyright (C) 2018 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"


from typing import Any, cast

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    NoSuchElementException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

from tests.gui.constants import WAIT_BACKEND, WAIT_FRONTEND
from tests.gui.steps.common.common import get_onezone_subpage
from tests.gui.steps.common.miscellaneous import (
    press_enter_on_active_element,
    switch_to_top_level_document,
)
from tests.gui.steps.common.notifies import is_notify_popup_visible_and_close_all_alert_popups
from tests.gui.steps.modals.modal import wt_wait_for_modal_to_appear
from tests.gui.type_definitions import Clipboard, PageName, TmpMemory
from tests.gui.utils import Modals, OPLoggedIn, OZLoggedIn, Popups
from tests.gui.utils.common.popups.generic import CreatedItemAlertPopup
from tests.gui.utils.core.base import PageObject
from tests.gui.utils.core.web_objects import PageObjectNotFoundError
from tests.gui.utils.enums import ListElement
from tests.gui.utils.generic import transform
from tests.gui.utils.onezone.data_page import DataPage, Space
from tests.gui.utils.text import ELEMENTS_SEQUENCE_PATTERN, parse_elements_sequence
from tests.gui.utils.web_elem_utils import hover_and_click
from tests.type_definitions import Hosts, SeleniumDrivers
from tests.utils.bdd_utils import parsers, wt
from tests.utils.utils import repeat_failed

SPACE_TABS = [
    "overview",
    "files",
    "shares_public_data",
    "transfers",
    "datasets_archives",
    "providers",
    "members",
    "harvesters_discovery",
    "automation_workflows",
]


@repeat_failed(timeout=WAIT_FRONTEND)
def get_space_names_from_sidebar(selenium: SeleniumDrivers, browser_id: str) -> list[str]:
    return [elem.name for elem in OZLoggedIn(selenium[browser_id]).data.spaces_headers_list]


def _parse_tabs_list(tabs: str) -> list[str]:
    if tabs == "all":
        return [tabs]
    parsed_tabs = tabs.split('"')[1:-1]
    return [transform(e).replace(",", "") for e in parsed_tabs if e != ", "]


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*?) clicks on "
        r'"(?P<button_name>Create space|Marketplace)" button in spaces sidebar'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def click_button_on_spaces_sidebar_menu(
    selenium: SeleniumDrivers, browser_id: str, button_name: str
) -> None:
    driver = selenium[browser_id]
    button_name = transform(button_name) + "_button"
    getattr(OZLoggedIn(driver).data, button_name).click()


@wt(parsers.parse("user of {browser_id} clicks {button_name} button in space harvesters page"))
@repeat_failed(timeout=WAIT_FRONTEND)
def click_button_in_space_harvesters_page(
    selenium: SeleniumDrivers, browser_id: str, button_name: str
) -> None:
    driver = selenium[browser_id]
    button_name = transform(button_name)
    getattr(OZLoggedIn(driver).data.harvesters_page, button_name).click()


@wt(parsers.parse('user of {browser_id} writes "{space_name}" into space name text field'))
@repeat_failed(timeout=WAIT_FRONTEND)
def type_space_name_on_input_on_create_new_space_page(
    selenium: SeleniumDrivers, browser_id: str, space_name: str
) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).data.input_box.value = space_name


@wt(parsers.parse("user of {browser_id} clicks on Create new space button"))
@repeat_failed(timeout=WAIT_FRONTEND)
def create_new_space_by_click_on_create_new_space_button(
    selenium: SeleniumDrivers, browser_id: str
) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).data.input_box.confirm.click()
    is_notify_popup_visible_and_close_all_alert_popups(
        selenium,
        browser_id,
        CreatedItemAlertPopup.SPACE,
        popup_expected=False,
        timeout=WAIT_FRONTEND,
    )


@wt(parsers.parse('user of {browser_id} creates space "{space_name}"'))
@repeat_failed(timeout=WAIT_FRONTEND)
def create_new_space_on_onezone_page(
    selenium: SeleniumDrivers,
    browser_id: str,
    space_name: str,
    spaces: dict[str, str],
    clipboard: Clipboard,
    displays: dict[str, str],
) -> None:
    page = OZLoggedIn(selenium[browser_id]).data
    page.create_space_button.click()
    page.input_box.value = space_name
    page.input_box.confirm.click()
    is_notify_popup_visible_and_close_all_alert_popups(
        selenium,
        browser_id,
        CreatedItemAlertPopup.SPACE,
        popup_expected=False,
        timeout=WAIT_FRONTEND,
    )
    click_on_option_in_space_menu(selenium, browser_id, space_name, "Copy ID")
    spaces[space_name] = clipboard.paste(display=displays[browser_id])


@wt(
    parsers.parse(
        "user of {browser_id} sees that there is no supporting "
        'provider "{provider_name}" for space named "{space_name}"'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_no_provider_for_space(
    selenium: SeleniumDrivers,
    browser_id: str,
    provider_name: str,
    space_name: str,
    hosts: Hosts,
) -> None:
    page = OZLoggedIn(selenium[browser_id]).data
    page.spaces_headers_list[space_name].click()
    page.spaces_list[space_name].providers.click()
    provider = hosts[provider_name]["name"]
    try:
        page.providers_page.providers_list[provider]
    except (NoSuchElementException, PageObjectNotFoundError):
        pass
    else:
        raise AssertionError(f'provider "{provider}" found on space "{space_name}" providers list')


@wt(
    parsers.parse(
        'user of {browser_id} sees that "{space_name}" has appeared '
        "on the spaces list in the sidebar"
    )
)
@repeat_failed(timeout=WAIT_BACKEND * 4)
def assert_new_created_space_has_appeared_on_spaces(
    selenium: SeleniumDrivers, browser_id: str, space_name: str
) -> None:
    driver = selenium[browser_id]
    assert space_name in OZLoggedIn(driver).data.spaces_list, f'space "{space_name}" not found'


@wt(parsers.re(r'user of (?P<browser_id>.*?) clicks on "Automation" in the main menu'))
def click_on_automation_option_in_the_sidebar(
    selenium: SeleniumDrivers, browser_id: str, tmp_memory: TmpMemory
) -> None:
    option = "Automation"
    page = _click_on_option_in_the_sidebar(selenium, browser_id, option)
    error_message = 'Clicking on the "Automation" in the main menu did not succeed'
    assert page, error_message
    tmp_memory[browser_id]["oz_page"] = page


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*?) clicks on "
        r'"(?P<option>Data|Shares|Providers|Groups|Tokens|Discovery|'
        r'Clusters)" in the main menu'
    )
)
def click_on_option_in_the_sidebar(selenium: SeleniumDrivers, browser_id: str, option: str) -> None:
    _click_on_option_in_the_sidebar(selenium, browser_id, option)


@wt(
    parsers.parse(
        'user of {browser_id} can see tabs "{tabs:ElementsSequence}" are disabled in the main menu',
        extra_types={"ElementsSequence": parse_elements_sequence},
    ),
)
def wt_assert_main_tabs_disabled(
    selenium: SeleniumDrivers, browser_id: str, tabs: list[str]
) -> None:
    for tab in tabs:
        assert_main_tab_disabled(selenium, browser_id, tab)


@repeat_failed(timeout=WAIT_FRONTEND)
def assert_main_tab_disabled(selenium: SeleniumDrivers, browser_id: str, tab: str) -> None:
    driver = selenium[browser_id]
    oz_page = OZLoggedIn(driver)
    oz_page.expand_panel_if_needed()
    assert oz_page.is_given_panel_in_state(cast(PageName, tab.lower()), "disabled"), (
        f"tab {tab} should be disabled but is not"
    )


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*?) closes the temporary "
        r"sidebar by clicking on the background"
    )
)
def close_sidebar_by_click_on_background(selenium: SeleniumDrivers, browser_id: str) -> None:
    driver = selenium[browser_id]
    css_selector = ".sidenav-backdrop"
    el = driver.find_element(By.CSS_SELECTOR, css_selector)
    el.click()


@repeat_failed(timeout=WAIT_BACKEND)
def _click_on_option_in_the_sidebar(
    selenium: SeleniumDrivers, browser_id: str, option: str
) -> PageObject:
    driver = selenium[browser_id]
    switch_to_top_level_document(
        selenium, browser_id, lambda _driver: OZLoggedIn(_driver).is_sidebar_not_loaded()
    )
    page_name = cast(PageName, option.lower())
    return get_onezone_subpage(driver, page_name)


def _choose_space_from_menu_list(driver: WebDriver, name: str) -> None:
    # select data in main menu if not selected
    get_onezone_subpage(driver, "data")
    _click_on_space_in_menu_list(driver, name)


def _click_on_space_in_menu_list(driver: WebDriver, name: str, force: bool = True) -> DataPage:
    # function assumes data page is active
    page = OZLoggedIn(driver).data
    if force:
        page.spaces_headers_list[name].web_elem.click()
    elif not page.spaces_list[name].is_active():
        page.spaces_headers_list[name].click()
    return page


def _get_list_element_on_subpage_in_oz_page(
    driver: WebDriver, page_name: str, option: ListElement, elem_name: str
) -> Any:
    page_name = cast(PageName, page_name)
    page = get_onezone_subpage(driver, page_name)
    elements_list = getattr(page, f"{option.value}_list")
    return elements_list[elem_name]


@wt(
    parsers.re(
        r'user of (?P<browser_id>.*?) clicks "(?P<name>.*?)" '
        r"on the (?P<option>spaces|groups|harvesters) list in the sidebar"
    )
)
@repeat_failed(timeout=WAIT_BACKEND)
def click_element_on_lists_on_left_sidebar_menu(
    selenium: SeleniumDrivers, browser_id: str, option: str, name: str
) -> None:
    option = option.lower()
    driver = selenium[browser_id]
    page_name = option if option != "harvesters" else "discovery"
    if page_name == "spaces":
        try:
            _choose_space_from_menu_list(driver, name)
            _click_on_space_in_menu_list(driver, name)
        except ElementClickInterceptedException:
            pass
    else:
        if option == "automation":
            option += "s"
        _get_list_element_on_subpage_in_oz_page(
            driver, page_name, ListElement(option), name
        ).click()


@wt(parsers.parse('user of {browser_id} clicks on "{button}" button in space "{space_name}" menu'))
@repeat_failed(timeout=WAIT_FRONTEND)
def click_on_option_in_space_menu(
    selenium: SeleniumDrivers, browser_id: str, space_name: str, button: str
) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).data.spaces_headers_list[space_name].click_menu()
    Popups(driver).menu_popup_with_text.menu[button]()


@wt(parsers.re(r'user of (?P<browser_id>.*) clicks on "(?P<button>.*)" button in space menu'))
@repeat_failed(timeout=WAIT_FRONTEND)
def click_on_option_in_menu(selenium: SeleniumDrivers, browser_id: str, button: str) -> None:
    driver = selenium[browser_id]
    page = OZLoggedIn(driver).data
    page.menu_button.click()
    Popups(driver).menu_popup_with_text.menu[button]()


@wt(parsers.re(r"user of (?P<browser_id>.*?) clicks on (?P<button_name>Leave|Cancel) button"))
@repeat_failed(timeout=WAIT_FRONTEND)
def click_confirm_or_cancel_button_on_leave_space_page(
    selenium: SeleniumDrivers, browser_id: str, button_name: str
) -> None:
    getattr(Modals(selenium[browser_id]).leave_modal, button_name.lower()).click()


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*?) clicks on "
        r'understand notice checkbox in "Remove space" modal'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def check_remove_space_understand_notice(selenium: SeleniumDrivers, browser_id: str) -> None:
    Modals(selenium[browser_id]).remove_modal.understand_notice.click()


@wt(parsers.re(r'user of (?P<browser_id>.*?) clicks on "Remove" button in "Remove space" modal'))
@repeat_failed(timeout=WAIT_FRONTEND)
def check_remove_space_button(selenium: SeleniumDrivers, browser_id: str) -> None:
    Modals(selenium[browser_id]).remove_modal.remove.click()


@wt(
    parsers.parse(
        'user of {browser_id} sees that "{space_name}" '
        "has disappeared on the spaces list in the sidebar"
    )
)
@repeat_failed(timeout=WAIT_BACKEND)
def assert_space_has_disappeared_on_spaces(
    selenium: SeleniumDrivers, browser_id: str, space_name: str
) -> None:
    driver = selenium[browser_id]
    spaces = OZLoggedIn(driver).data.spaces_list
    assert space_name not in spaces, f'space "{space_name}" found'


@wt(
    parsers.parse(
        'user of {browser_id} sees {number:d} number of supporting providers of "{space_name}"'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_number_of_supporting_providers_of_space(
    selenium: SeleniumDrivers, browser_id: str, number: int, space_name: str
) -> None:
    driver = selenium[browser_id]
    supporting_providers_number = int(
        OZLoggedIn(driver).data.spaces_list[space_name].supporting_providers_number
    )
    assert number == supporting_providers_number, (
        f"found {supporting_providers_number} supporting providers instead of {number}"
    )


@wt(parsers.parse('user of {browser_id} sees {number} size of the "{space_name}"'))
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_size_of_space_on_left_sidebar_menu(
    selenium: SeleniumDrivers, browser_id: str, number: str, space_name: str
) -> None:
    driver = selenium[browser_id]
    assert number == OZLoggedIn(driver).data.spaces_list[space_name].support_size, (
        f'size of space "{space_name}" is not equal {number}'
    )


def _get_subpage_name(subpage: str) -> str:
    return transform(subpage) + "_page"


@wt(
    parsers.re(
        r'user of (?P<browser_id>.*) clicks "(?P<provider>.*)" '
        r"provider icon on the map on (?P<page>overview|providers) data page"
    )
)
def click_provider_on_the_map_on_data_page(
    selenium: SeleniumDrivers,
    browser_id: str,
    provider: str,
    page: str,
    hosts: Hosts,
) -> None:
    driver = selenium[browser_id]
    current_page = getattr(OZLoggedIn(driver).data, _get_subpage_name(page))
    provider_name = hosts[provider]["name"]
    current_page.map.click_provider(provider_name, driver)


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*) hovers over "
        r"provider icon on the map on (?P<page>overview|providers) data "
        r'page and sees that provider name is "(?P<provider>.*)"'
    )
)
def hover_provider_on_the_map_on_data_page(
    selenium: SeleniumDrivers,
    browser_id: str,
    provider: str,
    page: str,
    hosts: Hosts,
) -> None:
    driver = selenium[browser_id]
    current_page = getattr(OZLoggedIn(driver).data, _get_subpage_name(page))
    provider_name = hosts[provider]["name"]
    current_page.map.hover_and_check_provider(provider_name, driver)


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*?) clicks the map on "
        r"(?P<space_name>.*) space (?P<page>overview|providers) data page"
    )
)
def click_the_map_on_data_page(selenium: SeleniumDrivers, browser_id: str, page: str) -> None:
    driver = selenium[browser_id]
    getattr(OZLoggedIn(driver).data, _get_subpage_name(page)).map.web_elem.click()


@wt(
    parsers.re(
        r'user of (?P<browser_id>.*?) clicks "(?P<option>.*?)" '
        r'of "(?P<space_name>.*?)" space in the sidebar'
    )
)
def click_on_option_of_space_on_left_sidebar_menu(
    selenium: SeleniumDrivers, browser_id: str, space_name: str, option: str
) -> None:
    _click_on_option_of_space_on_left_sidebar_menu(selenium, browser_id, space_name, option)


@repeat_failed(timeout=WAIT_BACKEND)
def _click_on_option_of_space_on_left_sidebar_menu(
    selenium: SeleniumDrivers,
    browser_id: str,
    space_name: str,
    option: str,
    force: bool = True,
) -> None:
    submenu_option = transform(option).replace(",", "")
    driver = selenium[browser_id]
    switch_to_top_level_document(
        selenium, browser_id, lambda _driver: OZLoggedIn(_driver).is_sidebar_not_loaded()
    )
    page = _click_on_space_in_menu_list(driver, space_name, force=force)
    getattr(page.spaces_list[space_name], submenu_option).click()


def _get_number_of_disabled_elements_on_left_sidebar_menu(
    space: Space,
) -> int:
    page_names = [
        "overview",
        "files",
        "shares_public_data",
        "transfers",
        "providers",
        "members",
        "harvesters_discovery",
    ]
    return len([x for x in page_names if space.is_element_disabled(x)])


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*?) sees that"
        rf" (?P<element_list>{ELEMENTS_SEQUENCE_PATTERN}) "
        r'of "(?P<space_name>.*?)" in the sidebar are disabled'
    ),
    converters={"element_list": _parse_tabs_list},
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_option_of_space_on_left_sidebar_menu_disabled(
    selenium: SeleniumDrivers,
    browser_id: str,
    space_name: str,
    element_list: list[str],
) -> None:
    driver = selenium[browser_id]
    space = OZLoggedIn(driver).data.spaces_list[space_name]
    error_msg = "Number of disabled elements is incorrect"
    assert _get_number_of_disabled_elements_on_left_sidebar_menu(space) == len(element_list), (
        error_msg
    )

    for element_name in element_list:
        error_msg = f' "{element_name}" button is not in disabled state'
        assert space.is_element_disabled(element_name), error_msg


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*) sees (?P<correct_number>.*) "
        r"providers? on the map on (?P<space_name>.*) "
        r"space (?P<page>.*) data page"
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def check_number_of_providers_on_the_map_on_data_page(
    selenium: SeleniumDrivers,
    browser_id: str,
    correct_number: str,
    page: str,
) -> None:
    expected_number = 0 if correct_number == "no" else int(correct_number)
    driver = selenium[browser_id]
    data_page = get_onezone_subpage(driver, "data")
    current_page = getattr(data_page, _get_subpage_name(page))
    number_providers = len(current_page.map.providers)
    error_msg = f"found {number_providers} instead of {expected_number}"
    assert number_providers == expected_number, error_msg


@wt(parsers.parse("user of {browser_id} clicks Get started in data sidebar"))
@repeat_failed(timeout=WAIT_FRONTEND)
def click_get_started_on_data_on_left_sidebar_menu(
    selenium: SeleniumDrivers, browser_id: str
) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).data.get_started.click()


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*?) clicks "
        r"(?P<option>Create a space|join an existing space) on Welcome page"
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def click_option_on_welcome_page(selenium: SeleniumDrivers, browser_id: str, option: str) -> None:
    driver = selenium[browser_id]
    getattr(OZLoggedIn(driver).data.welcome_page, transform(option)).click()


@wt(parsers.parse("user of {browser_id} sees that error popup has appeared"))
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_error_popup_has_appeared(selenium: SeleniumDrivers, browser_id: str) -> None:
    assert "failed" in Modals(selenium[browser_id]).error.content, "error popup not found"


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*) (?P<see>does not see|sees) "
        r'"(?P<harvester_name>.*)" in harvesters list '
        r"on space harvesters subpage"
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_harvester_on_list_on_space_harvesters_subpage(
    selenium: SeleniumDrivers, browser_id: str, harvester_name: str, see: str
) -> None:
    driver = selenium[browser_id]
    harvesters_list = OZLoggedIn(driver).data.harvesters_page.harvesters_list
    if see == "sees":
        error_msg = f" Harvester {harvester_name} not found on harvesters list"
        assert harvester_name in harvesters_list, error_msg
    elif see == "does not see":
        error_msg = f" Harvester {harvester_name} found on harvesters list"
        assert harvester_name not in harvesters_list, error_msg


@wt(
    parsers.parse(
        "user of {browser_id} clicks on info icon for provider *{provider}* on space providers header tabs"
        " and copies its *{property_name}* to the clipboard",
    )
)
def click_info_icon_for_provider_and_copy_option(
    selenium: SeleniumDrivers,
    browser_id: str,
    provider: str,
    property_name: str,
    hosts: Hosts,
) -> None:
    driver = selenium[browser_id]
    provider_name = hosts[provider]["name"]
    provider_header = OZLoggedIn(driver).data.providers_header_tabs[provider_name]
    hover_and_click(driver, provider_header.flippable_info_icon)
    Popups(driver).provider_details.properties[property_name].copy_to_clipboard.click()


@wt(parsers.parse('user of {browser_id} sees "{provider}" is on the providers list'))
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_providers_list_contains_provider(
    selenium: SeleniumDrivers, browser_id: str, provider: str, hosts: Hosts
) -> None:
    driver = selenium[browser_id]
    if provider in hosts:
        provider = hosts[provider]["name"]
    providers_page = OZLoggedIn(driver).data.providers_page
    header = providers_page.header

    if header.get_current_active_tab().lower() != "overview":
        header.overview_tab.click()
        assert header.get_current_active_tab.lower() == "overview", "Overview tab is not opened"

    providers_list = providers_page.providers_list
    assert provider in providers_list, f'provider "{provider}" not found'


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*) (?P<option>check|uncheck)s "
        r"(?P<toggle>.*) toggle in selected provider settings on providers page"
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def click_toggle_on_providers_subpage(
    browser_id: str, toggle: str, selenium: SeleniumDrivers, option: str
) -> None:
    driver = selenium[browser_id]
    getattr(
        getattr(OPLoggedIn(driver).provider_configuration, transform(toggle)),
        option,
    )()


@wt(
    parsers.parse(
        'user of {browser_id} opens "{option}" option on space providers menu'
        " in provider menu in provider section in space"
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def open_prov_option_in_prov_menu_in_prov_section_in_space(
    browser_id: str, option: str, selenium: SeleniumDrivers
) -> None:
    driver = selenium[browser_id]
    last_url = driver.current_url
    Popups(driver).space_provider_details.menu[option]()
    WebDriverWait(driver, WAIT_FRONTEND).until(
        lambda _: driver.current_url != last_url,
        message=f"waiting for url to change. Current url: {driver.current_url}",
    )


@wt(
    parsers.parse(
        'user of {browser_id} can see "{provider}" is selected in tab in header'
        " in the settings section in the space provider page"
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_selected_provider_name_on_space_provider_header(
    browser_id: str, provider: str, selenium: SeleniumDrivers, hosts: Hosts
) -> None:
    driver = selenium[browser_id]
    provider_name = hosts[provider]["name"].lower()
    header = OZLoggedIn(driver).data.providers_page.header
    assert header.get_current_active_tab().lower() == provider_name, (
        f'provider "{provider}" not found in header label'
    )


@wt(
    parsers.parse(
        'user of {browser_id} can see "{provider}" provider name is displayed '
        "in the message in the settings section in the space provider page"
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_provider_name_on_provider_settings_menu(
    browser_id: str, provider: str, selenium: SeleniumDrivers, hosts: Hosts
) -> None:
    driver = selenium[browser_id]
    provider_name = hosts[provider]["name"]
    label = OZLoggedIn(driver).data.providers_page.settings_message
    assert provider_name in label, f'provider "{provider}" not found in settings message'


@wt(
    parsers.parse(
        "user of {browser_id} sees that length of providers list "
        'equals number of supporting providers of "{space_name}"'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_length_of_providers_list(
    selenium: SeleniumDrivers, browser_id: str, space_name: str
) -> None:
    driver = selenium[browser_id]
    providers_list = OZLoggedIn(driver).data.providers_page.providers_list
    number_of_providers = int(
        OZLoggedIn(driver).data.spaces_list[space_name].supporting_providers_number
    )
    assert len(providers_list) == number_of_providers, (
        "length of providers list is not equal to number of "
        f'supporting providers of space "{space_name}"'
    )


@wt(
    parsers.parse(
        "user of {browser_id} sees that length of providers list of "
        '"{space_name}" equals "{number_of_providers}"'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_length_of_providers_list_of_space(
    selenium: SeleniumDrivers,
    browser_id: str,
    space_name: str,
    number_of_providers: str,
) -> None:
    driver = selenium[browser_id]
    providers_list = OZLoggedIn(driver).data.providers_page.providers_list
    assert len(providers_list) == int(number_of_providers), (
        f'length of providers list of space "{space_name}" is not equal {number_of_providers}'
    )


@wt(parsers.parse("user of {browser_id} clicks Add support button on providers page"))
@repeat_failed(timeout=WAIT_FRONTEND)
def click_get_support_button_on_providers_page(selenium: SeleniumDrivers, browser_id: str) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).data.providers_page.add_support.click()


@wt(parsers.parse("user of {browser_id} sees {text} alert on providers page"))
@repeat_failed(timeout=WAIT_FRONTEND)
def see_insufficient_privileges_label_on_providers_page(
    selenium: SeleniumDrivers, browser_id: str, text: str
) -> None:
    driver = selenium[browser_id]
    item_text = OZLoggedIn(driver).data.providers_page.get_support_page.insufficient_privileges
    assert item_text == text, f"found {item_text} alert instead of expected {text}"


@wt(parsers.parse("user of {browser_id} clicks Deploy your own provider tab on Add support page"))
@repeat_failed(timeout=WAIT_FRONTEND)
def click_deploy_your_own_provider_tab_on_get_support_page(
    selenium: SeleniumDrivers, browser_id: str
) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).data.providers_page.get_support_page.deploy_provider_modal.click()


@wt(parsers.parse("user of {browser_id} clicks Expose existing data set tab on Add support page"))
@repeat_failed(timeout=WAIT_FRONTEND)
def click_expose_existing_data_collection_tab_on_get_support_page(
    selenium: SeleniumDrivers, browser_id: str
) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).data.providers_page.get_support_page.expose_existing_data_modal.click()


@wt(
    parsers.parse(
        'user of {browser_id} removes "{harvester_name}" harvester from "{space_name}" space'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def remove_harvester_from_harvesters_list(
    selenium: SeleniumDrivers,
    browser_id: str,
    harvester_name: str,
    tmp_memory: TmpMemory,
) -> None:
    modal_name = "remove harvester from space"
    popup_name = "Remove this harvester"

    driver = selenium[browser_id]
    harvesters_list = OZLoggedIn(driver).data.harvesters_page.harvesters_list
    harvesters_list[harvester_name].click_harvester_menu_button(driver)
    Popups(driver).menu_popup_with_text.menu[popup_name]()
    wt_wait_for_modal_to_appear(selenium, browser_id, modal_name, tmp_memory)
    Modals(driver).remove_modal.remove.click()


@repeat_failed(timeout=WAIT_FRONTEND)
def click_copy_button_on_request_support_page(
    selenium: SeleniumDrivers,
    browser_id: str,
    displays: dict[str, str],
    clipboard: Clipboard,
    tmp_memory: TmpMemory,
) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).data.providers_page.get_support_page.copy.click()

    item = clipboard.paste(display=displays[browser_id])
    tmp_memory[browser_id]["mailbox"]["token"] = item


@wt(
    parsers.parse(
        "user of {browser_id} sees copy token and token in support token text field are the same"
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_copy_token_and_input_token_are_the_same(
    selenium: SeleniumDrivers, browser_id: str, tmp_memory: TmpMemory
) -> None:
    driver = selenium[browser_id]
    first_token = tmp_memory[browser_id]["mailbox"]["token"]
    second_token = OZLoggedIn(driver).data.providers_page.get_support_page.token_textarea
    assert first_token == second_token, "two tokens are not the same"


@wt(parsers.parse("user of {browser_id} sees that copied token is non-empty"))
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_copy_token_is_not_empty(browser_id: str, tmp_memory: TmpMemory) -> None:
    token = tmp_memory[browser_id]["mailbox"]["token"]
    assert len(token) > 0, "token is empty, while it should be non-empty"


@wt(
    parsers.parse(
        "user of {browser_id1} generates space support token for "
        'space "{space_name}" and sends it to user of {browser_id2}'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def generate_and_send_support_token(
    selenium: SeleniumDrivers,
    browser_id1: str,
    space_name: str,
    browser_id2: str,
    clipboard: Clipboard,
    displays: dict[str, str],
    tmp_memory: TmpMemory,
) -> None:
    page = OZLoggedIn(selenium[browser_id1]).data
    page.spaces_headers_list[space_name].click()
    page.spaces_list[space_name].providers.click()
    page.providers_page.add_support.click()
    copy_token(selenium, browser_id1)
    item = clipboard.paste(display=displays[browser_id1])
    tmp_memory[browser_id2]["mailbox"]["token"] = item


@wt(parsers.re(r"user of (?P<browser_id>.*) copies invitation token from Spaces page"))
@repeat_failed(timeout=WAIT_FRONTEND)
def copy_token(selenium: SeleniumDrivers, browser_id: str) -> None:
    OZLoggedIn(selenium[browser_id]).data.providers_page.get_support_page.copy.click()


@wt(parsers.re(r"user of (?P<browser_id>.*) confirms create new space using (?P<option>.*)"))
@repeat_failed(timeout=WAIT_FRONTEND)
def confirm_create_new_space(selenium: SeleniumDrivers, browser_id: str, option: str) -> None:
    if option == "enter":
        press_enter_on_active_element(selenium, browser_id)
        is_notify_popup_visible_and_close_all_alert_popups(
            selenium,
            browser_id,
            CreatedItemAlertPopup.SPACE,
            popup_expected=False,
            timeout=WAIT_FRONTEND,
        )
    else:
        create_new_space_by_click_on_create_new_space_button(selenium, browser_id)


@wt(parsers.parse('user of {browser_id} sees "{tab_name}" label of current page'))
@repeat_failed(timeout=WAIT_FRONTEND)
def check_tab_name_label(selenium: SeleniumDrivers, browser_id: str, tab_name: str) -> None:
    driver = selenium[browser_id]
    switch_to_top_level_document(
        selenium, browser_id, lambda _driver: OZLoggedIn(_driver).is_sidebar_not_loaded()
    )
    label = OZLoggedIn(driver).data.tab_name
    assert label.lower() == tab_name, f"User not on {tab_name} page"


@wt(parsers.parse('user of {browser_id} sees that opened space name is "{space}"'))
@repeat_failed(timeout=WAIT_BACKEND * 2)
def assert_opened_space_name(selenium: SeleniumDrivers, browser_id: str, space: str) -> None:
    driver = selenium[browser_id]
    switch_to_top_level_document(
        selenium, browser_id, lambda _driver: OZLoggedIn(_driver).is_sidebar_not_loaded()
    )
    msg = f"{space} space view is not opened"
    assert OZLoggedIn(driver).data.spaces_list[space].is_active(), msg


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*) sees that"
        rf" (?P<tabs_list>{ELEMENTS_SEQUENCE_PATTERN}) tabs? "
        r'of "(?P<space_name>.*)" are enabled'
    ),
    converters={"tabs_list": _parse_tabs_list},
)
@repeat_failed(WAIT_BACKEND * 3)
def assert_tabs_of_space_enabled(
    selenium: SeleniumDrivers, browser_id: str, tabs_list: list[str], space_name: str
) -> None:
    page = OZLoggedIn(selenium[browser_id]).data
    page.spaces_headers_list[space_name].click()
    space = page.spaces_list[space_name]
    tabs = SPACE_TABS if tabs_list == ["all"] else tabs_list

    for tab in tabs:
        assert space.is_element_enabled(tab), f"Tab {tab} is not enabled for {space}"


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*) sees that"
        rf" (?P<tabs_list>{ELEMENTS_SEQUENCE_PATTERN}) tabs? "
        r'of "(?P<space_name>.*)" (are|is) disabled'
    ),
    converters={"tabs_list": _parse_tabs_list},
)
@repeat_failed(WAIT_BACKEND * 2)
def assert_tabs_of_space_disabled(
    selenium: SeleniumDrivers, browser_id: str, tabs_list: list[str], space_name: str
) -> None:
    page = OZLoggedIn(selenium[browser_id]).data
    page.spaces_headers_list[space_name].click()
    space = page.spaces_list[space_name]

    for tab in tabs_list:
        assert space.is_element_disabled(tab), f"Tab {tab} is not disabled for {space}"


@wt(parsers.parse('user of {browser_id} sees "{text}" error on spaces page'))
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_error_detail_text_spaces(selenium: SeleniumDrivers, browser_id: str, text: str) -> None:
    driver = selenium[browser_id]
    switch_to_top_level_document(
        selenium, browser_id, lambda _driver: OZLoggedIn(_driver).is_sidebar_not_loaded()
    )
    page = OZLoggedIn(driver).data
    assert text in page.error_header, f'page with text "{text}" not found'


@wt(
    parsers.parse(
        'user of {browser_id} sees that provider "{provider1}" is '
        'placed east of "{provider2}" on world map'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def check_two_providers_places(
    selenium: SeleniumDrivers,
    browser_id: str,
    hosts: Hosts,
    provider1: str,
    provider2: str,
) -> None:
    driver = selenium[browser_id]
    page = "providers"
    current_page = getattr(OZLoggedIn(driver).data, _get_subpage_name(page))

    provider1_name = hosts[provider1]["name"]
    provider2_name = hosts[provider2]["name"]

    provider1_position = current_page.map.get_provider_horizontal_position(provider1_name, driver)
    provider2_position = current_page.map.get_provider_horizontal_position(provider2_name, driver)

    # the higher value of position the further on the east provider appears
    assert provider1_position > provider2_position, (
        f'Provider "{provider1}" appears west of provider "{provider2}"'
    )


@wt(
    parsers.parse('user of {browser_id} writes "{text}" into input box in space title sidebar item')
)
def write_into_input_box_in_space_title_sidebar_item(
    selenium: SeleniumDrivers, browser_id: str, text: str
) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).data.input_rename = text


@wt(parsers.parse("user of {browser_id} clicks on save icon in space title sidebar item"))
def click_save_in_space_title_sidebar_item(selenium: SeleniumDrivers, browser_id: str) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).data.save_icon.click()
