"""Meta-steps for managing automation inventory members in the Onezone GUI."""

__author__ = "Jakub Karczewski"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from tests.gui.steps.common.copy_paste import send_copied_item_to_other_users
from tests.gui.steps.modals.modal import close_modal
from tests.gui.steps.onezone.automation.automation_basic import go_to_inventory_subpage
from tests.gui.steps.onezone.members import (
    click_on_option_in_members_list_menu,
    copy_token_from_modal,
)
from tests.gui.type_definitions import Clipboard, TmpMemory
from tests.type_definitions import SeleniumDrivers
from tests.utils.bdd_utils import parsers, wt


@wt(
    parsers.parse(
        'user of {browser_id} sends a group invitation token for inventory "{inventory}" '
        "to user of {receiver}"
    )
)
def send_inventory_group_invitation_token(
    selenium: SeleniumDrivers,
    browser_id: str,
    inventory: str,
    receiver: str,
    tmp_memory: TmpMemory,
    displays: dict[str, str],
    clipboard: Clipboard,
) -> None:
    go_to_inventory_subpage(selenium, browser_id, inventory, "members", tmp_memory)
    click_on_option_in_members_list_menu(
        selenium, browser_id, "Invite group using token", "automation", "groups"
    )
    copy_token_from_modal(selenium, browser_id)
    close_modal(selenium, browser_id, "Invite using token")
    send_copied_item_to_other_users(
        browser_id, "token", [receiver], tmp_memory, displays, clipboard
    )
