"""Utils for dataset browser and it's components in Oneprovider GUI tests"""

__author__ = "Wojciech Szmelich"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from functools import partial
from typing import override

from tests.gui.utils.core.web_elements import WebItem
from tests.gui.utils.onezone.virtualized_list_page import ScrollAnchors

from ..browser import BROWSER_ROW_SELECTOR_PREFIX, Browser
from .data_row import DataRow


class _DatasetArchiveBrowser(Browser[DataRow]):
    item_cls = DataRow
    item_selector_prefix = f".dataset-archives-browser {BROWSER_ROW_SELECTOR_PREFIX}:nth-of-type"
    main_field = "description"

    @override
    def get_initial_and_next_scroll_anchors(self) -> ScrollAnchors:
        return ScrollAnchors(16, 16)


DatasetArchiveBrowser = partial(WebItem, cls=_DatasetArchiveBrowser)
