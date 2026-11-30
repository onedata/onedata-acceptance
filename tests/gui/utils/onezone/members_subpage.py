"""Utils to facilitate operations on groups members
subpage page in Onezone gui"""

__author__ = "Lukasz Niemiec"
__copyright__ = "Copyright (C) 2018 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"


from selenium.common.exceptions import (
    ElementClickInterceptedException,
    ElementNotInteractableException,
    NoSuchElementException,
)
from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver

from tests.gui.constants import WAIT_FRONTEND
from tests.gui.utils.common.common import Toggle
from tests.gui.utils.common.privilege_tree import PrivilegeTree
from tests.gui.utils.core.base import PageObject
from tests.gui.utils.core.web_elements import (
    Button,
    Input,
    Label,
    NamedButton,
    WebElement,
    WebElementsSequence,
    WebItem,
    WebItemsSequence,
)
from tests.gui.utils.core.web_objects import ButtonPageObject
from tests.utils.utils import element_has_class, repeat_failed


class MembersHeaderRow(PageObject):
    checkbox = Button("div.one-checkbox")
    search_bar = Input("input.form-control")
    menu_button = Button("li.list-header-row .collapsible-toolbar-toggle.btn-menu-toggle")


class MembersItemHeader(PageObject):
    checkbox = Button("div.item-checkbox")
    user = WebElement(".header-content-container")
    menu_button = Button(".collapsible-toolbar-toggle")
    save_button = NamedButton(".save-btn", text="Save")
    discard_button = NamedButton(".discard-btn", text="Discard changes")

    def click(self) -> None:
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});",
            self.web_elem,
        )
        super().click()

    @repeat_failed(timeout=WAIT_FRONTEND)
    def click_menu(self, driver: WebDriver) -> None:
        ActionChains(driver).move_to_element(self.user).perform()
        self.menu_button.click()


class MembersItemRow(PageObject):
    header = WebItem(".list-header-row", cls=MembersItemHeader)
    name = id = Label(".record-name-general", scroll=False)
    privilege_tree = WebItem(".table-privileges", cls=PrivilegeTree)
    forbidden_alert = WebElement(".alert.forbidden")
    status_labels = WebElementsSequence(".label")
    ownership_warning = WebElement(".privileges-of-owner-warning")

    member = WebElement(".list-header-row")
    member_menu_button = WebElement(".collapsible-toolbar-toggle")

    def click_member_menu_button(self, driver: WebDriver) -> None:
        ActionChains(driver).move_to_element(self.member).perform()
        self.member_menu_button.click()

    def are_privileges_visible(self) -> PageObject | bool:
        try:
            return self.privilege_tree
        except NoSuchElementException:
            return False

    def has_status_label(self, name: str) -> bool:
        return any(x.text == name for x in self.status_labels)

    def is_opened(self) -> bool:
        return element_has_class(self.web_elem, "active")


class PagesControl(PageObject):
    first_page = Button(".pages-control-first-page-btn")
    last_page = Button(".pages-control-last-page-btn")
    next_page = Button(".pages-control-next-page-btn")
    prev_page = Button(".pages-control-prev-page-btn")

    _current_page = Label(".pages-control-current-page", scroll=False)
    _pages_count = Label(".pages-control-pages-count-number", scroll=False)

    @property
    def current_page(self) -> int:
        return int(self._current_page)

    @property
    def pages_count(self) -> int:
        return int(self._pages_count)


class MembersList(PageObject):
    header = WebItem("li.list-header-row", cls=MembersHeaderRow)
    items = WebItemsSequence(".one-collapsible-list-item", cls=MembersItemRow)
    generate_token = NamedButton("a", text="generate an invitation token")
    pages_control = WebItem(".pages-control", cls=PagesControl, scroll=False)

    @repeat_failed(timeout=WAIT_FRONTEND)
    def get_visible_members(self) -> list[MembersItemRow]:
        return [member for member in self.items if member.name]

    def get_visible_member_names(self) -> list[str]:
        return [member.name for member in self.get_visible_members()]


class MembershipElement(PageObject):
    name = id = Label(".record-name-general")


class MembershipRelation(PageObject):
    line = id = WebElement(".line")
    relation_menu_button = Button(".actions-trigger")

    def click_relation_menu_button(self, driver: WebDriver) -> None:
        ActionChains(driver).move_to_element(self.line).perform()
        self.relation_menu_button.click()


class MembershipRow(PageObject):
    name = id = Label("div")
    clickable_name = WebElement("div")
    elements = WebItemsSequence(".membership-row-element.membership-block", cls=MembershipElement)
    relations = WebItemsSequence(
        ".membership-row-element.membership-relation", cls=MembershipRelation
    )


class InvitationTokenArea(PageObject):
    token = Input("textarea")
    copy = NamedButton("button", text="Copy")
    generate = Button(".btn-get-token")
    close = Button(".oneicon-close")


class MembersSubpageHeader(PageObject):
    page_name = Label(".one-label")
    bulk_edit_button = Button(".btn-toolbar .one-button")
    direct_members_only = Toggle(".show-only-direct")


class MembersPage(PageObject):
    subpage_header = WebItem(".header-row .with-menu", cls=MembersSubpageHeader)
    groups = WebItem(".group-list", cls=MembersList)
    users = WebItem(".user-list", cls=MembersList)

    lack_groups_view_privileges = WebElement(".row:not(.user-list-row) > .alert")
    lack_users_view_privileges = WebElement(".row.user-list-row .alert")

    token = WebItem(".invitation-token-presenter", cls=InvitationTokenArea)
    memberships_limit_info = Label(".membership-row.limit-info")
    memberships = WebItemsSequence(".membership-visualiser .membership-row", cls=MembershipRow)

    forbidden_alert = WebElement(".alert.forbidden")
    open_in_onezone = Button(".manage-via-onezone")

    direct_users_number = Label(".direct-users-number")
    direct_groups_number = Label(".direct-groups-number")
    effective_users_number = Label(".effective-users-number")
    effective_groups_number = Label(".effective-groups-number")

    @property
    def bulk_edit_button(self) -> ButtonPageObject:
        return self.subpage_header.bulk_edit_button

    def close_member(self, driver: WebDriver) -> None:
        driver.execute_script("window.scrollBy(0,0)")
        try:
            element = driver.find_element(
                By.CSS_SELECTOR,
                ".member-item .one-collapsible-list-item-header.opened",
            )
            element.click()
        except NoSuchElementException:
            pass
        except (
            ElementClickInterceptedException,
            ElementNotInteractableException,
        ):
            driver.execute_script("arguments[0].click();", element)
