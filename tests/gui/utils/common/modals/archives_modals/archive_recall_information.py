"""Utils and fixtures to facilitate operations on recall archive information
modal.
"""

__author__ = "Katarzyna Such"
__copyright__ = "Copyright (C) 2022 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from collections.abc import Collection

from selenium.webdriver import ActionChains
from selenium.webdriver.remote.webdriver import WebDriver

from tests.gui.utils.common.modals.archives_modals.archive_log_modal import (
    ArchiveLogModal,
)
from tests.gui.utils.core.web_elements import (
    Button,
    Label,
    WebElement,
    WebItemsSequence,
)
from tests.gui.utils.oneprovider.browser_row import BrowserRow


class ErrorLogRow(BrowserRow):
    source_file = Label(".cell-file", scroll=False)
    time = Label(".timestamp-cell", scroll=False)
    error_message = Label(".truncated-string", scroll=False)


class ArchiveRecallInformation(ArchiveLogModal[ErrorLogRow]):
    item_cls = ErrorLogRow
    main_field = "source_file"
    scrollbar_selector = ".infinite-scroll-table .table-scrollable-container"
    item_selector_prefix = ".table-entry.data-row:nth-of-type"

    header = WebElement(".modal-header")
    status = Label(".recall-info-row-process-status .property-value")
    dataset = Label(".recall-info-row-dataset .property-value")
    files_recalled = Label(".recall-info-row-files .property-value")
    data_recalled = Label(".recall-info-row-bytes .property-value")
    started_at = Label(".recall-info-row-started-at .property-value")
    cancelled_at = Label(".recall-info-row-cancelled-at .property-value")
    finished_at = Label(".recall-info-row-finished-at .property-value")
    items_failed = Label(".recall-info-row-files-failed .property-value")
    last_error = Label(".recall-info-row-last-error .property-value")
    cancel_recall = Button(".cancel-recall-btn")
    recalling_oneprovider = Label(".recall-info-row-recalling-provider .property-value")
    recall_destination = Label(".recall-info-row-target-path .property-value")
    error_log = Button(".logs-nav-link")
    error_file_rows = WebItemsSequence(".table-entry.data-row", cls=ErrorLogRow)
    error_log_table = WebElement(".infinite-scroll-table")

    @staticmethod
    def parse_progress(progress_text_content: str) -> tuple[str, str]:
        """Parses recall progress values in format: <current_value>/<target_value>,
        eg. "1 B / 3 B" to tuple containing two strings: (current_value, target_value).
        """
        [progress_info, total_info] = progress_text_content.split("/")
        progress_info = progress_info.strip()
        total_info = total_info.strip()
        return (progress_info, total_info)

    def __str__(self) -> str:
        return "Archive recall information"

    def get_progress_info(self, progress_type: str) -> tuple[str, str]:
        """Returns a tuple with (currnet_value, total_value) for progress info.
        Return values are in string, because they can contain size with units, eg.
        ("3 B", "40 KiB").

        :param str progress_type: one of values that are in "<current> / <total>"
                                  format, eg. "files_recalled" or "data_recalled"
        """
        return ArchiveRecallInformation.parse_progress(getattr(self, progress_type))

    def get_all_rendered_items(self) -> Collection[ErrorLogRow]:
        return self.error_file_rows

    def move_to_error_logs_table(self, driver: WebDriver) -> None:
        ActionChains(driver).move_to_element(self.error_log_table).perform()

    def click_on_background(self) -> None:
        ActionChains(self.driver).move_to_element_with_offset(self.header, 0, 0).click().perform()
