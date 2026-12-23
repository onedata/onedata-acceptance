"""Utils for interacting with virtualized lists."""

__author__ = "Jakub Karczewski"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import time
from abc import abstractmethod
from collections.abc import Collection
from dataclasses import dataclass
from functools import partial

from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

from tests.gui.constants import RESPONSIVE_LAYOUT_DELAY, WAIT_FRONTEND, ScreenSize, WindowSize
from tests.gui.type_definitions import ListItemMainField
from tests.gui.utils.core import scroll_to_css_selector
from tests.gui.utils.core.base import NamedElement
from tests.gui.utils.core.web_elements import Label
from tests.gui.utils.oneprovider.browser_row import BrowserRow
from tests.gui.utils.onezone.generic_page import ListPage


@dataclass
class ScrollAnchors:
    initial_window: int
    next_windows: int


DEFAULT_SCROLLBAR_SELECTOR = ".perfect-scrollbar-element.ps--active-y"
WINDOW_SIZE_TOLERANCE = 10


class VirtualizedListPage[T: NamedElement | BrowserRow](ListPage):
    """Base class for lists that render only a moving window of their items."""

    item_cls: type[T]
    main_field: ListItemMainField
    item_selector_prefix: str

    def scroll_to_top(
        self, timeout: float = WAIT_FRONTEND, selector: str = DEFAULT_SCROLLBAR_SELECTOR
    ) -> None:
        did_scroll = self.driver.execute_script(
            """
            const scrollbar = document.querySelector(arguments[0]);
            if (!scrollbar) {
                return false;
            }
            scrollbar.scrollTo(0, 0);
            return true;
            """,
            selector,
        )
        if not did_scroll:
            return

        def is_top_window_loaded(_: WebDriver) -> bool:
            return bool(self.get_element_names())

        WebDriverWait(
            self.driver,
            timeout=timeout,
            ignored_exceptions=(StaleElementReferenceException,),
        ).until(is_top_window_loaded)

    @staticmethod
    def create_nth_of_type_selector(prefix: str, selector_idx: int) -> str:
        return f"{prefix}({selector_idx})"

    def scroll_to_nth_type_selector(self, selector_prefix: str, selector_idx: int) -> None:
        selector = self.create_nth_of_type_selector(selector_prefix, selector_idx)
        scroll_to_css_selector(self.driver, selector)

    def get_item_row[ItemT: NamedElement](
        self,
        cls: type[ItemT],
        selector_prefix: str,
        selector_idx: int,
    ) -> ItemT:
        selector = self.create_nth_of_type_selector(selector_prefix, selector_idx)
        return cls(
            self.driver,
            self.web_elem.find_element(By.CSS_SELECTOR, selector),
        )

    def get_screen_size(self) -> WindowSize:
        size = self.driver.get_window_size()
        return WindowSize(width=size["width"], height=size["height"])

    def _is_screen_size(self, screen_size: ScreenSize) -> bool:
        actual_size = self.get_screen_size()
        expected_size = screen_size.value
        return (
            abs(actual_size.width - expected_size.width) <= WINDOW_SIZE_TOLERANCE
            and abs(actual_size.height - expected_size.height) <= WINDOW_SIZE_TOLERANCE
        )

    @abstractmethod
    def get_visible_items(self) -> list[T]:
        raise NotImplementedError

    @abstractmethod
    def get_initial_and_next_scroll_anchors(self) -> ScrollAnchors:
        raise NotImplementedError

    def get_element_names(self) -> list[str]:
        main_field_label: Label = getattr(self.item_cls, self.main_field)
        main_field_css_sel = main_field_label.css_selector

        return self.driver.execute_script(
            """
            return Array.from(document.querySelectorAll(arguments[0]))
                .map(row => row.querySelector(arguments[1])?.textContent.trim())
                .filter(Boolean);
            """,
            self.item_selector_prefix.removesuffix(":nth-of-type"),
            main_field_css_sel,
        )

    @abstractmethod
    def get_all_rendered_items(self) -> Collection[T]:
        """Return rendered items, including empty virtualized placeholders."""
        raise NotImplementedError

    @abstractmethod
    def scroll_to_list_top(self) -> None:
        raise NotImplementedError

    def get_scroll_anchors(self) -> tuple[int, int]:
        scroll_anchors = self.get_initial_and_next_scroll_anchors()
        return scroll_anchors.initial_window, scroll_anchors.next_windows

    def trigger_first_render_using_scroll(self) -> None:
        initial_scroll_anchor, _ = self.get_scroll_anchors()
        self.scroll_to_nth_type_selector(self.item_selector_prefix, initial_scroll_anchor)
        self.scroll_to_list_top()

    def get_item_by_index(self, index: int) -> T:
        self.scroll_to_list_top()
        seen_names: set[str] = set()
        initial_scroll_anchor, next_scroll_anchor = self.get_scroll_anchors()
        self.trigger_first_render_using_scroll()

        initial_names = self.get_element_names()
        if index < len(initial_names):
            item = self.get_item_row(self.item_cls, self.item_selector_prefix, index)
            if item.name:
                return item
        seen_names.update(initial_names)

        self.scroll_to_nth_type_selector(self.item_selector_prefix, initial_scroll_anchor)
        time.sleep(RESPONSIVE_LAYOUT_DELAY)

        def scroll_render_succeeded(_: WebDriver, curr_names: list[str]) -> bool:
            new_names = self.get_element_names()
            return len(new_names) - len(initial_names) > 2 and set(curr_names) != set(new_names)  # ruff: ignore[magic-value-comparison]

        while True:
            current_names = self.get_element_names()
            first_new_idx = next(
                (i for i, name in enumerate(current_names) if name not in seen_names),
                None,
            )
            if first_new_idx is None:
                raise IndexError("Expected index is larger than number of elements")

            visible_index = first_new_idx + index - len(seen_names)
            if visible_index < len(current_names):
                item = self.get_item_row(self.item_cls, self.item_selector_prefix, visible_index)
                if item.name:
                    return item

            seen_names.update(current_names)
            self.scroll_to_nth_type_selector(self.item_selector_prefix, next_scroll_anchor)

            try:
                WebDriverWait(self.driver, WAIT_FRONTEND).until(
                    partial(scroll_render_succeeded, curr_names=current_names)
                )
            except TimeoutException as e:
                raise IndexError("Expected index is larger than number of elements") from e

    def count_items(self) -> tuple[int, list[str]]:
        self.scroll_to_list_top()
        seen_names: set[str] = set()
        initial_scroll_anchor, next_scroll_anchor = self.get_scroll_anchors()
        self.trigger_first_render_using_scroll()

        initial_names = self.get_element_names()
        seen_names.update(initial_names)

        self.scroll_to_nth_type_selector(self.item_selector_prefix, initial_scroll_anchor)
        time.sleep(RESPONSIVE_LAYOUT_DELAY)

        def are_there_new_names() -> bool:
            current_names = self.get_element_names()
            return any(name not in seen_names for name in current_names)

        def scroll_render_succeeded(_: WebDriver, curr_names: list[str]) -> bool:
            new_names = self.get_element_names()
            return len(new_names) - len(initial_names) > 2 and set(curr_names) != set(new_names)  # ruff: ignore[magic-value-comparison]

        while True:
            current_names = self.get_element_names()
            if not are_there_new_names():
                return len(seen_names), sorted(seen_names)

            seen_names.update(current_names)
            self.scroll_to_nth_type_selector(self.item_selector_prefix, next_scroll_anchor)

            try:
                WebDriverWait(self.driver, WAIT_FRONTEND).until(
                    partial(scroll_render_succeeded, curr_names=current_names)
                )
            except TimeoutException:
                return len(seen_names), sorted(seen_names)
