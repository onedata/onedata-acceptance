"""Utils and fixtures to facilitate operations on archive audit log modal."""

__author__ = "Wojciech Szmelich"
__copyright__ = "Copyright (C) 2023 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"


import time
from collections.abc import Collection

from selenium.webdriver import ActionChains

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


class FilesLog(BrowserRow):
    file = id = Label(".file-name", scroll=False)
    event = Label(".message-text", scroll=False)
    clickable_field = WebElement(".file-name", scroll=False)
    time = Label(".timestamp-cell", scroll=False)
    duplicated_name_hash = Label(".log-filename-duplicate-hash", scroll=False)
    time_taken = Label(".time-taken-text", scroll=False)

    def click(self) -> None:
        time.sleep(0.1)
        ActionChains(self.driver).click(self.clickable_field).perform()


class ArchiveAuditLog(ArchiveLogModal[FilesLog]):
    item_cls = FilesLog
    main_field = "file"
    scrollbar_selector = ".audit-log-browser .table-scrollable-container"
    item_selector_prefix = ".table-entry.data-row:nth-of-type"
    duplicate_hash_name = "duplicated_name_hash"

    archive_name = Label(".file-base-name")
    header = WebElement(".modal-header")
    data_row = WebItemsSequence(".table-entry.data-row", cls=FilesLog)
    data_row_table = WebElement(".infinite-scroll-table")

    x = Button(".close")

    def get_all_rendered_items(self) -> Collection[FilesLog]:
        return self.data_row

    def __str__(self) -> str:
        return "Archive audit log"

    def click_on_background(self) -> None:
        ActionChains(self.driver).move_to_element_with_offset(self.header, 0, 0).click().perform()
