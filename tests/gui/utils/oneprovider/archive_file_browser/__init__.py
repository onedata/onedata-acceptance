"""Utils for archive file browser and it's components in Oneprovider GUI tests"""

__author__ = "Katarzyna Such"
__copyright__ = "Copyright (C) 2021 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from functools import partial
from typing import override

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver

from tests.gui.utils.core.web_elements import WebItem
from tests.gui.utils.onezone.virtualized_list_page import ScrollAnchors

from ..browser import BROWSER_ROW_SELECTOR_PREFIX, Browser
from .data_row import DataRow


class _ArchiveFileBrowser(Browser[DataRow]):
    item_cls = DataRow
    item_selector_prefix = f".archive-filesystem-browser {BROWSER_ROW_SELECTOR_PREFIX}:nth-of-type"

    def __str__(self) -> str:
        return f"archive file browser in {self.parent}"

    def click_on_dip_aip_view_mode(self, driver: WebDriver, option: str) -> None:
        selector = f".archive-filesystem-table-head-row .select-archive-{option}-btn"
        driver.find_element(By.CSS_SELECTOR, selector).click()

    @override
    def get_initial_and_next_scroll_anchors(self) -> ScrollAnchors:
        return ScrollAnchors(14, 14)


ArchiveFileBrowser = partial(WebItem, cls=_ArchiveFileBrowser)
