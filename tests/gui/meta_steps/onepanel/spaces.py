"""This module contains meta steps for operations on spaces in Onepanel
using web GUI
"""

__author__ = "Michal Cwiertnia"
__copyright__ = "Copyright (C) 2017 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import time
from functools import partial

import pytest
import yaml
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement as SeleniumWebElement
from selenium.webdriver.support.ui import WebDriverWait

from tests.gui.constants import WAIT_BACKEND
from tests.gui.meta_steps.rest.spaces import revoke_all_space_supports_using_rest
from tests.gui.steps.common.common import wait_until_toggle_in_state
from tests.gui.steps.common.notifies import (
    dismiss_notifies_if_present,
    is_notify_popup_visible_and_close_all_alert_popups,
)
from tests.gui.steps.common.url import wait_till_main_content_loaded
from tests.gui.steps.modals.modal import assert_error_modal_with_text_appeared
from tests.gui.steps.onepanel.common import wt_click_on_subitem_for_item
from tests.gui.steps.onepanel.spaces import (
    click_accept_button_in_quota_editor_and_return_quota_editor_getter,
    click_change_quota_button,
    click_on_btn_in_space_support_form,
    click_on_navigation_tab_in_space,
    click_start_cleaning_now,
    click_start_scan_button_in_sync_chart,
    copy_supported_space_id,
    get_cleaning_reports_count,
    get_space_option_toggle,
    get_spaces_list_from_spaces_page,
    register_revoke_space_support_finalizer,
    remove_space_instead_of_revoke,
    toggle_in_storage_import_configuration_is_enabled,
    type_value_to_quota_input,
    wait_for_start_cleaning_confirmation,
    wait_for_start_scan_button_state,
    wait_for_storage_import_scan_start_confirmation,
    wt_assert_correct_supported_space_opened,
    wt_assert_proper_space_configuration_in_panel,
    wt_click_on_support_space_btn_on_condition,
    wt_clicks_on_btn_in_cease_support_modal,
    wt_clicks_on_btn_in_space_toolbar_in_panel,
    wt_clicks_on_button_in_space_record,
    wt_clicks_on_option_in_spaces_page,
    wt_clicks_on_understand_risk_in_cease_support_modal,
    wt_copy_space_id_in_spaces_page_in_onepanel,
    wt_disable_option_box_in_space_support_form,
    wt_enable_option_box_in_space_support_form,
    wt_expands_toolbar_icon_for_space_in_onepanel,
    wt_open_space_item_in_spaces_page_op_panel,
    wt_select_mode_in_space_support_form,
    wt_select_storage_in_support_space_form,
    wt_select_unit_in_space_support_form,
    wt_type_received_token_to_support_token_field,
    wt_type_text_to_input_box_in_space_support_form,
    wt_type_text_to_input_box_in_storage_import_configuration,
)
from tests.gui.steps.oneprovider.common import wait_for_item_to_disappear
from tests.gui.steps.onezone.clusters import click_on_record_in_clusters_menu
from tests.gui.steps.onezone.spaces import click_on_option_in_the_sidebar
from tests.gui.type_definitions import Clipboard, TmpMemory
from tests.gui.utils import Onepanel
from tests.gui.utils.common.popups.generic import AlertPopup
from tests.gui.utils.onepanel.spaces import StartScanState
from tests.gui.utils.text import ELEMENTS_SEQUENCE_PATTERN, parse_elements_sequence
from tests.gui.utils.web_elem_utils import (
    wait_for_element_to_disappear_using_getter,
    wait_for_visible_element_using_getter,
)
from tests.type_definitions import Hosts, SeleniumDrivers
from tests.utils.bdd_utils import given, parsers, wt
from tests.utils.user_utils import User, Users
from tests.utils.utils import repeat_failed


@wt(parsers.parse('user of {browser_id} enables {toggle_name} in "{space}" space in Onepanel'))
def enable_space_option_in_onepanel(
    selenium: SeleniumDrivers, browser_id: str, toggle_name: str
) -> None:
    driver = selenium[browser_id]
    toggle_getter = partial(get_space_option_toggle, toggle_name=toggle_name)

    @repeat_failed(timeout=WAIT_BACKEND)
    def check_toggle() -> None:
        toggle_getter(driver).check()

    check_toggle()
    wait_until_toggle_in_state(
        toggle_getter, driver, toggle_name=toggle_name, timeout=WAIT_BACKEND * 3, checked=True
    )


@wt(
    parsers.re(
        r'user of (?P<browser_id>.+?) clicks on "Support space" '
        r"button in support space form in Onepanel"
    )
)
def support_space_using_form(selenium: SeleniumDrivers, browser_id: str) -> None:
    driver = selenium[browser_id]
    # Getter avoids raising NoSuchElementException before the wait starts.
    support_space_btn = wait_for_visible_element_using_getter(
        driver,
        lambda current_driver: Onepanel(current_driver).content.spaces.form.support_space,
    )
    click_on_btn_in_space_support_form(selenium, browser_id)
    wait_for_item_to_disappear(support_space_btn.web_elem, driver)
    is_notify_popup_visible_and_close_all_alert_popups(
        selenium,
        browser_id,
        AlertPopup.ADDED_SPACE_SUPPORT,
    )


@wt(
    parsers.re(
        r'user of (?P<user>.+?) supports "(?P<space_name>.*)" space '
        r'in "(?P<provider_name>.+?)" Oneprovider panel service '
        r"with following configuration:\n(?P<config>(.|\s)*)"
    )
)
def wt_support_space_in_op_panel_using_gui(
    selenium: SeleniumDrivers,
    user: str,
    config: str,
    tmp_memory: TmpMemory,
    space_name: str,
    provider_name: str,
    hosts: Hosts,
    clipboard: Clipboard,
    displays: dict[str, str],
    request: pytest.FixtureRequest,
    onepanel_credentials: User,
    spaces: dict[str, str],
) -> None:
    result = "succeeds"

    result_to_support_space_in_op_panel_using_gui(
        selenium,
        user,
        config,
        result,
        tmp_memory,
        space_name,
        provider_name,
        hosts,
        clipboard,
        displays,
        request,
        onepanel_credentials,
        spaces,
    )


@wt(
    parsers.parse(
        'user of {user} {result} to support "{space_name}" space '
        'in "{provider_name}" Oneprovider panel service with '
        "following configuration:\n{config}"
    )
)
def result_to_support_space_in_op_panel_using_gui(
    selenium: SeleniumDrivers,
    user: str,
    config: str,
    result: str,
    tmp_memory: TmpMemory,
    space_name: str,
    provider_name: str,
    hosts: Hosts,
    clipboard: Clipboard,
    displays: dict[str, str],
    request: pytest.FixtureRequest,
    onepanel_credentials: User,
    spaces: dict[str, str],
) -> None:
    support_space_in_op_panel_using_gui(selenium, user, config, tmp_memory, provider_name, hosts)
    if result == "succeeds":
        wait_till_main_content_loaded(selenium[user])
        is_notify_popup_visible_and_close_all_alert_popups(
            selenium, user, AlertPopup.ADDED_SPACE_SUPPORT
        )
        space_id = assert_correct_supported_space_opened_and_get_its_id(
            selenium, user, space_name, clipboard, displays, spaces
        )
        register_revoke_space_support_finalizer(
            request,
            provider_name,
            hosts,
            onepanel_credentials,
            space_id,
        )
    else:
        assert_error_modal_with_text_appeared(selenium, user, "Space supporting failed")


def assert_correct_supported_space_opened_and_get_its_id(
    selenium: SeleniumDrivers,
    browser_id: str,
    space_name: str,
    clipboard: Clipboard,
    displays: dict[str, str],
    spaces: dict[str, str],
) -> str:
    wt_assert_correct_supported_space_opened(selenium, browser_id, space_name)
    copy_supported_space_id(selenium[browser_id])
    clip = clipboard.paste(display=displays[browser_id])
    assert spaces[space_name] == clip, "space ID is different than actual"
    return clip


def _set_toggle_state(
    selenium: SeleniumDrivers,
    toggle_name: str,
    storage_import_configuration: dict[str, object],
    user: str,
) -> None:
    if storage_import_configuration.get(toggle_name.lower(), False):
        wt_enable_option_box_in_space_support_form(selenium, user, toggle_name)
    else:
        wt_disable_option_box_in_space_support_form(selenium, user, toggle_name)


def _handle_configure_auto_storage_import(
    selenium: SeleniumDrivers,
    user: str,
    storage_import_configuration: dict[str, object],
) -> None:
    if "max depth" in storage_import_configuration:
        wt_type_text_to_input_box_in_storage_import_configuration(
            selenium,
            user,
            str(storage_import_configuration["max depth"]),
            "Max depth",
        )

    toggles = [
        "Synchronize ACL",
        "Detect modifications",
        "Detect deletions",
        "Continuous scan",
    ]
    for toggle_name in toggles:
        if toggle_name.lower() in storage_import_configuration:
            _set_toggle_state(
                selenium,
                toggle_name,
                storage_import_configuration,
                user,
            )

    continuous_scan = "Continuous scan"
    if (
        toggle_in_storage_import_configuration_is_enabled(selenium, user, continuous_scan)
        and "scan interval [s]" in storage_import_configuration
    ):
        interval = str(storage_import_configuration["scan interval [s]"])
        interval_name = "Scan interval"
        wt_type_text_to_input_box_in_storage_import_configuration(
            selenium, user, interval, interval_name
        )


def support_space_in_op_panel_using_gui(
    selenium: SeleniumDrivers,
    user: str,
    config: str,
    tmp_memory: TmpMemory,
    provider_name: str,
    hosts: Hosts,
) -> None:
    sidebar = "Clusters"
    sub_item = "Spaces"
    input_box = "Size"

    options = yaml.load(config, yaml.Loader)
    unit = options.get("unit", "MiB")

    wt_click_on_subitem_for_item(selenium, [user], sidebar, sub_item, provider_name, hosts)
    wt_click_on_support_space_btn_on_condition(selenium, user)
    wt_select_storage_in_support_space_form(selenium, user, options["storage"])
    wt_type_received_token_to_support_token_field(selenium, user, tmp_memory)
    wt_type_text_to_input_box_in_space_support_form(selenium, user, str(options["size"]), input_box)
    wt_select_unit_in_space_support_form(selenium, user, unit)

    storage_import_configuration = options.get("storage import", False)
    if storage_import_configuration:
        if storage_import_configuration.get("mode") == "manual":
            wt_select_mode_in_space_support_form(selenium, user, "manual")
        else:
            _handle_configure_auto_storage_import(selenium, user, storage_import_configuration)

    click_on_btn_in_space_support_form(selenium, user)


@wt(
    parsers.parse(
        "user of {user} sets import configuration in Storage import tab as following:\n{config}"
    )
)
def configure_auto_storage_import_in_storage_import_tab(
    selenium: SeleniumDrivers, user: str, config: str
) -> None:
    storage_import_configuration = yaml.load(config, yaml.Loader)
    _handle_configure_auto_storage_import(selenium, user, storage_import_configuration)
    button = "Save configuration"
    alert_popup = AlertPopup.CONFIGURATION_SPACE_SUPPORT_CHANGED
    wt_clicks_on_button_in_space_record(selenium, user, button)
    is_notify_popup_visible_and_close_all_alert_popups(selenium, user, alert_popup)


@wt(
    parsers.parse(
        'user of {user} revokes "{space_name}" space support '
        'in "{provider_name}" provider in Onepanel'
    )
)
def revoke_space_support_in_op_panel_using_gui(
    selenium: SeleniumDrivers,
    user: str,
    provider_name: str,
    space_name: str,
    hosts: Hosts,
) -> None:
    sidebar = "Clusters"
    sub_item = "Spaces"
    option = "Revoke space support"

    wt_click_on_subitem_for_item(selenium, [user], sidebar, sub_item, provider_name, hosts)
    wt_expands_toolbar_icon_for_space_in_onepanel(selenium, user, space_name)
    wt_clicks_on_btn_in_space_toolbar_in_panel(selenium, user, option)

    # TODO: change after space support revoke fixes in 21.02 (VFS-6383)
    # button = "Cease support"
    # alert_popup = AlertPopup.CEASED_SUPPORT
    # wt_clicks_on_understand_risk_in_cease_support_modal(selenium, user, modals)
    # wt_clicks_on_btn_in_cease_support_modal(selenium, user, button, modals)
    # is_notify_popup_visible_and_close_all_alert_popups(selenium, user, alert_popup)
    remove_space_instead_of_revoke(selenium, user)


def configure_sync_parameters_for_space_in_op_panel_gui(
    selenium: SeleniumDrivers, user: str, config: str
) -> None:
    tab_name = "Storage import"

    click_on_navigation_tab_in_space(user, tab_name, selenium)
    wt_clicks_on_option_in_spaces_page(selenium, user)
    configure_auto_storage_import_in_storage_import_tab(selenium, user, config)


def copy_id_of_space_gui(
    selenium: SeleniumDrivers, user: str, space_name: str, tmp_memory: TmpMemory
) -> None:
    wt_open_space_item_in_spaces_page_op_panel(selenium, user, space_name)
    wt_copy_space_id_in_spaces_page_in_onepanel(selenium, user, space_name, tmp_memory)


def assert_proper_space_configuration_in_op_panel_gui(
    selenium: SeleniumDrivers,
    user: str,
    space: str,
    sync_type: str,
    conf: str,
    provider_name: str,
    hosts: Hosts,
) -> None:
    sidebar = "Clusters"
    sub_item = "Spaces"
    wt_click_on_subitem_for_item(selenium, [user], sidebar, sub_item, provider_name, hosts)
    wt_open_space_item_in_spaces_page_op_panel(selenium, user, space)
    wt_assert_proper_space_configuration_in_panel(selenium, user, sync_type, space, conf)


@given(parsers.parse("there are no spaces supported in Onepanel used by user of {browser_id}"))
def revoke_all_space_supports(selenium: SeleniumDrivers, browser_id: str, hosts: Hosts) -> None:
    sidebar = "CLUSTERS"
    sub_item = "Spaces"
    record = "oneprovider-1"

    option = "Revoke space support"
    button = "Cease support"

    click_on_option_in_the_sidebar(selenium, browser_id, sidebar)
    click_on_record_in_clusters_menu(selenium, browser_id, record, hosts)
    # wait for load cluster
    time.sleep(5)
    wt_click_on_subitem_for_item(selenium, [browser_id], sidebar, sub_item, record, hosts)
    # wait for load spaces list
    time.sleep(1)
    spaces_list = get_spaces_list_from_spaces_page(selenium, browser_id)

    while len(spaces_list) > 0:
        space = spaces_list[0]
        wt_expands_toolbar_icon_for_space_in_onepanel(selenium, browser_id, space.name)
        wt_clicks_on_btn_in_space_toolbar_in_panel(selenium, browser_id, option)
        wt_clicks_on_understand_risk_in_cease_support_modal(selenium, browser_id)
        wt_clicks_on_btn_in_cease_support_modal(selenium, browser_id, button)
        # wait for update spaces list
        time.sleep(1)
        spaces_list = get_spaces_list_from_spaces_page(selenium, browser_id)
    selenium[browser_id].refresh()


@given(
    parsers.re(
        rf"there are no spaces supported by (?P<provider_hosts>{ELEMENTS_SEQUENCE_PATTERN}) in Onepanel"
    )
)
def g_revoke_all_space_supports_using_rest(hosts: Hosts, users: Users, provider_hosts: str) -> None:
    user = "onepanel"
    for provider_host in parse_elements_sequence(provider_hosts):
        provider_hostname = hosts[provider_host]["hostname"]
        revoke_all_space_supports_using_rest(provider_hostname, user, users[user].password)


@wt(
    parsers.parse(
        "user of {browser_id} confirms changing value "
        "of {quota_type} quota in auto-cleaning tab in Onepanel"
    )
)
def confirm_quota_value_change(selenium: SeleniumDrivers, browser_id: str, quota_type: str) -> None:
    driver = selenium[browser_id]
    quota_editor_getter = click_accept_button_in_quota_editor_and_return_quota_editor_getter(
        driver, quota_type
    )

    WebDriverWait(driver, WAIT_BACKEND).until(
        lambda _: quota_editor_getter(driver).edit_button,
        message=f"waiting for {quota_type.replace('_', ' ')} to finish saving",
    )


@wt(
    parsers.parse(
        "user of {browser_id} sets {quota} quota to {value} value in auto-cleaning tab in Onepanel"
    )
)
def set_quota_in_auto_cleaning(
    selenium: SeleniumDrivers, browser_id: str, quota: str, value: str
) -> None:
    click_change_quota_button(selenium, browser_id, quota)
    type_value_to_quota_input(selenium, browser_id, quota, value)
    confirm_quota_value_change(selenium, browser_id, quota)


@wt(
    parsers.parse(
        'user of {browser_id} clicks on "Start cleaning now" button '
        "in auto-cleaning tab in Onepanel"
    )
)
def click_start_cleaning_now_and_wait_until_finished(
    selenium: SeleniumDrivers, browser_id: str
) -> None:
    driver = selenium[browser_id]

    def pacman_getter(driver: WebDriver) -> SeleniumWebElement:
        return Onepanel(driver).content.spaces.space.auto_cleaning.pacman

    click_start_cleaning_button_and_wait_for_its_state(driver)
    wait_for_element_to_disappear_using_getter(driver, pacman_getter, WAIT_BACKEND * 2)


def click_start_scan_button_and_wait_for_its_state(driver: WebDriver) -> None:
    click_start_scan_button_in_sync_chart(driver)
    wait_for_storage_import_scan_start_confirmation(driver)


def click_start_cleaning_button_and_wait_for_its_state(driver: WebDriver) -> None:
    previous_report_count = get_cleaning_reports_count(driver)
    click_start_cleaning_now(driver)
    wait_for_start_cleaning_confirmation(driver, previous_report_count)


@wt(
    parsers.parse(
        'user of {browser_id} clicks on "Start scan" button in storage import tab in Onepanel'
    )
)
def click_start_scan_button_in_storage_import_tab(
    selenium: SeleniumDrivers, browser_id: str
) -> None:
    driver = selenium[browser_id]
    click_start_scan_button_and_wait_for_its_state(driver)
    dismiss_notifies_if_present(driver)


@wt(
    parsers.parse(
        "user of {browser_id} waits until scanning is finished in storage import tab in Onepanel"
    )
)
def wait_until_scanning_is_finished_in_storage_import_tab(
    selenium: SeleniumDrivers, browser_id: str
) -> None:
    wait_for_start_scan_button_state(
        selenium[browser_id], StartScanState.READY, timeout=WAIT_BACKEND * 5
    )


@wt(
    parsers.parse(
        'user of {browser_id} starts scan using "Start scan" button and waits '
        "till finished in Onepanel"
    )
)
def run_scan_and_wait_till_finished(selenium: SeleniumDrivers, browser_id: str) -> None:
    click_on_navigation_tab_in_space(browser_id, "Storage import", selenium)
    click_start_scan_button_in_storage_import_tab(selenium, browser_id)
    wait_until_scanning_is_finished_in_storage_import_tab(selenium, browser_id)
