"""
Definitions of fixtures used in mixed tests using different clients.
"""

__author__ = "Michal Stanisz"
__copyright__ = "Copyright (C) 2017 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

# Register this fixture locally so it overrides the shared fixture in tests/conftest.py.
from tests.gui.conftest import capabilities  # noqa: F401

pytest_plugins = "tests.gui.conftest"
