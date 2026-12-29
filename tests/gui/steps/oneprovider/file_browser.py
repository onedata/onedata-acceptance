"""This module contains gherkin steps to run acceptance tests featuring
file browser in oneprovider web GUI.
"""

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2017 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import tarfile
import time
from collections.abc import Mapping
from datetime import datetime
from typing import Protocol

import yaml
from _pytest._py.path import LocalPath
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

from tests.gui.constants import WAIT_BACKEND, WAIT_FRONTEND
from tests.gui.steps.common.common import assert_n_items_in_items_list
from tests.gui.steps.common.miscellaneous import press_enter_on_active_element
from tests.gui.steps.common.url import refresh_site
from tests.gui.steps.modals.details_modal import (
    assert_tab_in_modal,
)
from tests.gui.steps.modals.modal import click_modal_button
from tests.gui.steps.oneprovider.data_tab import assert_browser_in_tab_in_op
from tests.gui.type_definitions import Clipboard, TarTree, TmpMemory, WhichBrowser
from tests.gui.utils import Modals, OPLoggedIn
from tests.gui.utils import PublicShareView as public_share
from tests.gui.utils.enums import ListElement
from tests.gui.utils.generic import transform
from tests.gui.utils.oneprovider.browser import Browser
from tests.gui.utils.oneprovider.browser_row import BrowserRow
from tests.gui.utils.oneprovider.file_browser import FileSelector
from tests.gui.utils.text import ELEMENTS_SEQUENCE_PATTERN, parse_elements_sequence
from tests.type_definitions import Hosts, SeleniumDrivers
from tests.utils.bdd_utils import parsers, wt
from tests.utils.utils import repeat_failed


class BrowserRows(Protocol):
    def __getitem__(self, name: str) -> BrowserRow: ...


class SelectableBrowser(Protocol):
    data: BrowserRows
    files: BrowserRows


@wt(parsers.parse('user of {browser_id} sees "{msg}" instead of {which_browser}'))
@repeat_failed(timeout=WAIT_BACKEND)
def assert_msg_instead_of_browser(
    browser_id: str, msg: str, tmp_memory: TmpMemory, which_browser: str
) -> None:
    browser = tmp_memory[browser_id][transform(which_browser)]
    displayed_msg = browser.browser_msg_header
    start = time.time()
    while displayed_msg != msg:
        time.sleep(1)
        displayed_msg = browser.browser_msg_header
        if time.time() > start + WAIT_BACKEND:
            assert displayed_msg == msg, f"displayed {displayed_msg} does not match expected {msg}"


@wt(
    parsers.parse(
        'user of {browser_id} clicks on {status_type} status tag for "{item_name}" in file browser'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def click_on_status_tag_for_file_in_file_browser(
    browser_id: str, status_type: str, item_name: str, tmp_memory: TmpMemory
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    browser.data[item_name].click_on_status_tag(transform(status_type))


@wt(
    parsers.parse(
        "user of {browser_id} sees only items named "
        "{item_list:ElementsSequence} in {which_browser}",
        extra_types={"ElementsSequence": parse_elements_sequence},
    ),
)
@repeat_failed(timeout=WAIT_BACKEND)
def assert_only_given_items_in_file_browser(
    browser_id: str, item_list: list[str], tmp_memory: TmpMemory, which_browser: str
) -> None:
    file_browser = tmp_memory[browser_id][transform(which_browser)]
    files = {f.name for f in file_browser.data}
    assert len(files) == len(item_list), "numbers of items are not equal"
    for item_name in item_list:
        assert item_name in files, f'not found "{item_name}" in file browser'


@wt(
    parsers.re(
        r"user of (?P<browser_id>.+?) sees items? named "
        rf"(?P<item_list>{ELEMENTS_SEQUENCE_PATTERN}) in file browser in given order"
    ),
    converters={
        "item_list": parse_elements_sequence,
    },
)
@repeat_failed(timeout=WAIT_BACKEND)
def assert_presence_in_file_browser_with_order(
    browser_id: str, item_list: list[str], tmp_memory: TmpMemory
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    items = iter(item_list)
    curr_item = next(items)
    for item in browser.data:
        if item.name == curr_item:
            try:
                curr_item = next(items)
            except StopIteration:
                return

    raise AssertionError(
        f"item(s) not in browser or not in specified order {item_list} starting from {curr_item}"
    )


@wt(
    parsers.parse(
        "user of {browser_id} sees that modification date of item "
        'named "{item_name}" is not earlier than {err_time:d} '
        "seconds ago in file browser"
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_item_in_file_browser_is_of_mdate(
    browser_id: str, item_name: str, err_time: float, tmp_memory: TmpMemory
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    date_fmt = "%d %b %Y %H:%M:%S"
    # %b - abbreviated month name
    item_date = datetime.strptime(browser.data[item_name].modified, date_fmt)
    expected_date = datetime.fromtimestamp(time.time())
    error_message = "displayed mod time {} for {} does not match expected {}"
    assert abs(expected_date - item_date).seconds < err_time, error_message.format(
        item_date, item_name, expected_date
    )


@wt(
    parsers.parse(
        'user of {browser_id} sees that displayed size in data row of "{item_name}" is "{size}"'
    )
)
@wt(
    parsers.parse(
        'user of {browser_id} sees that item named "{item_name}" is of {size} size in file browser'
    )
)
@repeat_failed(timeout=WAIT_BACKEND)
def assert_item_in_file_browser_is_of_size(
    browser_id: str, item_name: str, size: str, tmp_memory: TmpMemory
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    item_size = browser.data[item_name].size
    error_message = "displayed size {} for {} does not match expected {}"
    assert size == item_size, error_message.format(item_size, item_name, size)


@wt(
    parsers.parse(
        'user of {browser_id} waits for displayed size in data row of "{item_name}" to be "{size}"'
    )
)
@repeat_failed(timeout=WAIT_BACKEND * 6)
def wait_for_size_to_be_displayed_in_data_row(
    selenium: SeleniumDrivers,
    browser_id: str,
    tmp_memory: TmpMemory,
    item_name: str,
    size: str,
) -> None:
    # refresh site after enabling size statistics to see displayed size
    # in data row
    refresh_site(selenium, [browser_id])
    assert_browser_in_tab_in_op(selenium, browser_id, tmp_memory, "file_browser")
    browser = tmp_memory[browser_id]["file_browser"]
    displayed_size = browser.data[item_name].size
    assert displayed_size == size, (
        f"Displayed {item_name} size is {displayed_size}, but expected is {size}"
    )


@wt(
    parsers.parse(
        "user of {browser_id} scrolls to the bottom of file browser "
        'with "{expected_last_file}" as the expected last file'
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def scroll_to_bottom_of_file_browser(
    browser_id: str,
    expected_last_file: str,
    tmp_memory: TmpMemory,
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    browser.scroll_to_last_file_on_files_list(expected_last_file=expected_last_file)


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*?) sees that item named "
        r'"(?P<item_name>.*?)" is ('
        r"?P<item_attr>file|directory|symbolic link|"
        r"directory symbolic link|malformed symbolic link) "
        r"in (?P<which_browser>.*?)"
    )
)
@repeat_failed(timeout=WAIT_BACKEND)
def assert_item_in_file_browser_is_of_type(
    browser_id: str,
    item_name: str,
    item_attr: str,
    tmp_memory: TmpMemory,
    which_browser: str,
) -> None:
    browser = tmp_memory[browser_id][transform(which_browser)]
    action = getattr(browser.data[item_name], f"is_{transform(item_attr)}")
    assert action(), f'"{item_name}" is not {item_attr}, while it should'


@wt(parsers.parse('user of {browser_id} clicks once on item named "{item_name}" in file browser'))
@repeat_failed(timeout=WAIT_BACKEND)
def click_on_item_in_file_browser(browser_id: str, item_name: str, tmp_memory: TmpMemory) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    browser.data[item_name].clickable_field.click()


@wt(
    parsers.re(
        r"user of (?P<browser_id>.+?) selects"
        rf" (?P<item_list>{ELEMENTS_SEQUENCE_PATTERN}) "
        r"items? from file browser with pressed shift"
    ),
    converters={"item_list": parse_elements_sequence},
)
def select_files_from_file_list_using_shift(
    browser_id: str, item_list: list[str], tmp_memory: TmpMemory
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    with browser.select_files() as selector:
        selector.shift_down()
        _select_files(browser, selector, item_list)
    with browser.select_files() as selector:
        selector.shift_up()


@wt(
    parsers.re(
        r"user of (?P<browser_id>.+?) selects"
        rf" (?P<item_list>{ELEMENTS_SEQUENCE_PATTERN}) "
        r"items? from file browser with pressed ctrl"
    ),
    converters={"item_list": parse_elements_sequence},
)
@repeat_failed(timeout=WAIT_FRONTEND)
def select_files_from_file_list_using_ctrl(
    browser_id: str, item_list: list[str], tmp_memory: TmpMemory
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    with browser.select_files() as selector:
        selector.ctrl_or_cmd_down()
        _select_files(browser, selector, item_list)
    with browser.select_files() as selector:
        selector.ctrl_or_cmd_up()


@wt(
    parsers.parse(
        'user of {browser_id} selects first "{num_files_to_select}"'
        " files from file browser with pressed ctrl"
    )
)
@repeat_failed(
    timeout=WAIT_FRONTEND,
    exceptions=(
        Exception,
        AssertionError,
    ),
)
def select_first_n_files(browser_id: str, num_files_to_select: str, tmp_memory: TmpMemory) -> None:
    files_number = int(num_files_to_select)
    browser = tmp_memory[browser_id]["file_browser"]
    with browser.select_files() as selector:
        selector.ctrl_or_cmd_down()
        selected_files = []
        visible_files = browser.get_field_value_from_visible_rows(browser.files_list)
        new_files = [f for f in visible_files if f]
        error_message = (
            f"there are {len(new_files)} files in file browser"
            f" should be at least {num_files_to_select}"
        )
        assert len(new_files) >= files_number, error_message
        new_files = new_files[:files_number]
        for new_file in new_files:
            item = browser.data[new_file]
            if not item.is_selected():
                selector.select(item)
                selected_files.append(new_file)
        error_message = (
            f"There are {len(selected_files)} selected files in"
            f" file browser when should be {num_files_to_select}"
        )
        assert len(selected_files) == files_number, error_message


@wt(
    parsers.parse(
        "user of {browser_id} deselects {item_list:ElementsSequence} item(s) from file browser",
        extra_types={"ElementsSequence": parse_elements_sequence},
    ),
)
@repeat_failed(timeout=WAIT_FRONTEND)
def deselect_items_from_file_browser(
    browser_id: str, item_list: list[str], tmp_memory: TmpMemory
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    with browser.select_files() as selector:
        selector.ctrl_or_cmd_down()
        _deselect_files(browser, selector, item_list)
        selector.ctrl_or_cmd_up()


@repeat_failed(timeout=WAIT_BACKEND)
def _select_files(browser: SelectableBrowser, selector: FileSelector, item_list: list[str]) -> None:
    for item_name in item_list:
        item = browser.data[item_name]
        if not item.is_selected():
            selector.select(item)


def _deselect_files(
    browser: SelectableBrowser, selector: FileSelector, item_list: list[str]
) -> None:
    for item_name in item_list:
        item = browser.files[item_name]
        if item.is_selected():
            selector.select(item)


@wt(parsers.parse("user of {browser_id} deselects all selected items from file browser"))
@repeat_failed(timeout=WAIT_FRONTEND)
def deselect_all_items_from_file_browser(browser_id: str, tmp_memory: TmpMemory) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    item = browser.files[0]
    item.click()
    if item.is_selected():
        item.click()


@wt(
    parsers.re(
        rf"user of (?P<browser_id>.*?) sees that "
        rf"(?P<item_list>{ELEMENTS_SEQUENCE_PATTERN}) items? "
        r"(?:is|are) selected in file browser"
    ),
    converters={
        "item_list": parse_elements_sequence,
    },
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_items_are_selected_in_file_browser(
    browser_id: str, item_list: list[str], tmp_memory: TmpMemory
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    error_message = 'item "{name}" is not selected while it should be'
    for item_name in item_list:
        item = browser.data[item_name]
        assert item.is_selected(), error_message.format(name=item_name)


@wt(
    parsers.re(
        rf"user of (?P<browser_id>.*?) sees that "
        rf"(?P<item_list>{ELEMENTS_SEQUENCE_PATTERN}) items? "
        r"(?:is|are) not selected in file browser"
    ),
    converters={
        "item_list": parse_elements_sequence,
    },
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_items_are_not_selected_in_file_browser(
    browser_id: str, item_list: list[str], tmp_memory: TmpMemory
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    error_message = 'item "{name}" is selected while it should not be'
    for item_name in item_list:
        item = browser.data[item_name]
        assert not item.is_selected(), error_message.format(name=item_name)


@wt(parsers.parse("user of {browser_id} sees that none item is selected in file browser"))
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_none_item_is_selected_in_file_browser(
    browser_id: str, item_list: list[str], tmp_memory: TmpMemory
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    error_message = 'item "{name}" is selected while it should not be'
    for item_name in item_list:
        item = browser.files[item_name]
        assert not item.is_selected(), error_message.format(name=item_name)


@wt(parsers.parse("user of {browser_id} sees empty directory message in file browser"))
@repeat_failed(timeout=WAIT_BACKEND)
def assert_empty_dir_msg_in_file_browser(browser_id: str, tmp_memory: TmpMemory) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    expected_msg = "empty directory"
    displayed_msg = browser.empty_dir_msg.lower()

    assert expected_msg == displayed_msg, (
        f'Displayed empty dir msg "{displayed_msg}" does not match expected one "{expected_msg}"'
    )


@wt(parsers.re(r"user of (?P<browser_id>.*) confirms create new directory using (?P<option>.*)"))
@repeat_failed(timeout=WAIT_FRONTEND)
def confirm_create_new_directory(selenium: SeleniumDrivers, browser_id: str, option: str) -> None:
    if option == "enter":
        press_enter_on_active_element(selenium, browser_id)
    else:
        button = "Create"
        modal = "Create dir"
        click_modal_button(selenium, browser_id, button, modal)


@wt(parsers.re(r"user of (?P<browser_id>.*) confirms rename directory using (?P<option>.*)"))
@repeat_failed(timeout=WAIT_FRONTEND)
def confirm_rename_directory(selenium: SeleniumDrivers, browser_id: str, option: str) -> None:
    if option == "enter":
        press_enter_on_active_element(selenium, browser_id)
    else:
        button = "Rename"
        modal = "Rename modal"
        click_modal_button(selenium, browser_id, button, modal)


@wt(
    parsers.re(
        r"user of (?P<browser_id>.+?)(?: (?P<carefully>carefully))?"
        r" scrolls to the bottom of "
        r"(?P<which_browser>file browser|archive file browser|"
        r"dataset archive browser|archive recall browser|dataset file browser) "
        r"and sees there are (?P<count>.+?) files"
    ),
    converters={"which_browser": WhichBrowser, "carefully": bool},
)
def count_files_while_scrolling(
    selenium: SeleniumDrivers,
    browser_id: str,
    count: int,
    tmp_memory: TmpMemory,
    which_browser: WhichBrowser,
    carefully: bool,
) -> None:
    """
    In order to stabilize this function, func does not scroll too much at once
    to don`t omit any files
    Function assumes files` names don`t repeat
    """

    browser = tmp_memory[browser_id][transform(which_browser.value)]
    if not carefully:
        assert_n_items_in_items_list(
            browser, selenium, browser_id, count, ListElement.FILES, main_field="name"
        )
        return

    _assert_file_count_by_scrolling(browser, count)


def _assert_file_count_by_scrolling(browser: Browser[BrowserRow], count: int) -> None:
    detected_files = []
    visible_files = browser.get_field_value_from_visible_rows(browser.files_list)
    new_files = [f for f in visible_files if f]
    while new_files:
        detected_files.extend(new_files)
        # click some browser elem
        browser.click_header()
        # scroll about 5 files downs
        for _ in range(5):
            browser.scroll_one_file_down()
        # wait if page does not respond instantly
        for _ in range(10):
            try:
                visible_files = browser.get_field_value_from_visible_rows(browser.files_list)
                break
            except StaleElementReferenceException:
                time.sleep(0.1)
        new_files = [f for f in visible_files if f and f not in detected_files]

    error_message = (
        f"There are {len(detected_files)} files in file browser "
        f"when should be {count}, files list: {detected_files}"
    )
    assert len(detected_files) == count, error_message


@wt(
    parsers.parse('user of {browser_id} can see that file owner is "{owner}" in file details modal')
)
def check_file_owner_in_file_details_modal(
    selenium: SeleniumDrivers, browser_id: str, owner: str
) -> None:
    assert_tab_in_modal(selenium, browser_id, "Info", "File details")
    actual = Modals(selenium[browser_id]).details_modal.owner
    assert actual == owner, f"Expected {owner} as file owner but got {actual}"


def assert_num_of_hardlinks_in_file_details_tab_name_modal(
    selenium: SeleniumDrivers, browser_id: str, number: int
) -> None:
    name = Modals(selenium[browser_id]).details_modal.hardlinks.tab.text
    actual_num = int(name.split()[-1].strip("(").strip(")"))
    assert number == actual_num, f"Expected {number}, got {actual_num} in hardlinks tab name"


def assert_num_of_hardlinks_entry_in_file_details_modal(
    selenium: SeleniumDrivers, browser_id: str, number: int
) -> None:
    entries = Modals(selenium[browser_id]).details_modal.hardlinks.files
    assert len(entries) == number, f"Expected {number} hardlinks entries, got {len(entries)}"


@wt(
    parsers.parse(
        'user of {browser_id} sees that there are {number} hardlinks in "File details" modal'
    )
)
def assert_num_of_hardlinks_in_file_details_modal(
    selenium: SeleniumDrivers, browser_id: str, number: str
) -> None:
    hardlinks_number = int(number)
    assert_num_of_hardlinks_in_file_details_tab_name_modal(selenium, browser_id, hardlinks_number)
    assert_num_of_hardlinks_entry_in_file_details_modal(selenium, browser_id, hardlinks_number)


@wt(
    parsers.re(
        r'(using web GUI, )?user of (?P<browser_id>.*) sees that path of "(?P<file>.*)"'
        r' hardlink is "(?P<path>.*)" in "File details" modal'
    )
)
def assert_hardlink_path_in_file_details_modal(
    selenium: SeleniumDrivers, browser_id: str, file: str, path: str
) -> None:
    entries = Modals(selenium[browser_id]).details_modal.hardlinks.files
    actual_path = entries[file].get_path_string()
    assert path == actual_path, f"Hardlink {file} path should be {path}, but is {actual_path}"


@wt(
    parsers.re(
        rf"(using web GUI, )?user of (?P<browser_id>.*) sees paths "
        rf"(?P<paths>{ELEMENTS_SEQUENCE_PATTERN}) of"
        r' hardlinks in "File details" modal'
    ),
    converters={
        "paths": parse_elements_sequence,
    },
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_hardlinks_paths_in_file_details_modal(
    selenium: SeleniumDrivers, browser_id: str, paths: list[str]
) -> None:
    entries = Modals(selenium[browser_id]).details_modal.hardlinks.files
    entries_paths = [entry.get_path_string() for entry in entries]
    for path in paths:
        assert path in entries_paths, f"{path} not in {entries_paths}"


@wt(
    parsers.re(
        r"(using web GUI, )?user of (?P<browser_id>.*) sees that (?P<link_property>.*)"
        r' is "(?P<value>.*)" in "Symbolic link details" modal'
    )
)
def assert_property_in_symlink_details_modal(
    selenium: SeleniumDrivers,
    browser_id: str,
    link_property: str,
    value: str,
    clipboard: Clipboard,
    displays: dict[str, str],
) -> None:
    modal = Modals(selenium[browser_id]).symbolic_link_details
    actual_value = modal.get_property(link_property, clipboard, displays, browser_id)
    assert actual_value == value, f"{link_property} has {actual_value} not expected {value}"


@wt(
    parsers.parse(
        "user of {browser_id} sees that contents of downloaded "
        "{name} TAR file (with ID from clipboard) in download "
        "directory have following structure:\n{contents}"
    )
)
@wt(
    parsers.parse(
        "user of {browser_id} sees that contents of downloaded "
        '"{name}" TAR file in download directory have following'
        " structure:\n{contents}"
    )
)
@repeat_failed(timeout=WAIT_BACKEND)
def assert_contents_downloaded_tar_file(
    browser_id: str,
    contents: str,
    tmpdir: LocalPath,
    clipboard: Clipboard,
    displays: dict[str, str],
    name: str,
) -> None:
    configured_dir_contents: dict[str, str | None] = {}
    if name == "archive":
        name = f"archive_{clipboard.paste(display=displays[browser_id])}.tar"
        contents = contents.replace("archive", name.split(".", maxsplit=1)[0])

    def _get_directory_contents(directory_tree: TarTree, path: str = "") -> None:

        if not directory_tree:
            return

        for item in directory_tree:
            if isinstance(item, Mapping):
                [(name, content)] = item.items()
            else:
                name = item
                content = None

            item_path = name if path == "" else path + "/" + name

            configured_dir_contents[item_path] = str(content)
            if name.startswith(("dir", "archive")):
                configured_dir_contents[item_path] = None
                if isinstance(content, list):
                    _get_directory_contents(content, item_path)

    download_path = tmpdir.join(browser_id, "download")
    extract_path = download_path.join("extract")
    downloaded_tar_filename = download_path.join(name).strpath

    assert tarfile.is_tarfile(downloaded_tar_filename), (
        f"{downloaded_tar_filename} is not valid TAR file archive"
    )

    with tarfile.open(downloaded_tar_filename) as tar:
        files_list = tar.getnames()
        tar.extractall(extract_path.strpath)

        dir_tree = yaml.load(contents, yaml.Loader)
        _get_directory_contents(dir_tree)

        for f in files_list:
            assert f in configured_dir_contents, f"{f} is missing in downloaded tar file"
            archive_file = tar.getmember(f)
            if archive_file.isfile():
                with open(extract_path.join(f).strpath, encoding="utf-8") as o:
                    file_contents = o.read()
                    assert str(file_contents) == str(configured_dir_contents[f]), (
                        f"{f} content is different than expected "
                        f"{file_contents}!={configured_dir_contents[f]}"
                    )


@wt(
    parsers.re(
        r"user of (?P<browser_id>.*?) sees that items? named"
        rf" (?P<item_list>{ELEMENTS_SEQUENCE_PATTERN}) (?P<option>is|are|is not|are"
        r" not) currently visible in (?P<which>.*?) browser"
    ),
    converters={
        "item_list": parse_elements_sequence,
    },
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_item_displayed_on_page(
    browser_id: str,
    item_list: list[str],
    tmp_memory: TmpMemory,
    option: str,
    which: str,
) -> None:
    browser = tmp_memory[browser_id][f"{which}_browser"]
    visible_files = browser.get_field_value_from_visible_rows(browser.files_list)
    data = [f for f in visible_files if f]
    for name in item_list:
        if "not" in option:
            assert name not in data, f"{name} is displayed on page"
        else:
            assert name in visible_files, (
                f"{name} is not displayed on page, displayed files: {visible_files}"
            )


@repeat_failed(timeout=WAIT_FRONTEND, interval=0.01)
def write_to_jump_input(browser_id: str, tmp_memory: TmpMemory, prefix: str) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    browser.jump_input = prefix


@repeat_failed(timeout=WAIT_FRONTEND, interval=0.01)
def wait_until_prefix_written_to_jump_input(
    browser_id: str, tmp_memory: TmpMemory, prefix: str
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    assert browser.jump_input == prefix, f'Prefix "{prefix}" was not successfully written'


def assert_item_is_highlighted_in_file_browser(
    selenium: SeleniumDrivers,
    browser_id: str,
    tmp_memory: TmpMemory,
    item_name: str,
) -> None:
    browser = tmp_memory[browser_id]["file_browser"]

    def is_item_highlighted(_: WebDriver) -> bool:
        return browser.highlighted_item_name == item_name

    WebDriverWait(
        selenium[browser_id],
        WAIT_FRONTEND,
        poll_frequency=0.05,
        ignored_exceptions=(StaleElementReferenceException,),
    ).until(
        is_item_highlighted,
        message=(
            f'item "{item_name}" was not found and highlighted after writing text to jump input'
        ),
    )


@wt(
    parsers.parse(
        "user of {browser_id} sees alert that file cannot be "
        "{option} because of insufficient privileges"
    )
)
def assert_message_at_alert_modal(browser_id: str, option: str, selenium: SeleniumDrivers) -> None:
    driver = selenium[browser_id]
    modal = Modals(driver).error
    messages_dict = {
        "downloaded": (
            "Starting file download failed!\nYou are not authorized "
            "to perform this operation (insufficient privileges?)."
        ),
        "deleted": "Deleting file(s) failed!\nOperation not permitted",
    }
    visible_message = None
    if option == "downloaded":
        visible_message = modal.content_message
    elif option == "deleted":
        visible_message = modal.content
    error_message = (
        f"visible message is {visible_message}, which does not match to "
        f"expected message {messages_dict[option]}"
    )
    assert visible_message == messages_dict[option], error_message


@wt(parsers.parse("user of {browser_id} scrolls to the top in file browser"))
@repeat_failed(timeout=WAIT_FRONTEND)
def scroll_to_top_in_file_browser(browser_id: str, tmp_memory: TmpMemory) -> None:
    browser = tmp_memory[browser_id]["file_browser"]
    browser.scroll_to_top()


@wt(
    parsers.parse(
        'user of {browser_id} sees physical location path for provider "{provider}" in'
        " file details and copies it into the clipboard"
    )
)
@repeat_failed(timeout=WAIT_FRONTEND)
def assert_physical_location_path_and_copy_in_file_details(
    selenium: SeleniumDrivers,
    browser_id: str,
    provider: str,
    clipboard: Clipboard,
    displays: dict[str, str],
    hosts: Hosts,
) -> None:
    driver = selenium[browser_id]
    provider_name = hosts[provider]["name"]
    physical_locations = Modals(driver).details_modal.physical_locations
    physical_locations.locations[provider_name].clipboard_button.click()
    path = clipboard.paste(display=displays[browser_id])
    error_message = "there is no physical location path visible in file details"
    assert path is not None, error_message


@wt(parsers.parse('user of {browser_id} sees "{expected_msg}" sign in the {which_browser}'))
@repeat_failed(timeout=WAIT_BACKEND)
def assert_empty_file_browser(
    selenium: SeleniumDrivers,
    browser_id: str,
    tmp_memory: TmpMemory,
    expected_msg: str,
    which_browser: str,
) -> None:
    if transform(which_browser) == "shares_file_browser":
        file_browser = public_share(selenium[browser_id]).shares_file_browser
    else:
        file_browser = OPLoggedIn(selenium[browser_id]).file_browser

    tmp_memory[browser_id]["file_browser"] = file_browser

    assert expected_msg == file_browser.error_dir_msg, (
        f'Displayed empty dir msg "{file_browser.error_dir_msg}" does not '
        f'match expected one "{expected_msg}"'
    )
