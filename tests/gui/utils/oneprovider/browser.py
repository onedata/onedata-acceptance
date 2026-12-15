"""The parent class responsible for handling browser operations
in oneprovider web GUI.
"""

__author__ = "Wojciech Szmelich"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from collections.abc import Collection, Iterable
from typing import ClassVar, Literal

from selenium.webdriver import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver

from tests.gui.constants import WAIT_BACKEND, WAIT_FRONTEND
from tests.gui.type_definitions import ListItemMainField
from tests.gui.utils.core.base import NamedElement, PageObject
from tests.gui.utils.core.web_elements import (
    Button,
    Input,
    Label,
    WebElement,
    WebItemsSequence,
)
from tests.gui.utils.generic import perform_action
from tests.gui.utils.onezone.virtualized_list_page import (
    DEFAULT_SCROLLBAR_SELECTOR,
    ScrollAnchors,
    VirtualizedListPage,
)
from tests.gui.utils.web_elem_utils import is_element_visible_using_getter
from tests.utils.utils import repeat_failed

from .breadcrumbs import Breadcrumbs

BROWSER_ROW_SELECTOR_PREFIX = ".data-row.fb-table-row"


class Browser[T: NamedElement](VirtualizedListPage[T]):
    # Fields required by VirtualizedListPage
    item_selector_prefix = f"{BROWSER_ROW_SELECTOR_PREFIX}:nth-of-type"
    row_selector: ClassVar[str | None] = BROWSER_ROW_SELECTOR_PREFIX
    default_scroll_shift: ClassVar[int] = 7
    second_window_scroll_shift: ClassVar[int] = 8

    # Field required by Browser to be used at runtime to
    # create WebItemsSequence of rows and column headers of its subclasses via init_subclass
    column_header_cls: ClassVar[type[PageObject] | None] = None
    data: ClassVar[WebItemsSequence]
    column_headers: ClassVar[WebItemsSequence]
    files_list: ClassVar[WebItemsSequence]

    header = WebElement(".file-browser-head-container")
    browser_msg_header = Label(".content-info-content-container h1")
    highlighted_item_name = Label(
        ".fb-table-col-files.animate-attention .file-name-inner",
        scroll=False,
    )
    breadcrumbs = Breadcrumbs(".fb-breadcrumbs")
    refresh_button = Button(".toolbar-buttons .file-action-refresh")
    jump_input = Input(".jump-input", scroll=False)
    configure_columns = Button(".columns-configuration-button")
    empty_dir_msg = Label(".empty-dir-text")
    error_msg = Label(".error-dir-text")
    _empty_dir_msg_elem = WebElement(".empty-dir-text")

    _bottom = WebElement(".table-bottom-spacing")

    parent = ""

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if cls.row_selector is not None and hasattr(cls, "item_cls"):
            cls.data = WebItemsSequence(cls.row_selector, cls=cls.item_cls)
            cls.files_list = cls.data
        if cls.column_header_cls is not None:
            cls.column_headers = WebItemsSequence(
                ".fb-table-secondary-col", cls=cls.column_header_cls
            )

    # PROVIDING IMPLEMENTAION FOR METHODS REQUIRED BY ABSTRACT CLASS VirtualizedListPage

    def get_visible_items(self) -> list[T]:
        return self.get_visible_file_rows(self.get_all_rendered_items())

    def get_all_rendered_items(self) -> Collection[T]:
        return self.files_list

    def scroll_to_top(
        self, timeout: float = WAIT_BACKEND, selector: str = DEFAULT_SCROLLBAR_SELECTOR
    ) -> None:
        super().scroll_to_top(timeout, selector)

    def scroll_to_list_top(self) -> None:
        self.scroll_to_top()

    def get_initial_and_next_scroll_anchors(self) -> ScrollAnchors:
        return ScrollAnchors(20, 20)

    def get_scroll_shift_for_window_number(self, window_id: int) -> int:
        if window_id < 1:
            raise ValueError("window_id must be at least 1")
        if window_id == 2:  # noqa: PLR2004 - second window number
            return self.second_window_scroll_shift
        if window_id != 3:  # noqa: PLR2004 - third window number
            return self.default_scroll_shift

        layout = self.window_layout_cache.get(self.get_cache_key())
        if layout is None or layout.second is None:
            return self.default_scroll_shift

        shift_by_second_window_start = {11: 9, 12: 8}
        # there is subtle difference in number of displayed files in file browser between local and bamboo runs
        # so we need to adjust a scroll shift using hardcoded mapping
        return shift_by_second_window_start.get(layout.second.start, self.default_scroll_shift)

    # FUNCTION FOR GETTING VISIBLE FILES AND THEIR FIELDS

    @staticmethod
    @repeat_failed(timeout=WAIT_FRONTEND)
    def get_visible_file_rows(
        elements_list: Iterable[T],
        main_field: ListItemMainField = "name",
    ) -> list[T]:
        return [row for row in elements_list if getattr(row, main_field)]

    @repeat_failed(timeout=WAIT_FRONTEND)
    def get_field_value_from_visible_rows(
        self,
        elements_list: Iterable[T] | None = None,
        main_field: ListItemMainField = "name",
    ) -> list[str]:
        rows = self.files_list if elements_list is None else elements_list
        return [value for row in rows if (value := getattr(row, main_field))]

    # CLICKING ON SPECIFIC OBJECTS FUNCTIONS

    def click_header(self) -> None:
        action = ActionChains(self.driver)
        action.click(self.header).perform()

    def click_on_background(self) -> None:
        ActionChains(self.driver).move_to_element_with_offset(self.header, 0, 0).click().perform()

    # SCROLLING FUNCTIONS

    def scroll_one_file_down(self) -> None:
        action = ActionChains(self.driver)
        action.key_down(Keys.DOWN).key_down(Keys.DOWN).perform()

    def scroll_to_last_file_on_files_list(self, expected_last_file: str) -> None:
        def scroll_and_check_last_file() -> None:
            self.scroll_to_bottom()
            actual_last_file = self.files_list[-1].name
            assert actual_last_file == expected_last_file, (
                f'Expected last file "{expected_last_file}", '
                f'but currently reached "{actual_last_file}"'
            )

        perform_action(scroll_and_check_last_file, timeout=WAIT_BACKEND)

        # scroll 1 more time to ensure that we are actually at the bottom of page
        self.scroll_few_screens(direction="down", num=1)

    def scroll_to_bottom(self) -> None:
        self.driver.execute_script("arguments[0].scrollIntoView();", self._bottom)

    def scroll_few_screens(self, direction: Literal["up", "down"], num: int) -> None:
        key = Keys.PAGE_UP if direction == "up" else Keys.PAGE_DOWN
        self.click_on_background()
        for _ in range(num):
            (ActionChains(self.driver).key_down(key).key_up(key).perform())

    def scroll_visible_fragment(self) -> None:
        self.driver.execute_script(
            "arguments[0].scrollTo(arguments[1]);",
            self.web_elem,
            self._bottom,
        )

    # OTHER UTILITIES FUNCTIONS

    def move_to_elem(self, driver: WebDriver, elem: str) -> None:
        element = getattr(self, elem + "_elem")
        ActionChains(driver).move_to_element(element).perform()

    def is_empty(self) -> bool:
        return (
            is_element_visible_using_getter(self.driver, lambda _: self._empty_dir_msg_elem)
            is not None
        )
