"""Test suite for REST api operation in automation inventories and their memberships"""

__author__ = "Jakub Karczewski"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import pytest
from pytest_bdd import scenarios

from tests.gui.meta_steps.onezone.automation.inventory_members import *
from tests.gui.meta_steps.onezone.members import *
from tests.gui.meta_steps.onezone.tokens import *
from tests.gui.steps.common.browser_creation import *
from tests.gui.steps.common.copy_paste import *
from tests.gui.steps.common.login import *
from tests.gui.steps.common.url import *
from tests.gui.steps.modals.modal import *
from tests.gui.steps.onezone.automation.automation_basic import *
from tests.gui.steps.onezone.members import *
from tests.mixed.steps.rest.onezone.group_management import *
from tests.utils.entities_setup.groups import *
from tests.utils.entities_setup.inventory import *
from tests.utils.entities_setup.spaces import *
from tests.utils.entities_setup.users import *


@pytest.fixture(scope="module")
def screens() -> list[int]:
    return [0, 1]


scenarios("../features/onezone/atm_inventories_many_groups.feature")
