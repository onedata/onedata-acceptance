"""Shared column readers for virtualized archive log modals."""

from abc import abstractmethod
from collections.abc import Collection
from typing import Literal

from selenium.webdriver import ActionChains
from selenium.webdriver.common.keys import Keys

from tests.gui.constants import WAIT_FRONTEND
from tests.gui.utils.common.modals.modal import Modal
from tests.gui.utils.core.web_elements import WebElement
from tests.gui.utils.oneprovider.browser_row import BrowserRow
from tests.gui.utils.onezone.virtualized_list_page import ScrollAnchors, VirtualizedListPage
from tests.gui.utils.text import transform
from tests.utils.utils import repeat_failed


class ArchiveLogModal[RowT: BrowserRow](Modal, VirtualizedListPage[RowT]):
    item_cls: type[RowT]
    scrollbar_selector: str
    duplicate_hash_name: str | None = None
    data_row_table: WebElement

    @abstractmethod
    def get_all_rendered_items(self) -> Collection[RowT]:
        raise NotImplementedError

    @abstractmethod
    def click_on_background(self) -> None:
        raise NotImplementedError

    def scroll_by_press_space(self) -> None:
        ActionChains(self.driver).key_down(Keys.SPACE).perform()

    def scroll_to_list_top(self, timeout: float = WAIT_FRONTEND) -> None:
        super().scroll_to_top(timeout=timeout, selector=self.scrollbar_selector)

    def scroll_to_top(self, timeout: float = WAIT_FRONTEND, selector: str = "") -> None:
        super().scroll_to_top(timeout=timeout, selector=selector or self.scrollbar_selector)

    def get_initial_and_next_scroll_anchors(self) -> ScrollAnchors:
        return ScrollAnchors(18, 18)

    def get_rendered_column_values(
        self, column_names: list[str] | None = None
    ) -> dict[str, list[str]]:
        transformed_column_names = [
            transform(column) for column in set((column_names or []) + [self.main_field])
        ]
        column_values: dict[str, list[str]] = {column: [] for column in transformed_column_names}
        selectors = [
            getattr(self.item_cls, column).css_selector for column in transformed_column_names
        ]

        rows = self.driver.execute_script(
            """
            const [rowSelector, columnSelectors, mainFieldSelector, duplicateNameSelector] = arguments;
            return Array.from(document.querySelectorAll(rowSelector))
                .map(row => columnSelectors.map(
                    selector => {
                        const element = row.querySelector(selector)?.textContent.trim();
                        if (selector === mainFieldSelector && duplicateNameSelector){
                            return element + (row.querySelector(duplicateNameSelector)?.textContent.trim() ?? "")
                        }
                        return element
                    }
                ))
                .filter(values => values.every(Boolean));
            """,
            self.item_selector_prefix.removesuffix(":nth-of-type"),
            selectors,
            getattr(self.item_cls, self.main_field).css_selector,
            getattr(self.item_cls, self.duplicate_hash_name).css_selector
            if self.duplicate_hash_name
            else "",
        )

        for row in rows:
            for column_name, value in zip(transformed_column_names, row, strict=True):
                column_values[column_name].append(value)
        return column_values

    def scroll_few_screens(self, direction: Literal["up", "down"] = "down", num: int = 3) -> None:
        key = Keys.PAGE_UP if direction == "up" else Keys.PAGE_DOWN
        ActionChains(self.driver).move_to_element(self.data_row_table).perform()
        self.click_on_background()
        for _ in range(num):
            ActionChains(self.driver).key_down(key).key_up(key).perform()

    @repeat_failed(timeout=WAIT_FRONTEND)
    def get_visible_rows_of_columns(
        self, column_names: list[str] | None = None
    ) -> dict[str, list[str]]:
        column_values: dict[str, list[str]] = {
            column: [] for column in [*(column_names or []), self.main_field]
        }

        for row in self.get_all_rendered_items():
            row_values = {column: getattr(row, column) for column in column_values}
            if any(value == "" for value in row_values.values()):
                continue

            for column_name, value in row_values.items():
                column_values[column_name].append(value)

        return column_values

    @repeat_failed(timeout=WAIT_FRONTEND)
    def get_visible_rows_of_single_column(self, column_name: str) -> list[str]:
        return self.get_visible_rows_of_columns([column_name])[column_name]
