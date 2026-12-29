"""Meta steps for operations in data tab in Oneprovider"""

__author__ = "Michal Stanisz"
__copyright__ = "Copyright (C) 2017 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import time
from pathlib import Path

import yaml
from _pytest._py.path import LocalPath
from selenium.common.exceptions import (
    ElementNotInteractableException,
    NoSuchElementException,
    StaleElementReferenceException,
)

from tests.gui.meta_steps.oneprovider.common import navigate_to_tab_in_op_using_gui
from tests.gui.meta_steps.oneprovider.files_tree import check_file_structure_in_browser
from tests.gui.steps.common.miscellaneous import click_option_in_popup_labeled_menu
from tests.gui.steps.common.url import refresh_site
from tests.gui.steps.modals.details_modal import (
    click_copy_icon_for_browser_link_on_details_modal,
    click_on_navigation_tab_in_modal,
)
from tests.gui.steps.modals.modal import (
    assert_error_modal_with_text_appeared,
    close_modal,
    write_name_into_text_field_in_modal,
    wt_wait_for_modal_to_appear,
)
from tests.gui.steps.oneprovider.browser import (
    assert_items_absence_in_browser,
    assert_items_presence_in_browser,
    assert_num_of_files_are_displayed_in_browser,
    click_and_press_enter_on_item_in_browser,
    click_menu_for_elem_in_browser,
    click_on_breadcrumbs_menu,
    click_option_in_data_row_menu_in_browser,
    is_displayed_breadcrumbs_in_data_tab_in_op_correct,
)
from tests.gui.steps.oneprovider.data_tab import (
    assert_browser_in_tab_in_op,
    assert_nonempty_file_browser_in_files_tab_in_op,
    change_cwd_using_breadcrumbs_in_data_tab_in_op,
    check_error_in_upload_presenter,
    choose_option_from_selection_menu,
    choose_provider_in_selected_page,
    click_button_from_file_browser_menu_bar,
    click_choose_other_oneprovider_on_file_browser,
    click_file_browser_button,
    expand_size_statistics_for_providers,
    go_one_back_using_breadcrumbs_in_data_tab_in_op,
    has_downloaded_file_content,
    start_uploading_file_to_cwd_in_file_browser,
    upload_file_to_cwd_in_file_browser,
    wait_for_file_upload_to_finish,
)
from tests.gui.steps.oneprovider.file_browser import (
    assert_item_in_file_browser_is_of_mdate,
    assert_item_is_highlighted_in_file_browser,
    check_file_owner_in_file_details_modal,
    click_modal_button,
    confirm_create_new_directory,
    confirm_rename_directory,
    select_files_from_file_list_using_ctrl,
    select_first_n_files,
    wait_until_prefix_written_to_jump_input,
    write_to_jump_input,
)
from tests.gui.steps.onezone.spaces import (
    _click_on_option_in_the_sidebar,
    _click_on_option_of_space_on_left_sidebar_menu,
    click_element_on_lists_on_left_sidebar_menu,
)
from tests.gui.type_definitions import (
    Clipboard,
    TmpMemory,
    WhichBrowser,
)
from tests.gui.type_definitions import DataDirectoryContent as DirectoryContent
from tests.gui.utils import Modals
from tests.gui.utils.core.web_objects import PageObjectNotFoundError
from tests.gui.utils.generic import upload_workflow_path
from tests.gui.utils.text import ELEMENTS_SEQUENCE_PATTERN, parse_elements_sequence
from tests.type_definitions import Hosts, SeleniumDrivers
from tests.utils.bdd_utils import given, parsers, wt
from tests.utils.entities_setup.spaces import init_storage
from tests.utils.user_utils import Users
from tests.utils.utils import repeat_failed


def write_text_to_jump_input_and_wait_until_applied(
    browser_id: str,
    tmp_memory: TmpMemory,
    prefix: str,
) -> None:
    write_to_jump_input(browser_id, tmp_memory, prefix)
    wait_until_prefix_written_to_jump_input(browser_id, tmp_memory, prefix)


@wt(
    parsers.parse(
        "user of {browser_id} uses upload button from file browser "
        'menu bar to upload {option} "automation/{inner_dir}/'
        '{file_name}" to current dir'
    )
)
def upload_automation_file_to_cwd_in_file_browser(
    selenium: SeleniumDrivers, browser_id: str, file_name: str, inner_dir: str
) -> None:
    file_path = f"automation/{inner_dir}/{file_name}"
    start_uploading_file_to_cwd_in_file_browser(selenium, browser_id, file_path)
    wait_for_file_upload_to_finish(selenium, browser_id)


@wt(
    parsers.parse(
        "user of {browser_id} uses upload button from file browser "
        'menu bar to upload {option} "automation-examples/workflows/'
        '{workflow_name}/{file_name}" to current dir'
    )
)
def upload_automation_example_file_to_cwd_in_file_browser(
    selenium: SeleniumDrivers,
    browser_id: str,
    workflow_name: str,
    file_name: str,
) -> None:
    file_path = upload_workflow_path(f"{workflow_name}/{file_name}")
    start_uploading_file_to_cwd_in_file_browser(selenium, browser_id, file_path)
    wait_for_file_upload_to_finish(selenium, browser_id)


@wt(
    parsers.parse(
        'user of {browser_id} writes "{prefix}" to jump input in file browser '
        'and expects "{item_name}" to be highlighted'
    )
)
def write_to_jump_input_and_assert_highlighted_item(
    selenium: SeleniumDrivers,
    browser_id: str,
    tmp_memory: TmpMemory,
    prefix: str,
    item_name: str,
) -> None:
    write_text_to_jump_input_and_wait_until_applied(browser_id, tmp_memory, prefix)
    assert_item_is_highlighted_in_file_browser(selenium, browser_id, tmp_memory, item_name)


def _click_menu_for_elem_somewhere_in_file_browser(
    selenium: SeleniumDrivers,
    browser_id: str,
    path: str,
    space: str,
    tmp_memory: TmpMemory,
) -> None:
    item_name, _ = get_item_name_and_containing_dir_path(path)

    try:
        go_to_path_without_last_elem(selenium, browser_id, tmp_memory, path)
        browser = tmp_memory[browser_id]["file_browser"]
        browser.click_on_background()
        click_menu_for_elem_in_browser(selenium, browser_id, item_name, tmp_memory)
    except (
        KeyError,
        PageObjectNotFoundError,
        NoSuchElementException,
        StaleElementReferenceException,
    ):
        go_to_filebrowser(selenium, browser_id, tmp_memory, space)
        # TODO VFS-12315 remove sleep in acc tests
        time.sleep(0.5)
        go_to_path_without_last_elem(selenium, browser_id, tmp_memory, path)
        click_menu_for_elem_in_browser(selenium, browser_id, item_name, tmp_memory)


@wt(
    parsers.re(
        r"user of (?P<browser_id>\w+) (?P<res>.*) to rename "
        r'"(?P<path>.*)" to "(?P<new_path>.*)" in "(?P<space>.*)"'
    )
)
def rename_item(
    selenium: SeleniumDrivers,
    browser_id: str,
    path: str,
    new_path: str,
    tmp_memory: TmpMemory,
    res: str,
    space: str,
) -> None:
    option = "Rename"
    modal_header = "Rename"
    modal_name = "Rename modal"
    confirmation_option = "button"
    text = "Renaming the file failed"
    new_name = new_path.rsplit("/", maxsplit=1)[-1]

    open_modal_for_file_browser_item(
        selenium,
        browser_id,
        modal_header,
        path,
        tmp_memory,
        option,
        space,
    )
    write_name_into_text_field_in_modal(selenium, browser_id, new_name, modal_name)
    confirm_rename_directory(selenium, browser_id, confirmation_option)
    if res == "fails":
        assert_error_modal_with_text_appeared(selenium, browser_id, text)
    else:
        assert_items_presence_in_browser(selenium, browser_id, [new_name], tmp_memory)


@wt(
    parsers.re(
        r"user of (?P<browser_id>\w+) (?P<res>.*) to remove "
        r'"(?P<path>.*)" in "(?P<space>.*)"'
    )
)
def remove_item_in_op_gui(
    selenium: SeleniumDrivers,
    browser_id: str,
    path: str,
    tmp_memory: TmpMemory,
    res: str,
    space: str,
) -> None:
    option = "Delete"
    button = "Yes"
    modal = "Delete modal"
    modal_header = "Delete"
    text = "Deleting file(s) failed"

    open_modal_for_file_browser_item(
        selenium,
        browser_id,
        modal_header,
        path,
        tmp_memory,
        option,
        space,
    )
    click_modal_button(selenium, browser_id, button, modal)

    if res == "fails":
        assert_error_modal_with_text_appeared(selenium, browser_id, text)
    else:
        assert_items_absence_in_browser(selenium, browser_id, [path], tmp_memory)


def remove_dir_and_parents_in_op_gui(
    selenium: SeleniumDrivers,
    browser_id: str,
    path: str,
    tmp_memory: TmpMemory,
    res: str,
    space: str,
) -> None:
    item_name = _select_item(selenium, browser_id, tmp_memory, path)
    remove_item_in_op_gui(
        selenium,
        browser_id,
        item_name,
        tmp_memory,
        res,
        space,
    )


@wt(
    parsers.re(
        r"using web gui, (?P<browser_id>\w+) (?P<res>.*) to see item "
        rf"named (?P<subfiles>{ELEMENTS_SEQUENCE_PATTERN}) "
        r'in "(?P<path>.*)" in space'
        r'"(?P<space>.*)" in oneprovider-1'
    ),
    converters={"subfiles": parse_elements_sequence},
)
@wt(
    parsers.re(
        r"user of (?P<browser_id>\w+) (?P<res>.*) to see "
        rf"(?P<subfiles>{ELEMENTS_SEQUENCE_PATTERN}) "
        r'in "(?P<path>.*)" in "(?P<space>.*)"'
    ),
    converters={"subfiles": parse_elements_sequence},
)
def see_items_in_op_gui(
    selenium: SeleniumDrivers,
    browser_id: str,
    path: str,
    subfiles: list[str],
    tmp_memory: TmpMemory,
    res: str,
    space: str,
) -> None:
    selenium[browser_id].refresh()

    try:
        option_in_menu = "Data"
        _click_on_option_in_the_sidebar(selenium, browser_id, option_in_menu)
        option = "Files"
        _click_on_option_of_space_on_left_sidebar_menu(
            selenium, browser_id, space, option, force=False
        )
        assert_browser_in_tab_in_op(selenium, browser_id, tmp_memory, "file browser")
    except NoSuchElementException:
        go_to_filebrowser(selenium, browser_id, tmp_memory, space)

    if path:
        for item in path.split("/"):
            click_and_press_enter_on_item_in_browser(
                selenium, browser_id, item, tmp_memory, "file browser"
            )

    if res == "fails":
        assert_items_absence_in_browser(selenium, browser_id, subfiles, tmp_memory)
    else:
        assert_items_presence_in_browser(selenium, browser_id, subfiles, tmp_memory)


@wt(
    parsers.re(
        r"user of (?P<browser_id>\w+) (?P<res>.*) to create "
        r'(?P<item_type>directory) "(?P<name>[\w._-]+)" '
        r'(in "(?P<path>.*)" )?in "(?P<space>.*)"'
    )
)
def create_item_in_op_gui(
    selenium: SeleniumDrivers,
    browser_id: str,
    path: str,
    item_type: str,
    name: str,
    tmp_memory: TmpMemory,
    res: str,
    space: str,
) -> None:
    # change None to empty string if path not given
    path = path.lstrip("/") if path else ""
    button = f"New {item_type}"
    modal_header = f"Create new {item_type}:"
    modal_name = "Create dir"
    text = "Creating directory failed"
    option = "enter"

    def _open_menu_for_item_in_file_browser() -> None:
        if path:
            go_to_path(selenium, browser_id, tmp_memory, path, WhichBrowser.FILE_BROWSER.value)
        click_button_from_file_browser_menu_bar(browser_id, button, tmp_memory)

    try:
        _open_menu_for_item_in_file_browser()
    except (ElementNotInteractableException, KeyError, NoSuchElementException):
        go_to_filebrowser(selenium, browser_id, tmp_memory, space)
        _open_menu_for_item_in_file_browser()

    wt_wait_for_modal_to_appear(selenium, browser_id, modal_header, tmp_memory)
    write_name_into_text_field_in_modal(selenium, browser_id, name, modal_name)
    confirm_create_new_directory(selenium, browser_id, option)
    if res == "fails":
        assert_error_modal_with_text_appeared(selenium, browser_id, text)
    else:
        assert_items_presence_in_browser(selenium, browser_id, [name], tmp_memory)


@wt(parsers.parse('user of {browser_id} creates dir "{dir_name}" in current dir'))
def create_dir_in_current_dir(
    selenium: SeleniumDrivers,
    browser_id: str,
    tmp_memory: TmpMemory,
    dir_name: str,
) -> None:
    button = "New directory"
    modal_header = "Create new directory:"
    modal_name = "Create dir"
    option = "enter"

    click_button_from_file_browser_menu_bar(browser_id, button, tmp_memory)
    wt_wait_for_modal_to_appear(selenium, browser_id, modal_header, tmp_memory)
    write_name_into_text_field_in_modal(selenium, browser_id, dir_name, modal_name)
    confirm_create_new_directory(selenium, browser_id, option)
    # clicking on the background of browser in order to deselect
    # already created directory
    browser = tmp_memory[browser_id]["file_browser"]
    browser.click_on_background()


@wt(
    parsers.re(
        r"user of (?P<browser_id>\w+) sees that each file in "
        r'"(?P<directory>.*)" directory has following '
        r"metadata:\n(?P<config>(.|\s)*)"
    )
)
def check_metadata_for_file_in_directory(
    selenium: SeleniumDrivers,
    browser_id: str,
    directory: str,
    config: str,
    tmp_memory: TmpMemory,
) -> None:
    which_browser = "file_browser"
    metadata = yaml.load(config, yaml.Loader)

    click_and_press_enter_on_item_in_browser(
        selenium, browser_id, directory, tmp_memory, which_browser
    )
    assert_browser_in_tab_in_op(selenium, browser_id, tmp_memory, which_browser)
    browser = tmp_memory[browser_id][which_browser]
    for item in browser.data:
        item.click_on_status_tag("Metadata")
        time.sleep(1)
        modal = Modals(selenium[browser_id]).details_modal
        entries = [entry.key for entry in modal.metadata.xattrs.entries]
        error_message = (
            f"Number of expected metadata entries ({len(metadata)}) does"
            " not equal number of actual metadata entries "
            f"({len(entries)}) for {item.name} in {directory}"
        )
        assert len(entries) == len(metadata), error_message
        for expected in metadata:
            error_message2 = (
                f"{expected} metadata key is not in metadata for {item.name} in {directory}"
            )
            assert expected in entries, error_message2
        modal.x.click()


def go_to_and_assert_browser(
    selenium: SeleniumDrivers,
    browser_id: str,
    space_name: str,
    option_in_space: str,
    tmp_memory: TmpMemory,
    item_browser: str = "file browser",
) -> None:
    option = "Data"
    element = "spaces"
    _click_on_option_in_the_sidebar(selenium, browser_id, option)
    click_element_on_lists_on_left_sidebar_menu(selenium, browser_id, element, space_name)
    _click_on_option_of_space_on_left_sidebar_menu(
        selenium, browser_id, space_name, option_in_space, force=False
    )
    assert_browser_in_tab_in_op(
        selenium,
        browser_id,
        tmp_memory,
        item_browser=item_browser,
    )


def assert_space_content_in_op_gui(
    config: str,
    selenium: SeleniumDrivers,
    user: str,
    tmp_memory: TmpMemory,
    tmpdir: LocalPath,
    space_name: str,
    which_browser: str = "file browser",
) -> None:
    try:
        assert_browser_in_tab_in_op(selenium, user, tmp_memory, item_browser=which_browser)
    except (KeyError, NoSuchElementException):
        option_in_space = "Files" if which_browser == "file browser" else "Datasets, Archives"
        go_to_and_assert_browser(
            selenium,
            user,
            space_name,
            option_in_space,
            tmp_memory,
            item_browser=which_browser,
        )

    check_file_structure_in_browser(
        user,
        config,
        selenium,
        tmp_memory,
        tmpdir,
        which_browser=which_browser,
    )


def see_num_of_items_in_path_in_op_gui(
    selenium: SeleniumDrivers,
    user: str,
    tmp_memory: TmpMemory,
    path: str,
    num: int,
    provider: str,
    hosts: Hosts,
) -> None:
    tab_name = "data"

    try:
        assert_browser_in_tab_in_op(selenium, user, tmp_memory, "file browser")
    except KeyError:
        navigate_to_tab_in_op_using_gui(selenium, user, provider, tab_name, hosts)
        _select_item(selenium, user, tmp_memory, path)
        refresh_site(selenium, [user])
        assert_browser_in_tab_in_op(selenium, user, tmp_memory, "file browser")
    assert_num_of_files_are_displayed_in_browser(user, num, tmp_memory)


def assert_file_content_in_op_gui(
    text: str,
    path: str,
    space: str,
    selenium: SeleniumDrivers,
    user: str,
    tmp_memory: TmpMemory,
    tmpdir: LocalPath,
) -> None:
    cwd = "space root"
    last_elem = path.rsplit("/", maxsplit=1)[-1]
    try:
        assert_browser_in_tab_in_op(selenium, user, tmp_memory, "file browser")
        go_to_path_without_last_elem(selenium, user, tmp_memory, path)
    except (KeyError, NoSuchElementException):
        go_to_filebrowser(selenium, user, tmp_memory, space)
        go_to_path_without_last_elem(selenium, user, tmp_memory, path)
    _ = _select_item(selenium, user, tmp_memory, last_elem)
    click_and_press_enter_on_item_in_browser(selenium, user, last_elem, tmp_memory, "file browser")
    has_downloaded_file_content(user, last_elem, text, tmpdir)
    change_cwd_using_breadcrumbs_in_data_tab_in_op(selenium, user, cwd)


@given(
    parsers.re(
        r"directory structure created by (?P<user>\w+) "
        r'in "(?P<space>.*)" space on (?P<host>.*) as follows:\n(?P<config>(.|\s)*)'
    )
)
def g_create_directory_structure(
    user: str,
    config: str,
    space: str,
    host: str,
    users: Users,
    hosts: Hosts,
) -> None:
    owner = users[user]
    items = yaml.load(config, yaml.Loader)
    provider_hostname = hosts[host]["hostname"]

    init_storage(owner, space, hosts, provider_hostname, users, items)


def create_directory_structure_in_op_gui(
    selenium: SeleniumDrivers,
    user: str,
    config: str,
    space: str,
    tmp_memory: TmpMemory,
) -> None:
    items = yaml.load(config, yaml.Loader)
    cwd = ""

    _create_content(
        selenium,
        user,
        items,
        cwd,
        space,
        tmp_memory,
    )


def _create_item(
    selenium: SeleniumDrivers,
    browser_id: str,
    name: str,
    content: DirectoryContent,
    cwd: str,
    space: str,
    tmp_memory: TmpMemory,
) -> None:
    path = "space root"
    item_type = "directory" if name.startswith("dir") else "file"
    if item_type == "directory":
        create_item_in_op_gui(
            selenium,
            browser_id,
            cwd,
            item_type,
            name,
            tmp_memory,
            "succeeds",
            space,
        )
    else:
        upload_file_to_op_gui(
            cwd,
            selenium,
            browser_id,
            space,
            "succeeds",
            name,
            tmp_memory,
        )
    change_cwd_using_breadcrumbs_in_data_tab_in_op(selenium, browser_id, path)
    if not content:
        return
    cwd += "/" + name
    _create_content(
        selenium,
        browser_id,
        content,
        cwd,
        space,
        tmp_memory,
    )


def _create_content(
    selenium: SeleniumDrivers,
    browser_id: str,
    content: DirectoryContent,
    cwd: str,
    space: str,
    tmp_memory: TmpMemory,
) -> None:
    for item in content:
        if isinstance(item, dict):
            [(name, nested_content)] = item.items()
        else:
            name = item
            nested_content = []
        _create_item(
            selenium,
            browser_id,
            name,
            nested_content,
            cwd,
            space,
            tmp_memory,
        )


@wt(
    parsers.re(
        r'user of (?P<browser_id>.*) uploads "(?P<path>.*)" to the '
        r'root directory of "(?P<space>.*)"'
    )
)
@wt(
    parsers.re(
        r'user of (?P<browser_id>.*) uploads "(?P<path>.*)" to the '
        r'root directory of "(?P<space>.*)" using (?P<provider>.*) GUI'
    )
)
def successfully_upload_file_to_op_gui(
    path: str,
    selenium: SeleniumDrivers,
    browser_id: str,
    space: str,
    tmp_memory: TmpMemory,
) -> None:
    go_to_filebrowser(selenium, browser_id, tmp_memory, space)
    upload_file_to_cwd_in_file_browser(selenium, browser_id, path)
    assert_items_presence_in_browser(selenium, browser_id, [path], tmp_memory)


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*) (?P<res>.*) to upload "
        r'"(?P<filename>.*)" to "(?P<path>.*)" in "(?P<space>.*)"'
    )
)
def upload_file_to_op_gui(
    path: str,
    selenium: SeleniumDrivers,
    browser_id: str,
    space: str,
    res: str,
    filename: str,
    tmp_memory: TmpMemory,
) -> None:
    try:
        assert_browser_in_tab_in_op(selenium, browser_id, tmp_memory, "file browser")
        go_to_path(selenium, browser_id, tmp_memory, path, WhichBrowser.FILE_BROWSER.value)
    except (KeyError, NoSuchElementException):
        go_to_filebrowser(selenium, browser_id, tmp_memory, space)
        go_to_path(selenium, browser_id, tmp_memory, path, WhichBrowser.FILE_BROWSER.value)
    if res == "succeeds":
        upload_file_to_cwd_in_file_browser(selenium, browser_id, filename)
        assert_items_presence_in_browser(selenium, browser_id, [filename], tmp_memory)
    else:
        start_uploading_file_to_cwd_in_file_browser(selenium, browser_id, filename)
        check_error_in_upload_presenter(selenium, browser_id)


def assert_mtime_not_earlier_than_op_gui(
    path: str,
    mtime: str,
    browser_id: str,
    tmp_memory: TmpMemory,
    selenium: SeleniumDrivers,
) -> None:
    assert_nonempty_file_browser_in_files_tab_in_op(
        selenium,
        browser_id,
        tmp_memory,
        item_browser="file browser",
    )
    item_name = _select_item(selenium, browser_id, tmp_memory, path)
    assert_item_in_file_browser_is_of_mdate(browser_id, item_name, float(mtime), tmp_memory)


def _select_item(
    selenium: SeleniumDrivers, browser_id: str, tmp_memory: TmpMemory, path: str
) -> str:
    item_name, path_list = get_item_name_and_containing_dir_path(path)
    go_to_path_without_last_elem(selenium, browser_id, tmp_memory, "/".join(path_list))
    select_files_from_file_list_using_ctrl(browser_id, [item_name], tmp_memory)
    return item_name


@wt(
    parsers.re(
        r'(using web GUI, )?user of (?P<browser_id>.*) goes to "(?P<path>.*)" in'
        r" (?P<which_browser>.*)"
    )
)
def go_to_path_(
    selenium: SeleniumDrivers,
    browser_id: str,
    tmp_memory: TmpMemory,
    path: str,
    which_browser: str,
) -> None:
    go_to_path(
        selenium,
        browser_id,
        tmp_memory,
        path,
        which_browser=which_browser,
    )


def go_to_path(
    selenium: SeleniumDrivers,
    browser_id: str,
    tmp_memory: TmpMemory,
    path: str,
    which_browser: str,
) -> None:
    if path == ".":
        return
    if "/" in path:
        item_name, path_list = get_item_name_and_containing_dir_path(path)
        path_list.append(item_name)
    else:
        path_list = [path]
    for directory in path_list:
        # go back
        if directory == "..":
            go_one_back_using_breadcrumbs_in_data_tab_in_op(selenium, browser_id, which_browser)
        elif directory != "":
            click_and_press_enter_on_item_in_browser(
                selenium,
                browser_id,
                directory,
                tmp_memory,
                which_browser,
            )


def go_to_path_without_last_elem(
    selenium: SeleniumDrivers,
    browser_id: str,
    tmp_memory: TmpMemory,
    path: str,
    item_browser: str = "file browser",
) -> None:
    if "/" in path:
        _, path_list = get_item_name_and_containing_dir_path(path)

        for directory in path_list:
            click_and_press_enter_on_item_in_browser(
                selenium,
                browser_id,
                directory,
                tmp_memory,
                item_browser,
            )


def get_item_name_and_containing_dir_path(path: str) -> tuple[str, list[str]]:
    path_list = path.strip('"').split("/")
    item_name = path_list.pop()
    return item_name, path_list


@wt(
    parsers.re(
        r"(using web GUI, )?user of (?P<browser_id>.*) opens file browser for"
        r' "(?P<space>.*)" space'
    )
)
def go_to_filebrowser(
    selenium: SeleniumDrivers, browser_id: str, tmp_memory: TmpMemory, space: str
) -> None:
    option_in_menu = "Data"
    option_in_space_submenu = "Files"

    _click_on_option_in_the_sidebar(selenium, browser_id, option_in_menu)
    _click_on_option_of_space_on_left_sidebar_menu(
        selenium,
        browser_id,
        space,
        option_in_space_submenu,
        force=False,
    )
    assert_browser_in_tab_in_op(selenium, browser_id, tmp_memory, "file browser")


def open_modal_for_file_browser_item(
    selenium: SeleniumDrivers,
    browser_id: str,
    modal_name: str,
    path: str,
    tmp_memory: TmpMemory,
    option: str,
    space: str,
) -> None:
    _click_menu_for_elem_somewhere_in_file_browser(selenium, browser_id, path, space, tmp_memory)
    click_option_in_data_row_menu_in_browser(selenium, browser_id, option)
    wt_wait_for_modal_to_appear(selenium, browser_id, modal_name, tmp_memory)


@wt(parsers.parse('user of {browser_id} sees that "{owner}" is owner of "{file_name}"'))
@repeat_failed(attempts=5, interval=1)
def check_file_owner(
    selenium: SeleniumDrivers,
    browser_id: str,
    owner: str,
    file_name: str,
    tmp_memory: TmpMemory,
) -> None:
    option = "Information"
    modal_name = "File details"
    click_menu_for_elem_in_browser(selenium, browser_id, file_name, tmp_memory)
    click_option_in_data_row_menu_in_browser(selenium, browser_id, option)
    wt_wait_for_modal_to_appear(selenium, browser_id, modal_name, tmp_memory)
    try:
        check_file_owner_in_file_details_modal(selenium, browser_id, owner)
    except AssertionError:
        refresh_site(selenium, [browser_id])
        assert_browser_in_tab_in_op(selenium, browser_id, tmp_memory, WhichBrowser.FILE_BROWSER)
        raise
    close_modal(selenium, browser_id, modal_name)


@wt(
    parsers.parse(
        'user of {browser_id} creates hardlink of "{file_name}" '
        'file in space "{space}" in file browser'
    )
)
def create_hardlinks_of_file(
    selenium: SeleniumDrivers,
    browser_id: str,
    file_name: str,
    space: str,
    tmp_memory: TmpMemory,
) -> None:

    # This function works only with the files in main space.
    # If a user is already in a different place, before creating hardlink
    # it will always go there (flag go_to_file_browser will be set to True).
    # Additionally, every hardlink created will also be placed in the main space.

    option = "Create hard link"
    button = "Place hard link"

    _create_link_in_file_browser(
        selenium,
        browser_id,
        file_name,
        space,
        tmp_memory,
        option,
        button,
    )


@wt(
    parsers.parse(
        'user of {browser_id} creates symlink of "{file_name}" '
        'file in space "{space}" in file browser'
    )
)
def create_symlinks_of_file(
    selenium: SeleniumDrivers,
    browser_id: str,
    file_name: str,
    space: str,
    tmp_memory: TmpMemory,
) -> None:

    # Note: this function works similarly to the function above

    option = "Create symbolic link"
    button = "place symbolic link"

    _create_link_in_file_browser(
        selenium,
        browser_id,
        file_name,
        space,
        tmp_memory,
        option,
        button,
    )


@wt(
    parsers.parse(
        'user of {browser_id} creates symbolic link of "{file_name}" '
        'placed in "{path}" directory on {which_browser} in "{space}"'
    )
)
def create_symlinks_of_file_with_path(
    selenium: SeleniumDrivers,
    browser_id: str,
    file_name: str,
    space: str,
    tmp_memory: TmpMemory,
    path: str,
) -> None:
    # Note: this function works similarly to the function below

    option = "Create symbolic link"
    button = "Place symbolic link"

    _create_link_in_file_browser(
        selenium,
        browser_id,
        file_name,
        space,
        tmp_memory,
        option,
        button,
        path=path,
        go_to_file_browser=False,
    )


@wt(
    parsers.re(
        r"user of (?P<browser_id>.+?) creates (?P<link_type>symbolic|hard) links of"
        r' files in space "(?P<space>.+?)" according to the following'
        r" table:\n(?P<config>(.|\s)*)",
    )
)
def create_symlinks_of_files_with_rename(
    selenium: SeleniumDrivers,
    browser_id: str,
    link_type: str,
    config: str,
    space: str,
    tmp_memory: TmpMemory,
) -> None:
    """
    Symbolic links configuration format:
      - name: Name of the symbolic link to create
        source: Absolute path to the existing file or directory the symlink points to
        location: Absolute path to directory where the symbolic link should be created

    Example:
      - name: symlink-example
        source: dir-a/file1
        location: dir-b

    Result:
    dir-b/symlink-example -> dir-a/file1
    """

    config_yaml = yaml.load(config, yaml.Loader)

    for symlink_info in config_yaml:
        file_path, symlink_path, new_name = (
            Path(symlink_info["source"]),
            Path(symlink_info["location"]),
            symlink_info["name"],
        )

        # for each iteration start from the main space in file browser,
        # because all paths are absolute
        change_cwd_using_breadcrumbs_in_data_tab_in_op(
            selenium, browser_id, space, WhichBrowser.FILE_BROWSER.value
        )

        file_parent_path = str(file_path.parent)
        file_name = file_path.name

        go_to_path(
            selenium,
            browser_id,
            tmp_memory,
            file_parent_path,
            WhichBrowser.FILE_BROWSER.value,
        )

        relative_path = str(symlink_path.relative_to(file_parent_path, walk_up=True))

        option = f"Create {link_type} link"
        button = f"Place {link_type} link"

        _create_link_in_file_browser(
            selenium,
            browser_id,
            file_name,
            space,
            tmp_memory,
            option,
            button,
            path=relative_path,
            go_to_file_browser=False,
            new_name=new_name,
        )


@wt(
    parsers.parse(
        'user of {browser_id} creates hard link of "{file_name}" '
        'placed in "{path}" directory on {which_browser} in "{space}"'
    )
)
def create_hardlinks_of_file_with_path(
    selenium: SeleniumDrivers,
    browser_id: str,
    file_name: str,
    space: str,
    tmp_memory: TmpMemory,
    path: str,
) -> None:
    # This function creates a hardlink from a file in a currently opened directory
    # and pastes it in a given relative path

    option = "Create hard link"
    button = "Place hard link"

    _create_link_in_file_browser(
        selenium,
        browser_id,
        file_name,
        space,
        tmp_memory,
        option,
        button,
        path=path,
        go_to_file_browser=False,
    )


def _create_link_in_file_browser(
    selenium: SeleniumDrivers,
    browser_id: str,
    file_name: str,
    space: str,
    tmp_memory: TmpMemory,
    option: str,
    button: str,
    path: str | None = None,
    go_to_file_browser: bool = True,
    new_name: str | None = None,
) -> None:
    if go_to_file_browser:
        go_to_filebrowser(selenium, browser_id, tmp_memory, space)
    _click_menu_for_elem_somewhere_in_file_browser(
        selenium,
        browser_id,
        file_name,
        space,
        tmp_memory,
    )
    # TODO VFS-12315 remove sleep in acc tests
    time.sleep(0.5)
    click_option_in_data_row_menu_in_browser(selenium, browser_id, option)
    browser = WhichBrowser.FILE_BROWSER

    if path:
        go_to_path(selenium, browser_id, tmp_memory, path, browser.value)
    click_file_browser_button(browser_id, button, browser, tmp_memory)

    if new_name:
        rename_item(selenium, browser_id, file_name, new_name, tmp_memory, "succeeds", space)


@wt(
    parsers.parse(
        "user of {browser_id} creates hardlink of file located in"
        ' "{source_path}" path and places it in "{path_to_place}" path in "{space}"'
    )
)
def create_hardlink_of_file_located_outside_current_location_and_place_it_in_path(
    selenium: SeleniumDrivers,
    browser_id: str,
    space: str,
    tmp_memory: TmpMemory,
    source_path: str,
    path_to_place: str,
) -> None:

    # Both source_path and path_to_place should be absolute,
    # without the space name, and start with slash

    go_to_filebrowser(selenium, browser_id, tmp_memory, space)

    source_parent_path = "/".join(source_path.split("/")[:-1])

    if len(source_parent_path) > 0:
        go_to_path(
            selenium,
            browser_id,
            tmp_memory,
            source_path,
            WhichBrowser.FILE_BROWSER.value,
        )
    else:
        source_parent_path = "/"

    relative_path = str(Path(path_to_place).relative_to(source_parent_path, walk_up=True))

    option = "Create hard link"
    button = "Place hard link"

    file_name = source_path.rsplit("/", maxsplit=1)[-1]

    _create_link_in_file_browser(
        selenium,
        browser_id,
        file_name,
        space,
        tmp_memory,
        option,
        button,
        relative_path if relative_path != "." else None,
        False,
    )


@wt(
    parsers.re(
        r'using web GUI, (?P<user>\w+) copies "(?P<name>.*)" ID to'
        r' clipboard from "(?P<modal>.*)" modal in space '
        r'"(?P<space>\w+)" in (?P<host>.*)'
    )
)
def copy_object_id_to_tmp_memory(
    tmp_memory: TmpMemory,
    selenium: SeleniumDrivers,
    user: str,
    name: str,
    space: str,
    modal: str,
) -> None:
    option = "Information"
    button = "File ID"
    if modal == "Directory Details":
        modal = "File details"
    _click_menu_for_elem_somewhere_in_file_browser(selenium, user, name, space, tmp_memory)
    click_option_in_data_row_menu_in_browser(selenium, user, option)
    click_modal_button(selenium, user, button, modal)
    close_modal(selenium, user, modal)


# TODO: VFS-8740 Function just for the needs of scenario "User downloads
#  files from shared directory on single share view in full Onezone
#  interface" working properly
@wt(
    parsers.parse(
        'user of {browser_id} downloads item "{item_name}" in {which_browser} by '
        "clicking and pressing enter and then sees that "
        'content of downloaded file is equal to: "{content}"'
    )
)
def click_and_press_enter_with_content_check(
    selenium: SeleniumDrivers,
    browser_id: str,
    item_name: str,
    content: str,
    tmpdir: LocalPath,
    tmp_memory: TmpMemory,
    which_browser: str,
) -> None:
    click_and_press_enter_on_item_in_browser(
        selenium, browser_id, item_name, tmp_memory, which_browser
    )
    has_downloaded_file_content(browser_id, item_name, content, tmpdir)


def get_file_id_from_details_modal(
    selenium: SeleniumDrivers,
    browser_id: str,
    space_name: str,
    tmp_memory: TmpMemory,
    file_name: str,
    clipboard: Clipboard,
    displays: dict[str, str],
) -> str:
    option_in_space = "Files"
    option_in_menu = "Information"

    _click_on_option_of_space_on_left_sidebar_menu(
        selenium, browser_id, space_name, option_in_space, force=False
    )
    assert_browser_in_tab_in_op(selenium, browser_id, tmp_memory, "file browser")
    if "/" in file_name:
        go_to_path_without_last_elem(selenium, browser_id, tmp_memory, file_name)
        file_name = file_name.rsplit("/", maxsplit=1)[-1]

    modal_name = "Directory details" if "dir" in file_name else "File details"
    click_menu_for_elem_in_browser(selenium, browser_id, file_name, tmp_memory)
    click_option_in_data_row_menu_in_browser(selenium, browser_id, option_in_menu)
    wt_wait_for_modal_to_appear(selenium, browser_id, modal_name, tmp_memory)
    click_modal_button(selenium, browser_id, "file_id", modal_name)
    click_modal_button(selenium, browser_id, "x", modal_name)

    return clipboard.paste(display=displays[browser_id])


@wt(
    parsers.parse(
        "user of {browser_id} opens size statistics per provider view"
        ' using breadcrumbs menu in "{space}"'
    )
)
def go_to_size_statistics_per_provider_by_breadcrumbs(
    selenium: SeleniumDrivers, browser_id: str, tmp_memory: TmpMemory, space: str
) -> None:
    browser = "file browser"
    path = space
    assert_browser_in_tab_in_op(selenium, browser_id, tmp_memory, item_browser=browser)
    is_displayed_breadcrumbs_in_data_tab_in_op_correct(
        selenium, browser_id, path, which_browser=browser
    )
    click_on_breadcrumbs_menu(selenium, browser_id, browser)
    click_option_in_popup_labeled_menu(selenium, browser_id, "Information")
    click_on_navigation_tab_in_modal(selenium, browser_id, "Size stats", "Directory Details")
    expand_size_statistics_for_providers(selenium, browser_id)


def delete_first_n_files(
    browser_id: str,
    num_files_to_delete: int,
    tmp_memory: TmpMemory,
    selenium: SeleniumDrivers,
) -> None:
    option_to_select = "Delete"
    modal = "Delete modal"
    modal_option = "Yes"
    select_first_n_files(browser_id, str(num_files_to_delete), tmp_memory)
    if num_files_to_delete > 1:
        choose_option_from_selection_menu(browser_id, selenium, option_to_select, tmp_memory)
    else:
        click_menu_for_elem_in_browser(selenium, browser_id, 0, tmp_memory)
        click_option_in_data_row_menu_in_browser(selenium, browser_id, option_to_select)
    click_modal_button(selenium, browser_id, modal_option, modal)


@wt(
    parsers.parse(
        "user of {browser_id} deletes first {num_files_to_delete} files from current directory"
    )
)
def delete_first_n_files_with_fixed_step(
    browser_id: str,
    num_files_to_delete: str,
    tmp_memory: TmpMemory,
    selenium: SeleniumDrivers,
) -> None:
    files_number = int(num_files_to_delete)
    deleted_files = 0
    fixed_step = 5
    while deleted_files + fixed_step <= files_number:
        delete_first_n_files(browser_id, fixed_step, tmp_memory, selenium)
        deleted_files += fixed_step
    num_remaining_files_to_delete = files_number - deleted_files
    if num_remaining_files_to_delete > 0:
        delete_first_n_files(
            browser_id,
            num_remaining_files_to_delete,
            tmp_memory,
            selenium,
        )
        deleted_files += num_remaining_files_to_delete
    error_message = f"deleted {deleted_files} files instead of {num_files_to_delete}"
    assert deleted_files == files_number, error_message


@wt(
    parsers.re(
        r'user of (?P<browser_id>.*) copies "(?P<link_type>Show|Download)" browser link'
        r' of "(?P<path>.*)" item to'
        r' clipboard in "(?P<space>.*)" space'
    )
)
def copy_show_or_download_link_from_file_details_modal(
    browser_id: str,
    link_type: str,
    path: str,
    space: str,
    selenium: SeleniumDrivers,
    tmp_memory: TmpMemory,
) -> None:
    option = "Information"
    modal = "File details"
    _click_menu_for_elem_somewhere_in_file_browser(selenium, browser_id, path, space, tmp_memory)
    click_option_in_data_row_menu_in_browser(selenium, browser_id, option)
    click_copy_icon_for_browser_link_on_details_modal(selenium[browser_id], link_type)
    close_modal(selenium, browser_id, modal)


@wt(parsers.parse('user of {browser_id} changes provider to "{provider}" on file browser page'))
def change_provider_in_file_browser(
    selenium: SeleniumDrivers, browser_id: str, provider: str, hosts: Hosts
) -> None:
    click_choose_other_oneprovider_on_file_browser(selenium, browser_id)
    choose_provider_in_selected_page(selenium, browser_id, provider, hosts)
