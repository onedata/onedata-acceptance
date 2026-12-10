"""This module contains gherkin steps to run acceptance tests featuring
uploads management in onezone web GUI.
"""

__author__ = "Emilia Kwolek"
__copyright__ = "Copyright (C) 2020 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"


from tests.gui.constants import WAIT_BACKEND, WAIT_FRONTEND
from tests.gui.steps.common.miscellaneous import switch_to_top_level_document
from tests.gui.utils import OZLoggedIn, Popups
from tests.gui.utils.onezone.uploads_page import UploadsPage
from tests.type_definitions import Hosts, SeleniumDrivers
from tests.utils.bdd_utils import parsers, wt
from tests.utils.utils import repeat_failed


@wt(parsers.parse("user of {browser_id} clicks cancel button on upload popup number {number}"))
@repeat_failed(timeout=WAIT_FRONTEND)
def click_on_cancel_upload_button_on_popup(
    selenium: SeleniumDrivers, browser_id: str, number: str
) -> None:
    driver = selenium[browser_id]
    switch_to_top_level_document(selenium, browser_id)
    Popups(driver).upload_presenter[int(number) - 1].cancel_button.click()


@wt(parsers.parse("user of {browser_id} confirms canceling the upload"))
@repeat_failed(timeout=WAIT_FRONTEND)
def click_on_confirm_cancel_upload(selenium: SeleniumDrivers, browser_id: str) -> None:
    driver = selenium[browser_id]
    switch_to_top_level_document(selenium, browser_id)
    Popups(driver).menu_popup_with_text.confirm_cancel_button.click()


@wt(parsers.parse("user of {browser_id} sees that number of uploads is equal {number}"))
@repeat_failed(timeout=2 * WAIT_BACKEND)
def assert_number_of_files_in_uploaded_files_list(
    selenium: SeleniumDrivers, browser_id: str, number: str
) -> None:
    driver = selenium[browser_id]
    switch_to_top_level_document(selenium, browser_id)
    uploaded_files_list = OZLoggedIn(driver).uploads.uploaded_content_page.uploaded_items_list
    assert int(number) == len(uploaded_files_list), (
        f"number of files uploaded {len(uploaded_files_list)} is not equal {number}"
    )


@wt(
    parsers.re(
        r'user of (?P<browser_id>.*) sees that file "(?P<file_name>.*)"'
        r" (?P<option>is|is not) uploaded"
    )
)
@repeat_failed(timeout=WAIT_BACKEND)
def assert_file_is_uploaded(
    selenium: SeleniumDrivers, browser_id: str, file_name: str, option: str
) -> None:
    driver = selenium[browser_id]
    switch_to_top_level_document(selenium, browser_id)
    item_list = OZLoggedIn(driver).uploads.uploaded_content_page.uploaded_items_list
    if option == "is":
        assert file_name in item_list, "searched file name not in files uploaded list"
    else:
        assert file_name not in item_list, "searched file name is in files uploaded list"


@wt(parsers.re(r'user of (?P<browser_id>.*?) clicks on "(?P<option>Uploads)" in the main menu'))
@repeat_failed(timeout=WAIT_FRONTEND)
def click_on_uploads_in_the_sidebar(selenium: SeleniumDrivers, browser_id: str) -> None:
    driver = selenium[browser_id]
    switch_to_top_level_document(
        selenium, browser_id, lambda _driver: OZLoggedIn(_driver).is_sidebar_not_loaded()
    )
    OZLoggedIn(driver).open_panel(UploadsPage)


def click_on_provider_in_uploads_sidebar_with_provider_name(
    selenium: SeleniumDrivers, browser_id: str, provider: str
) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).uploads.uploads_list[provider].click()


@wt(parsers.parse('user of {browser_id} clicks on provider "{provider_name}" in uploads sidebar'))
@repeat_failed(timeout=WAIT_BACKEND)
def click_on_provider_in_uploads_sidebar(
    selenium: SeleniumDrivers, browser_id: str, provider_name: str, hosts: Hosts
) -> None:
    provider = hosts[provider_name]["name"]
    click_on_provider_in_uploads_sidebar_with_provider_name(selenium, browser_id, provider)


@wt(parsers.parse('user of {browser_id} clicks on "All uploads" in uploads sidebar'))
@repeat_failed(timeout=WAIT_BACKEND)
def click_on_all_uploads_in_uploads_sidebar_with_provider_name(
    selenium: SeleniumDrivers, browser_id: str
) -> None:
    driver = selenium[browser_id]
    OZLoggedIn(driver).uploads.uploads_list["All uploads"].click()
