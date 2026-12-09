"""Utils and fixtures to facilitate operations on Provider popover popup."""

__author__ = "Michal Stanisz"
__copyright__ = "Copyright (C) 2018 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from selenium.webdriver.common.action_chains import ActionChains

from tests.gui.utils.core.base import PageObject
from tests.gui.utils.core.web_elements import (
    Button,
    Input,
    Label,
    NamedButton,
    TransformedLabel,
    WebElement,
    WebItemsSequence,
)


class Space(PageObject):
    name = id = Label(".space-label")
    support = Label(".space-size")


class PropertyRow(PageObject):
    name = id = TransformedLabel(".property-name")
    copy_to_clipboard = Button(".copy-btn-icon")
    value = Label(".property-value")


class ProviderDetails(PageObject):
    properties = WebItemsSequence(".row-with-text", cls=PropertyRow)


class ProviderMapPopover(PageObject):
    provider_name = id = Label(".provider-label")
    provider_hostname_container = WebElement(".drop-provider-host-container")
    provider_hostname = Input(".provider-host-text")
    copy_hostname = Button(".provider-host-copy-btn-container")
    spaces_list = WebItemsSequence(".spaces-list li.provider-place-drop-space", cls=Space)
    toggle_home_provider = NamedButton(
        ".btn-container .btn-toggle-default", text="Toggle home provider"
    )
    visit_provider = NamedButton(".btn-container .btn-go-to-files", text="Visit provider")

    def click_copy_hostname_icon(self) -> None:
        self.driver.execute_script(
            "arguments[0].scrollIntoView();", self.provider_hostname_container
        )
        ActionChains(self.driver).move_to_element(self.provider_hostname_container).perform()
        self.copy_hostname.click()
