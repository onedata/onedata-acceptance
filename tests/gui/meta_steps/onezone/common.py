"""This module contains meta steps for common operations in Onezone
using web GUI
"""

from collections.abc import Callable
from itertools import zip_longest

from _pytest._py.path import LocalPath
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver

from tests.gui.steps.common.browser_creation import create_instances_of_webdriver
from tests.gui.steps.common.login import (
    login_using_basic_auth,
    press_sign_in_btn_on_login_page,
    wt_enter_password_of_user,
    wt_enter_text_to_field_in_login_form,
)
from tests.gui.steps.common.url import (
    HOSTS_SEQUENCE_PATTERN,
    g_open_onedata_service_page,
    parse_hosts_sequence,
)
from tests.gui.steps.oneprovider.data_tab import (
    assert_browser_in_tab_in_op,
    choose_provider_in_selected_page,
    click_choose_other_oneprovider_on_file_browser,
)
from tests.gui.steps.onezone.manage_account import (
    click_edit_password_form,
    click_emergency_panel_logout,
    click_on_option_in_account_settings_in_oz,
    confirm_password_change,
    confirm_username_change,
    enter_new_username,
    enter_password_change_values,
    expand_account_settings_in_oz,
    open_manage_account_page,
    start_username_change,
)
from tests.gui.steps.onezone.providers import (
    click_visit_provider,
    open_provider_popover_on_world_map,
)
from tests.gui.steps.onezone.spaces import (
    click_element_on_lists_on_left_sidebar_menu,
    click_on_option_of_space_on_left_sidebar_menu,
)
from tests.gui.type_definitions import MemberType, TmpMemory
from tests.gui.utils.core.web_objects import PageObjectsSequence
from tests.gui.utils.onezone.members_subpage import MembershipRow
from tests.gui.utils.text import ELEMENTS_SEQUENCE_PATTERN, parse_elements_sequence
from tests.type_definitions import Hosts, JsonObject, SeleniumDrivers, SeleniumFixtureState
from tests.utils.bdd_utils import given, parsers, wt
from tests.utils.user_utils import Users


@given(
    parsers.re(
        rf"opened (?P<browser_id_list>{ELEMENTS_SEQUENCE_PATTERN}) with "
        rf"(?P<user_list>{ELEMENTS_SEQUENCE_PATTERN}) "
        rf"signed in to (?P<host_list>{HOSTS_SEQUENCE_PATTERN}) service"
    ),
    converters={
        "browser_id_list": parse_elements_sequence,
        "user_list": parse_elements_sequence,
        "host_list": parse_hosts_sequence,
    },
)
def login_using_gui(
    host_list: list[str],
    selenium: SeleniumFixtureState,
    driver: WebDriver,
    tmpdir: LocalPath,
    tmp_memory: TmpMemory,
    xvfb: list[str],
    driver_type: str,
    displays: dict[str, str],
    hosts: Hosts,
    users: Users,
    browser_id_list: list[str],
    user_list: list[str],
    test_type: str,
    capabilities: JsonObject,
) -> None:
    create_instances_of_webdriver(
        selenium,
        driver,
        user_list,
        tmpdir,
        tmp_memory,
        driver_type,
        xvfb,
        displays,
        capabilities,
    )
    g_open_onedata_service_page(selenium, user_list, host_list, hosts)
    browsers_to_users = selenium.request.getfixturevalue("browsers_to_users")

    for browser, user in zip(browser_id_list, user_list, strict=False):
        browsers_to_users[browser] = user
        if test_type == "gui":
            selenium[browser] = selenium[user]
            selenium.pop(user, None)
        # some mixed tests steps also use browser instances
        elif test_type == "mixed":
            selenium[browser] = selenium[user]
        tmp_memory[browser] = tmp_memory[user]
        displays[browser] = displays[user]

    # mixed tests use user_list instead of browser_id_list because
    # some mixed steps don't use browser
    login_ids = browser_id_list if test_type == "gui" else user_list
    login_using_basic_auth(selenium, login_ids, user_list, users, host_list)


def visit_op(selenium: SeleniumDrivers, browser_id: str, provider_name: str) -> None:
    driver = selenium[browser_id]
    open_provider_popover_on_world_map(selenium, browser_id, provider_name)
    click_visit_provider(driver)


def g_wt_visit_op(
    selenium: SeleniumDrivers,
    browser_id_list: list[str],
    providers_list: list[str],
    hosts: Hosts,
) -> None:
    for browser_id, provider in zip_longest(
        browser_id_list,
        providers_list,
        fillvalue=providers_list[-1],
    ):
        visit_op(selenium, browser_id, hosts[provider]["name"])


@given(
    parsers.re(
        rf"opened (?P<providers_list>{ELEMENTS_SEQUENCE_PATTERN}) Oneprovider view in"
        r" web GUI by (users? of"
        rf" )?(?P<browser_id_list>{ELEMENTS_SEQUENCE_PATTERN})"
    ),
    converters={
        "browser_id_list": parse_elements_sequence,
        "providers_list": parse_elements_sequence,
    },
)
def g_visit_op(
    selenium: SeleniumDrivers,
    browser_id_list: list[str],
    providers_list: list[str],
    hosts: Hosts,
) -> None:
    g_wt_visit_op(selenium, browser_id_list, providers_list, hosts)


@wt(
    parsers.re(
        rf"users? of (?P<browser_id_list>{ELEMENTS_SEQUENCE_PATTERN}) opens? "
        rf"(?P<providers_list>{ELEMENTS_SEQUENCE_PATTERN}) Oneprovider view in web GUI"
    ),
    converters={
        "browser_id_list": parse_elements_sequence,
        "providers_list": parse_elements_sequence,
    },
)
def wt_visit_op(
    selenium: SeleniumDrivers,
    browser_id_list: list[str],
    providers_list: list[str],
    hosts: Hosts,
) -> None:
    g_wt_visit_op(selenium, browser_id_list, providers_list, hosts)


def visit_file_browser(
    selenium: SeleniumDrivers,
    providers_list: list[str],
    spaces_list: list[str],
    browser_id_list: list[str],
    tmp_memory: TmpMemory,
    hosts: Hosts,
) -> None:
    option = "spaces"
    option_in_submenu = "Files"

    for browser_id, provider, space in zip_longest(
        browser_id_list,
        providers_list,
        spaces_list,
    ):
        click_element_on_lists_on_left_sidebar_menu(selenium, browser_id, option, space)
        click_on_option_of_space_on_left_sidebar_menu(
            selenium, browser_id, space, option_in_submenu
        )
        click_choose_other_oneprovider_on_file_browser(selenium, browser_id)
        choose_provider_in_selected_page(selenium, browser_id, provider, hosts)
        assert_browser_in_tab_in_op(selenium, browser_id, tmp_memory, "file browser")


@given(
    parsers.re(
        rf"opened (?P<providers_list>{ELEMENTS_SEQUENCE_PATTERN}) "
        r"Oneprovider file browser "
        rf"for (?P<spaces_list>{ELEMENTS_SEQUENCE_PATTERN}) space in web GUI "
        rf"by (users? of )?(?P<browser_id_list>{ELEMENTS_SEQUENCE_PATTERN})"
    ),
    converters={
        "browser_id_list": parse_elements_sequence,
        "providers_list": parse_elements_sequence,
        "spaces_list": parse_elements_sequence,
    },
)
def g_visit_file_browser(
    selenium: SeleniumDrivers,
    providers_list: list[str],
    spaces_list: list[str],
    browser_id_list: list[str],
    tmp_memory: TmpMemory,
    hosts: Hosts,
) -> None:
    visit_file_browser(
        selenium,
        providers_list,
        spaces_list,
        browser_id_list,
        tmp_memory,
        hosts,
    )


@wt(
    parsers.re(
        rf"users? of (?P<browser_id_list>{ELEMENTS_SEQUENCE_PATTERN}) opens? "
        rf"(?P<providers_list>{ELEMENTS_SEQUENCE_PATTERN}) Oneprovider file browser "
        rf"for (?P<spaces_list>{ELEMENTS_SEQUENCE_PATTERN}) space"
    ),
    converters={
        "browser_id_list": parse_elements_sequence,
        "providers_list": parse_elements_sequence,
        "spaces_list": parse_elements_sequence,
    },
)
def wt_visit_file_browser(
    selenium: SeleniumDrivers,
    providers_list: list[str],
    spaces_list: list[str],
    browser_id_list: list[str],
    tmp_memory: TmpMemory,
    hosts: Hosts,
) -> None:
    visit_file_browser(
        selenium,
        providers_list,
        spaces_list,
        browser_id_list,
        tmp_memory,
        hosts,
    )


def get_membership_paths(
    driver: WebDriver, records: PageObjectsSequence[MembershipRow]
) -> list[list[str]]:
    all_relations = []
    for record in records:
        row = record.web_elem
        driver.execute_script("arguments[0].scrollIntoView(true);", row)
        elements = row.find_elements(
            By.CSS_SELECTOR,
            ".membership-row-element.membership-block",
        )
        relations = [elem.text.split()[0] for elem in elements if elem.text]
        if relations:
            all_relations.append(relations)
    return all_relations


def search_for_members(
    driver: WebDriver,
    records: PageObjectsSequence[MembershipRow],
    member_name: str,
    parent_name: str,
    member_type: MemberType | None,
    matches_member: Callable[[MemberType, int], bool] | None = None,
    action: Callable[[MembershipRow, int], None] | None = None,
) -> bool:
    if matches_member is not None and member_type is None:
        raise ValueError("member_type is required when matches_member is supplied")

    membership_paths = get_membership_paths(driver, records)
    for membership_row, record in zip(membership_paths, records, strict=True):
        if member_name not in membership_row or parent_name not in membership_row:
            continue
        member_index = membership_row.index(member_name)
        parent_index = membership_row.index(parent_name)
        if member_index + 1 != parent_index:
            continue
        if (
            matches_member is not None
            and member_type is not None
            and not matches_member(member_type, member_index)
        ):
            continue
        if action is not None:
            action(record, member_index)
        return True
    return False


@wt(parsers.parse("user of {browser_id} logs out from Onezone page"))
def logout_from_onezone_page(selenium: SeleniumDrivers, browser_id: str) -> None:
    open_manage_account_page(selenium, browser_id)
    expand_account_settings_in_oz(selenium, browser_id)
    click_on_option_in_account_settings_in_oz(selenium, browser_id, "Logout")


@wt(parsers.parse("user of {browser_id} logs out from Onezone Emergency panel"))
def logout_from_onezone_emergency_panel(selenium: SeleniumDrivers, browser_id: str) -> None:
    open_manage_account_page(selenium, browser_id)
    click_emergency_panel_logout(selenium, browser_id)


@wt(parsers.parse("user of {browser_id} changes {username} username to {new_username}"))
def change_username(
    selenium: SeleniumDrivers,
    browser_id: str,
    username: str,
    new_username: str,
    users: Users,
) -> None:
    open_manage_account_page(selenium, browser_id)
    expand_account_settings_in_oz(selenium, browser_id)
    click_on_option_in_account_settings_in_oz(selenium, browser_id, "Manage account")
    start_username_change(selenium, browser_id)
    enter_new_username(selenium, browser_id, new_username)
    confirm_username_change(selenium, browser_id)
    users[username].username = new_username


@wt(parsers.parse("user of {browser_id} changes {username} password to {new_password}"))
def change_password(
    selenium: SeleniumDrivers,
    browser_id: str,
    new_password: str,
    username: str,
    users: Users,
) -> None:
    cur_passwd = users[username].password
    open_manage_account_page(selenium, browser_id)
    expand_account_settings_in_oz(selenium, browser_id)
    click_on_option_in_account_settings_in_oz(selenium, browser_id, "Manage account")
    click_edit_password_form(selenium, browser_id)
    enter_password_change_values(selenium, browser_id, cur_passwd, new_password)
    confirm_password_change(selenium, browser_id)
    users[username].password = new_password


@wt(
    parsers.parse(
        'user of {browser_id} logins as "{username}" without closing authentication info alert'
    )
)
def wt_sign_in_to_onezone_without_closing_auth_info_alert(
    selenium: SeleniumDrivers,
    browser_id: str,
    username: str,
    users: Users,
) -> None:
    wt_enter_text_to_field_in_login_form(selenium, browser_id, "Username", username)
    wt_enter_password_of_user(selenium, browser_id, username, users)
    press_sign_in_btn_on_login_page(selenium, browser_id)
