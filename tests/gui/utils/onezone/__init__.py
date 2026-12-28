"""Utils and fixtures to facilitate operations on Onezone web GUI."""

__author__ = "Bartosz Walkowicz Michal Stanisz Jakub Karczewski Mateusz Zajac"
__copyright__ = "Copyright (C) 2017-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from typing import ClassVar, Literal, TypeVar, get_args

from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement as SeleniumWebElement
from selenium.webdriver.support.ui import WebDriverWait

from tests.gui.type_definitions import PageName
from tests.gui.utils.common.popups import Popups
from tests.gui.utils.core.base import PageObject
from tests.gui.utils.core.web_elements import (
    Button,
    Label,
    WebElement,
    WebElementsSequence,
    WebItem,
)
from tests.gui.utils.generic import perform_action
from tests.gui.utils.onezone.generic_page import GenericPage, SidebarPanelPage
from tests.gui.utils.web_elem_utils import hover_and_click
from tests.utils.entities_setup.spaces import WAIT_FRONTEND
from tests.utils.utils import element_has_class, repeat_failed

from .automation_page import AutomationPage
from .clusters_page import ClustersPage
from .data_page import DataPage
from .discovery_page import DiscoveryPage
from .groups.groups_page import GroupsPage
from .manage_account_page import ManageAccountPage
from .providers_page import ProvidersPage
from .shares_page import SharesPage
from .tokens_page import TokensPage
from .uploads_page import UploadsPage

PageT = TypeVar("PageT", bound=GenericPage)
type PanelState = Literal["disabled", "active", "selected"]


class SidebarPanel(PageObject):
    panel_id_by_page_class: ClassVar[dict[type[SidebarPanelPage], int]] = {
        DataPage: 0,
        SharesPage: 1,
        ProvidersPage: 2,
        GroupsPage: 3,
        TokensPage: 4,
        DiscoveryPage: 5,
        AutomationPage: 6,
        ClustersPage: 7,
    }

    data = Button(".oneicon-browser-directory")
    shares = Button(".oneicon-browser-share")
    providers = Button(".oneicon-provider")
    groups = Button(".oneicon-groups")
    tokens = Button(".oneicon-tokens")
    discovery = Button(".oneicon-light-bulb")
    automation = Button(".oneicon-atm-inventory")
    clusters = Button(".oneicon-cluster")

    @classmethod
    def get_page_class(cls, page_name: PageName) -> type[SidebarPanelPage]:
        expected_name = "clusters" if page_name == "cluster" else page_name
        for page_cls in cls.panel_id_by_page_class:
            if page_cls.panel_name == expected_name:
                return page_cls
        raise KeyError(page_name)

    @classmethod
    def get_panel_id(cls, panel_name: PageName) -> int:
        return SidebarPanel.panel_id_by_page_class[cls.get_page_class(panel_name)]


class SidebarAccount(PageObject):
    uploads = Button(".oneicon-browser-upload")
    profile = Button(".user-account-button-main .user-profile-icon")


class OZLoggedIn:
    sidebar_panel_icons = WebItem(".main-menu-column .row-main-menu", cls=SidebarPanel)
    sidebar_account_icons = WebItem(".row-account-button", cls=SidebarAccount)

    _atlas = WebElement(".onezone-atlas")
    _sidebar_menu = WebElement(".main-menu-column")
    _panels = WebElementsSequence(".main-menu-content li.main-menu-item")
    _profile = WebElement(".app-layout")

    uploads_web_elem = WebElement(".main-menu-column .main-menu-upload-item")
    provider_alert_message = Label(".content-info-content-container .text-center")
    profile_username = Label(".main-menu-column .user-account-button-username")

    def __init__(self, driver: WebDriver) -> None:
        self.web_elem = self.driver = driver

    def __str__(self) -> str:
        return "Onezone page"

    def is_sidebar_not_loaded(self) -> bool:
        return not self.web_elem.find_elements(
            By.CSS_SELECTOR, OZLoggedIn._sidebar_menu.css_selector
        )

    def is_given_panel_in_state(self, panel_name: PageName, panel_state: PanelState) -> bool:
        panel_id = SidebarPanel.get_panel_id(panel_name)

        def find_panel(_: WebDriver) -> SeleniumWebElement | Literal[False]:
            panels = self._panels
            return panels[panel_id] if panel_id < len(panels) else False

        panel = WebDriverWait(self.web_elem, WAIT_FRONTEND).until(
            find_panel, message=f"Onezone sidebar panel {panel_name!r} did not load"
        )
        return element_has_class(panel, panel_state)

    def is_any_panel_in_state(self, panel_state: PanelState) -> bool:
        return any(element_has_class(panel, panel_state) for panel in self._panels)

    def is_panel_menu_expanded(self) -> bool:
        return self._panels[0].text.strip() == "DATA"

    @repeat_failed(timeout=WAIT_FRONTEND)
    def click_on_sidebar_menu_panel(self, panel_name: PageName) -> None:
        panel_id = SidebarPanel.get_panel_id(panel_name)
        self._panels[panel_id].click()

    def _wait_for_panel_to_expand(self) -> None:
        WebDriverWait(self.web_elem, WAIT_FRONTEND).until(
            lambda _: self.is_panel_menu_expanded(),
            message="did not manage to expand main panel",
        )

    def expand_panel_if_needed(self) -> None:
        if self.is_panel_menu_expanded():
            return
        ActionChains(self.web_elem).move_to_element(self._sidebar_menu).perform()
        self._wait_for_panel_to_expand()

    def open_panel(
        self, page_cls: type[SidebarPanelPage | UploadsPage | ManageAccountPage]
    ) -> None:

        if issubclass(page_cls, SidebarPanelPage):
            panel_name = page_cls.panel_name

            if self.is_given_panel_in_state(panel_name, "selected"):
                return
            if not self.is_any_panel_in_state("selected") and self.is_given_panel_in_state(
                panel_name, "active"
            ):
                return

            self.click_on_sidebar_menu_panel(panel_name)

        elif page_cls is ManageAccountPage:
            self.expand_panel_if_needed()
            hover_and_click(self.web_elem, self.sidebar_account_icons.profile.web_elem)
            perform_action(Popups(self.web_elem).user_account_menu.options["Manage account"].click)

        elif page_cls is UploadsPage:
            self.sidebar_account_icons.uploads.click()

    @property
    def data(self) -> DataPage:
        return DataPage(self.web_elem, self.web_elem, parent=self)

    @property
    def shares(self) -> SharesPage:
        return SharesPage(self.web_elem, self.web_elem, parent=self)

    @property
    def providers(self) -> ProvidersPage:
        return ProvidersPage(self.web_elem, self.web_elem, parent=self)

    @property
    def groups(self) -> GroupsPage:
        return GroupsPage(self.web_elem, self.web_elem, parent=self)

    @property
    def tokens(self) -> TokensPage:
        return TokensPage(self.web_elem, self.web_elem, parent=self)

    @property
    def discovery(self) -> DiscoveryPage:
        return DiscoveryPage(self.web_elem, self.web_elem, parent=self)

    @property
    def automation(self) -> AutomationPage:
        return AutomationPage(self.web_elem, self.web_elem, parent=self)

    @property
    def clusters(self) -> ClustersPage:
        return ClustersPage(self.web_elem, self.web_elem, parent=self)

    @property
    def cluster(self) -> ClustersPage:
        return self.clusters

    @property
    def profile(self) -> ManageAccountPage:
        return ManageAccountPage(self.web_elem, self._profile, parent=self)

    @property
    def uploads(self) -> UploadsPage:
        return UploadsPage(self.web_elem, self.web_elem, parent=self)
