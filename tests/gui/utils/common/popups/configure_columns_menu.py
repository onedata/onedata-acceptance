"""Utils and fixtures to facilitate operations in configure
columns menu popup.
"""

from selenium.webdriver import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver

from tests.gui.utils.core.base import PageObject
from tests.gui.utils.core.web_elements import (
    Button,
    NamedButton,
    TransformedLabel,
    WebElement,
    WebItem,
    WebItemsSequence,
)
from tests.gui.utils.web_elem_utils import hover_and_click
from tests.utils.utils import element_has_class

__author__ = "Wojciech Szmelich"
__copyright__ = "Copyright (C) 2023 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"


class ColumnOption(PageObject):
    name = id = TransformedLabel(".column-name-label .truncate")
    checkbox = WebElement(".filter-column-checkbox")
    modify_column_icon = Button(".modify-column .oneicon-browser-rename")
    remove_column_icon = Button(".remove-column .oneicon-close")

    def is_selected(self) -> bool:
        return element_has_class(self.checkbox, "checked")

    def select(self) -> None:
        if not self.is_selected():
            self.checkbox.click()

    def unselect(self) -> None:
        if self.is_selected():
            self.checkbox.click()

    def hover_to_button_and_click(self, button_type: str, driver: WebDriver) -> None:
        btn = getattr(self, f"{button_type}_column_icon")
        hover_and_click(driver, btn)


class XattrColumnEditor(PageObject):
    enter_an_xattr_key = WebElement(
        ".autocomplete-dropdown-field-trigger .ember-power-select-search-input"
    )

    def clear_actual_key(self) -> None:
        self.enter_an_xattr_key.send_keys(Keys.CONTROL, "a")
        self.enter_an_xattr_key.send_keys(Keys.BACKSPACE)

    create = NamedButton(".edit-column-btn", text="Create")
    apply_changes = NamedButton(".edit-column-btn", text="Apply")

    column_label = WebElement(".columnLabel-field input")


class JsonMode(PageObject):
    whole_document = Button(".clickable.option-all .one-way-radio-control")
    extract_key = Button(".clickable.option-key .one-way-radio-control")
    query = Button(".clickable.option-query .one-way-radio-control")


class JsonColumnEditor(PageObject):
    json_key = WebElement(".autocomplete-dropdown-field-trigger")
    column_label = WebElement(".columnLabel-field input")
    query = WebElement(".jsonQuery-field input")

    choose_mode = WebItem(".jsonType-field.field-edit-mode", cls=JsonMode)
    create = NamedButton(".edit-column-btn", text="Create")
    apply_changes = NamedButton(".edit-column-btn", text="Apply")

    def clear_actual_key(self, driver: WebDriver) -> None:
        ActionChains(driver).key_down(Keys.CONTROL).send_keys("a").key_up(Keys.CONTROL).key_down(
            Keys.BACKSPACE
        ).perform()
        # Using send_keys(Keys.CONTROL, "a", Keys.BACKSPACE) does not work reliably
        # in this case, so ActionChains are used instead.


class ConfigureColumnsMenu(PageObject):
    columns = WebItemsSequence(".column-item", cls=ColumnOption)
    new_column_button = Button(".new-column-item")

    choose_xattr = Button(".clickable.option-xattr")
    choose_json = Button(".clickable.option-json")

    xattr_column_editor = WebItem(".column-editor", cls=XattrColumnEditor)
    json_column_editor = WebItem(".column-editor", cls=JsonColumnEditor)
