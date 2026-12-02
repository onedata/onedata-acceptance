"""This module contains meta steps for operations on members page in Onezone
using web GUI
"""

__author__ = "Katarzyna Such"
__copyright__ = "Copyright (C) 2021 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import contextlib
from typing import Literal, get_args

import yaml
from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

from tests.gui.constants import WAIT_FRONTEND
from tests.gui.meta_steps.onezone.common import get_membership_paths
from tests.gui.steps.common.common import get_onezone_subpage
from tests.gui.steps.common.notifies import dismiss_notifies_if_present
from tests.gui.steps.modals.modal import (
    assert_element_text_in_modal,
    click_modal_button,
    wt_wait_for_modal_to_appear,
)
from tests.gui.steps.onepanel.common import wt_click_on_subitem_for_item
from tests.gui.steps.onezone.automation.automation_basic import (
    click_on_option_of_inventory_on_left_sidebar_menu,
)
from tests.gui.steps.onezone.clusters import click_on_record_in_clusters_menu
from tests.gui.steps.onezone.groups import open_group_subpage
from tests.gui.steps.onezone.harvesters.discovery import (
    click_on_option_of_harvester_on_left_sidebar_menu,
)
from tests.gui.steps.onezone.members import (
    assert_member_is_in_parent_members_list,
    assert_membership_access_denied_message_and_bulk_edit_button,
    assert_privileges_in_members_subpage,
    change_to_tab_name,
    click_member_checkbox,
    click_member_menu,
    click_on_bulk_edit,
    click_on_option_in_members_list_menu,
    click_remove_member_option,
    close_element_in_members_list,
    find_members_page,
    get_privilege_tree,
    open_members_page_for_parent,
    see_privileges_for_member,
    set_privileges_in_members_subpage_on_modal,
    try_setting_privileges_in_members_subpage,
)
from tests.gui.steps.onezone.spaces import (
    click_element_on_lists_on_left_sidebar_menu,
    click_on_option_of_space_on_left_sidebar_menu,
)
from tests.gui.type_definitions import MembersParentType, MemberType, TmpMemory
from tests.gui.utils.onezone.members_subpage import MembersList, MembersPage, PagesControl
from tests.gui.utils.text import ELEMENTS_SEQUENCE_PATTERN, parse_elements_sequence
from tests.type_definitions import Hosts, SeleniumDrivers
from tests.utils.bdd_utils import parsers, wt


def _close_visible_member_rows(
    members_list: MembersList,
) -> None:
    """Close opened rows in order."""
    for member in members_list.get_visible_members():
        if member.is_opened():
            member.header.click()


def _advance_to_next_members_page(members_list: MembersList, wait: WebDriverWait) -> bool:
    """Return True if the list advanced to the next page."""
    pages_control = members_list.pages_control
    current_page = pages_control.current_page
    if current_page == pages_control.pages_count:
        return False

    expected_page = current_page + 1
    pages_control.next_page.click()
    wait.until(lambda _: members_list.pages_control.current_page == expected_page)
    return True


def _find_and_click_member_on_page(
    members_list: MembersList, member_name: str, driver: WebDriver, wait: WebDriverWait
) -> bool:
    """Return whether the requested member was found and clicked on this page."""
    seen_member_names: set[str] = set()
    while True:
        members = members_list.get_visible_members()
        if not members:
            return False

        member_names = {member.name for member in members}
        if member_name in member_names:
            member_item = members_list.items[member_name]
            if not member_item.is_opened():
                member_item.click()
            return True

        seen_member_names.update(member_names)
        driver.execute_script("arguments[0].scrollIntoView(true);", members[-1].web_elem)

        try:
            # Wait for a member name we haven’t seen on this page.
            wait.until(lambda _: set(members_list.get_visible_member_names()) - seen_member_names)
        except TimeoutException:
            return False


def click_element_in_members_list(
    selenium: SeleniumDrivers,
    browser_id: str,
    parent_type: MembersParentType,
    member_type: MemberType,
    member_name: str,
) -> None:
    driver = selenium[browser_id]
    wait = WebDriverWait(
        driver, WAIT_FRONTEND, ignored_exceptions=(StaleElementReferenceException,)
    )
    members_list: MembersList = wait.until(
        lambda _: getattr(find_members_page(driver, parent_type), f"{member_type}s"),
        message=f"Could not load the {parent_type} members {member_type}s list",
    )

    pages_control: PagesControl | None = None
    with contextlib.suppress(NoSuchElementException):
        pages_control = members_list.pages_control

    if pages_control is not None and pages_control.current_page > 1:
        pages_control.first_page.click()
        wait.until(lambda _: members_list.pages_control.current_page == 1)

    while True:
        # Expanded rows affect which members are visible.
        _close_visible_member_rows(members_list)

        if _find_and_click_member_on_page(members_list, member_name, driver, wait):
            return

        # Check for another page when scrolling finds no new members
        # or the current page is empty.
        if pages_control is None or not _advance_to_next_members_page(members_list, wait):
            break

    raise NoSuchElementException(
        f'Could not find {member_type} "{member_name}" in the {parent_type} members list'
    )


@wt(
    parsers.parse(
        'user of {browser_id} sees that {item_type} "{item_name}" has '
        'following privilege configuration for {target} "{name}":\n{config}'
    )
)
def assert_privilege_config_for_user(
    selenium: SeleniumDrivers,
    browser_id: str,
    item_name: str,
    item_type: MembersParentType,
    name: str,
    config: str,
    target: MemberType,
    hosts: Hosts,
) -> None:
    list_type = target + "s"

    option = item_type + "s" if item_type != "inventory" else "automation"
    option2 = "Members"

    data = yaml.load(config, yaml.Loader)
    privileges = data["privileges"]

    if item_type != "cluster":
        click_element_on_lists_on_left_sidebar_menu(selenium, browser_id, option, item_name)

    if item_type == "space":
        click_on_option_of_space_on_left_sidebar_menu(selenium, browser_id, item_name, option2)
    elif item_type == "harvester":
        click_on_option_of_harvester_on_left_sidebar_menu(selenium, browser_id, item_name, option2)
    elif item_type == "inventory":
        click_on_option_of_inventory_on_left_sidebar_menu(selenium, browser_id, item_name, option2)
    elif item_type == "group":
        open_group_subpage(selenium, browser_id, item_name, option2.lower())
    elif item_type == "cluster":
        click_on_record_in_clusters_menu(selenium, browser_id, item_name, hosts)
        wt_click_on_subitem_for_item(selenium, [browser_id], option, option2, item_name, hosts)

    click_element_in_members_list(selenium, browser_id, item_type, target, name)
    privilege_tree = get_privilege_tree(selenium, browser_id, item_type, list_type, name)
    privilege_tree.assert_privileges(selenium, browser_id, privileges)


@wt(
    parsers.re(
        r'user of (?P<browser_id>.*) (?P<action>opens|closes) "(?P<member_name>.*)" '
        r'(?P<member_type>user|group) in "(?P<name>.*)" '
        r"(?P<parent_type>space|group|cluster|harvester|automation) members "
        r"(?P<list_type>user|group)s list"
    )
)
def change_member_row_expansion(
    selenium: SeleniumDrivers,
    browser_id: str,
    action: Literal["opens", "closes"],
    parent_type: MembersParentType,
    member_type: MemberType,
    member_name: str,
) -> None:
    if action == "opens":
        click_element_in_members_list(selenium, browser_id, parent_type, member_type, member_name)
    else:
        close_element_in_members_list(selenium, browser_id, parent_type, member_type, member_name)


@wt(
    parsers.re(
        r'user of (?P<browser_id>.*) removes "(?P<member_name>.*)" '
        r'(?P<member_type>user|group) from "(?P<parent_name>.*)" '
        r"(?P<member_parent>cluster|group|harvester|space|automation) members"
    )
)
def remove_member_from_parent(
    selenium: SeleniumDrivers,
    browser_id: str,
    member_name: str,
    member_type: MemberType,
    parent_name: str,
    tmp_memory: TmpMemory,
    member_parent: MembersParentType,
) -> None:
    driver = selenium[browser_id]

    if member_parent != "cluster":
        page_name = change_to_tab_name(member_parent)
        main_page = get_onezone_subpage(driver, page_name)
        open_members_page_for_parent(driver, main_page, member_parent, parent_name)

    if member_type == "group":
        modal_name_prefix = (
            "remove group from " if member_parent != "group" else "remove subgroup from "
        )
    else:
        modal_name_prefix = "remove user from "

    click_member_menu(driver, member_parent, member_type, member_name)
    click_remove_member_option(driver)

    parent_label = "atm. inventory" if member_parent == "automation" else member_parent
    modal_name = modal_name_prefix + parent_label

    wt_wait_for_modal_to_appear(selenium, browser_id, modal_name, tmp_memory)
    click_modal_button(selenium, browser_id, "Remove", "Remove modal")
    dismiss_notifies_if_present(driver)


def fail_to_set_privileges_using_op_gui(
    user: str,
    space_name: str,
    member_name: str,
    member_type: MemberType,
    config: str,
    selenium: SeleniumDrivers,
) -> None:
    button = "Members"
    option = "fails to set"
    where: MembersParentType = "space"

    click_on_option_of_space_on_left_sidebar_menu(selenium, user, space_name, button)
    click_element_in_members_list(selenium, user, where, member_type, member_name)
    try_setting_privileges_in_members_subpage(
        selenium,
        user,
        member_name,
        member_type,
        where,
        config,
        option,
    )


def assert_privileges_in_space_using_op_gui(
    user: str,
    space_name: str,
    member_name: str,
    member_type: MemberType,
    config: str,
    selenium: SeleniumDrivers,
) -> None:
    option = "Members"
    where: MembersParentType = "space"
    click_on_option_of_space_on_left_sidebar_menu(selenium, user, space_name, option)
    click_element_in_members_list(selenium, user, where, member_type, member_name)
    assert_privileges_in_members_subpage(
        selenium,
        user,
        member_name,
        member_type,
        where,
        config,
        True,
    )


def fail_to_create_invitation_in_space_using_op_gui(
    user: str, space_name: str, selenium: SeleniumDrivers
) -> None:
    option = "Members"
    button = "Invite user using token"
    where: MembersParentType = "space"
    member = "users"
    modal = "Invite using token"
    text = "This resource could not be loaded"
    element = "alert"
    click_on_option_of_space_on_left_sidebar_menu(selenium, user, space_name, option)
    click_on_option_in_members_list_menu(selenium, user, button, where, member)
    assert_element_text_in_modal(selenium, user, modal, text, element)


def assert_not_user_in_space_using_op_gui(
    user: str, space_name: str, member_name: str, selenium: SeleniumDrivers
) -> None:
    option = "does not see"
    member_type = "user"
    parent_type: MembersParentType = "space"
    assert_member_is_in_parent_members_list(
        selenium,
        user,
        option,
        member_name,
        member_type,
        space_name,
        parent_type,
    )


def assert_group_in_space_using_op_gui(
    selenium: SeleniumDrivers, user: str, space_name: str, group_name: str
) -> None:
    option1 = "Members"
    option2 = "sees"
    member_type = "group"
    parent_type: MembersParentType = "space"
    click_on_option_of_space_on_left_sidebar_menu(selenium, user, space_name, option1)
    assert_member_is_in_parent_members_list(
        selenium,
        user,
        option2,
        group_name,
        member_type,
        space_name,
        parent_type,
    )


@wt(
    parsers.re(
        rf"users? of (?P<browser_ids>{ELEMENTS_SEQUENCE_PATTERN}) cannot view "
        r'group "(?P<group>.*)" membership due to lack of privileges'
    ),
    converters={
        "browser_ids": parse_elements_sequence,
    },
)
def assert_cannot_view_group_membership(
    selenium: SeleniumDrivers, browser_ids: list[str], group: str
) -> None:
    for browser_id in browser_ids:
        open_group_subpage(selenium, browser_id, group, "members")

        expected_message = "Insufficient privileges to access this resource."
        assert_membership_access_denied_message_and_bulk_edit_button(
            selenium, browser_id, expected_message
        )


@wt(
    parsers.re(
        r"user of (?P<browser_id>\w+) changes privileges for"
        r' (?P<member_type>user|group) "(?P<member_name>\w+)" in group'
        r' "(?P<group_name>\w+)" members subpage into following:\n(?P<config>(.|\s)*)'
    )
)
def choose_member_and_set_privileges_on_groups_subpage(
    selenium: SeleniumDrivers,
    group_name: str,
    browser_id: str,
    member_name: str,
    member_type: MemberType,
    config: str,
) -> None:
    open_group_subpage(selenium, browser_id, group_name, "members")
    click_element_in_members_list(selenium, browser_id, "group", member_type, member_name)
    see_privileges_for_member(selenium, browser_id, "group", member_type, member_name)
    click_member_checkbox(selenium, browser_id, member_name, f"{member_type}s")
    click_on_bulk_edit(browser_id, selenium)
    set_privileges_in_members_subpage_on_modal(selenium, browser_id, config)


@wt(
    parsers.re(
        r"user of (?P<browser_id>\w+) sees following "
        r"(?P<option>effective |)privileges for "
        r'(?P<member_type>user|group) "(?P<member_name>[^"]+)" in group '
        r'"(?P<group_name>[^"]+)" members subpage:\n(?P<config>(.|\s)*)'
    )
)
def choose_member_and_assert_privileges_on_groups_subpage(
    selenium: SeleniumDrivers,
    group_name: str,
    browser_id: str,
    member_name: str,
    member_type: MemberType,
    option: str,
    config: str,
) -> None:
    open_group_subpage(selenium, browser_id, group_name, "members")
    click_element_in_members_list(selenium, browser_id, "group", member_type, member_name)
    assert_privileges_in_members_subpage(
        selenium, browser_id, member_name, member_type, "group", config, option
    )


MEMBERS_PARENT_TYPE_PATTERN = "|".join(get_args(MembersParentType.__value__))


def open_member_in_members_list(
    selenium: SeleniumDrivers,
    browser_id: str,
    parent_type: MembersParentType,
    parent_name: str,
    member_type: MemberType,
    member_name: str,
    hosts: Hosts,
) -> MembersPage:
    driver = selenium[browser_id]
    if parent_type == "cluster":
        wt_click_on_subitem_for_item(
            selenium, [browser_id], "CLUSTERS", "Members", parent_name, hosts
        )
    else:
        main_page = get_onezone_subpage(driver, change_to_tab_name(parent_type))
        open_members_page_for_parent(driver, main_page, parent_type, parent_name)

    click_element_in_members_list(selenium, browser_id, parent_type, member_type, member_name)
    return find_members_page(driver, parent_type)


@wt(
    parsers.re(
        r"user of (?P<browser_id>\w+) sees following membership rows for "
        r'(?P<member_type>user|group) "(?P<member_name>[^"]+)" '
        rf"in (?P<parent_type>{MEMBERS_PARENT_TYPE_PATTERN}) "
        r'"(?P<parent_name>[^"]+)" members subpage:\n(?P<config>[\s\S]*)'
    )
)
def assert_presence_of_given_membership_rows(
    selenium: SeleniumDrivers,
    browser_id: str,
    member_type: MemberType,
    member_name: str,
    parent_type: MembersParentType,
    parent_name: str,
    config: str,
    hosts: Hosts,
) -> None:
    driver = selenium[browser_id]
    members_page = open_member_in_members_list(
        selenium, browser_id, parent_type, parent_name, member_type, member_name, hosts
    )
    actual_paths = get_membership_paths(driver, members_page.memberships)

    for row in yaml.safe_load(config):
        alternatives = row["at least one of"] if isinstance(row, dict) else [row]
        expected_paths = [[name.strip() for name in path.split("->")] for path in alternatives]
        assert any(path in actual_paths for path in expected_paths), (
            f"Expected at least one membership path from {expected_paths!r}, found {actual_paths!r}"
        )


@wt(
    parsers.re(
        r"user of (?P<browser_id>\w+) sees message about limit of displayed membership paths for "
        r'(?P<member_type>user|group) "(?P<member_name>[^"]+)" '
        rf"in (?P<parent_type>{MEMBERS_PARENT_TYPE_PATTERN}) "
        r'"(?P<parent_name>[^"]+)" members subpage'
    )
)
def assert_membership_paths_limit_message_displayed(
    selenium: SeleniumDrivers,
    browser_id: str,
    parent_type: MembersParentType,
    parent_name: str,
    member_type: MemberType,
    member_name: str,
    hosts: Hosts,
) -> None:
    members_page = open_member_in_members_list(
        selenium, browser_id, parent_type, parent_name, member_type, member_name, hosts
    )
    expected_message = "Limit reached — showing first 10 results."
    displayed_message = members_page.memberships_limit_info

    assert displayed_message == expected_message, (
        f"Message: {displayed_message} is not as expected: {expected_message}"
    )
