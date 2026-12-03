"""This module contains gherkin steps for group management rest tests in Onezone."""

__author__ = "Michal Stanisz"
__copyright__ = "Copyright (C) 2017 ACK CYFRONET AGH"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import pytest

from onezone_client import GroupApi, UserApi
from onezone_client.rest import ApiException
from tests.gui.utils.text import (
    ELEMENTS_SEQUENCE_PATTERN,
    NUMBERED_ELEMENTS_SEQUENCE_PATTERN,
    parse_elements_sequence,
    parse_numbered_elements_sequence,
)
from tests.mixed.steps.rest.onezone.common import get_group
from tests.mixed.type_definitions import RestOnezoneTmpMemory as TmpMemory
from tests.mixed.utils.common import login_to_oz
from tests.type_definitions import Hosts
from tests.utils.bdd_utils import parsers, wt
from tests.utils.entities_setup.groups import (
    CredentialsLike,
    GroupFinalizerRegistrar,
    _add_user_to_group,
    _create_group,
    _register_group_finalizer,
)
from tests.utils.user_utils import Users


@wt(
    parsers.re(
        rf"(?P<user>\w+) creates groups? "
        rf"(?P<group_list>{ELEMENTS_SEQUENCE_PATTERN}) using REST"
    ),
    converters={
        "group_list": parse_elements_sequence,
    },
)
def create_groups_using_rest_step(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    request: pytest.FixtureRequest,
    admin_credentials: CredentialsLike,
) -> None:
    zone_hostname = hosts["onezone"]["hostname"]
    create_groups_using_rest(
        user,
        users,
        hosts,
        group_list,
        lambda group_id: _register_group_finalizer(
            request, zone_hostname, admin_credentials, group_id
        ),
    )


def create_groups_using_rest(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    register_finalizer: GroupFinalizerRegistrar,
    host: str = "onezone",
) -> None:
    owner = users[user]
    for group_name in group_list:
        group_id = _create_group(
            hosts[host]["hostname"],
            owner.username,
            owner.password,
            group_name,
        )
        register_finalizer(group_id)


@wt(
    parsers.re(
        rf"(?P<user>\w+) sees groups? "
        rf"(?P<group_list>{ELEMENTS_SEQUENCE_PATTERN}) using REST"
    ),
    converters={
        "group_list": parse_elements_sequence,
    },
)
def see_groups_using_rest(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    for group_name in group_list:
        assert get_group(group_name, user_client), f"There is no group named {group_name}"


@wt(
    parsers.re(
        rf"(?P<user>\w+) does not see groups? "
        rf"(?P<group_list>{ELEMENTS_SEQUENCE_PATTERN}) using REST"
    ),
    converters={
        "group_list": parse_elements_sequence,
    },
)
def fail_to_see_groups_using_rest(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    for group_name in group_list:
        try:
            get_group(group_name, user_client)
        except AssertionError:
            continue
        raise AssertionError(f"There is group named {group_name}")


@wt(
    parsers.re(
        rf"(?P<user>\w+) renames groups? "
        rf"(?P<group_list>{ELEMENTS_SEQUENCE_PATTERN}) to "
        rf"(?P<new_names>{ELEMENTS_SEQUENCE_PATTERN}) using REST"
    ),
    converters={
        "group_list": parse_elements_sequence,
        "new_names": parse_elements_sequence,
    },
)
def rename_groups_using_rest(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    new_names: list[str],
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    group_api = GroupApi(user_client)
    for group_name, new_name in zip(group_list, new_names, strict=True):
        group = get_group(group_name, user_client)
        data = {"name": new_name}
        group_api.modify_group(group.group_id, data)


@wt(
    parsers.re(
        rf"(?P<user>\w+) fails to rename groups? "
        rf"(?P<group_list>{ELEMENTS_SEQUENCE_PATTERN}) to "
        rf"(?P<new_names>{ELEMENTS_SEQUENCE_PATTERN}) using REST"
    ),
    converters={
        "group_list": parse_elements_sequence,
        "new_names": parse_elements_sequence,
    },
)
def fail_to_rename_groups_using_rest(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    new_names: list[str],
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    group_api = GroupApi(user_client)
    for group_name, new_name in zip(group_list, new_names, strict=True):
        group = get_group(group_name, user_client)
        data = {"name": new_name}
        with pytest.raises(ApiException):
            group_api.modify_group(group.group_id, data)


@wt(
    parsers.re(
        rf"(?P<user>\w+) fails to remove groups? "
        rf"(?P<group_list>{ELEMENTS_SEQUENCE_PATTERN}) using REST"
    ),
    converters={
        "group_list": parse_elements_sequence,
    },
)
def fail_to_remove_groups_using_rest(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    group_api = GroupApi(user_client)
    for group_name in group_list:
        group = get_group(group_name, user_client)
        with pytest.raises(ApiException):
            group_api.remove_group(group.group_id)


def remove_groups_using_rest(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    group_api = GroupApi(user_client)
    for group_name in group_list:
        group = get_group(group_name, user_client)
        group_api.remove_group(group.group_id)


@wt(
    parsers.re(
        rf"(?P<user>\w+) leaves groups? "
        rf"(?P<group_list>{ELEMENTS_SEQUENCE_PATTERN}) using REST"
    ),
    converters={
        "group_list": parse_elements_sequence,
    },
)
def leave_groups_using_rest(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    user_api = UserApi(user_client)
    for group_name in group_list:
        group = get_group(group_name, user_client)
        user_api.leave_group(group.group_id)


@wt(
    parsers.re(
        rf"(?P<user>\w+) adds groups? "
        rf"(?P<group_list>{NUMBERED_ELEMENTS_SEQUENCE_PATTERN}) as subgroup"
        r' to group "(?P<parent>.*)" using REST'
    ),
    converters={
        "group_list": parse_numbered_elements_sequence,
    },
)
@wt(
    parsers.re(
        rf"(?P<user>\w+) adds groups? "
        rf"(?P<group_list>{ELEMENTS_SEQUENCE_PATTERN}) as subgroup"
        r' to group "(?P<parent>.*)" using REST'
    ),
    converters={
        "group_list": parse_elements_sequence,
    },
)
def add_subgroups_using_rest(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    parent: str,
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    group_api = GroupApi(user_client)
    for group_name in group_list:
        parent_id = get_group(parent, user_client).group_id
        child_id = get_group(group_name, user_client).group_id
        token = group_api.create_child_group_token(parent_id)
        group_api.join_parent_group(child_id, data=token)


@wt(
    parsers.re(
        rf"(?P<creator>[\w-]+) creates groups? "
        rf"(?P<group_list>{NUMBERED_ELEMENTS_SEQUENCE_PATTERN}), adds "
        r"(?P<member>[\w-]+) to them and adds them as subgroups "
        r'to group "(?P<parent>.*)" using REST'
    ),
    converters={
        "group_list": parse_numbered_elements_sequence,
    },
)
def create_groups_with_member_as_subgroups_using_rest(
    creator: str,
    member: str,
    group_list: list[str],
    parent: str,
    users: Users,
    hosts: Hosts,
    request: pytest.FixtureRequest,
    admin_credentials: CredentialsLike,
    host: str = "onezone",
) -> None:
    zone_hostname = hosts[host]["hostname"]
    creator_credentials = users[creator]
    group_ids: list[str] = []

    for group_name in group_list:
        group_id = _create_group(
            zone_hostname,
            creator_credentials.username,
            creator_credentials.password,
            group_name,
        )
        _register_group_finalizer(request, zone_hostname, admin_credentials, group_id)
        group_ids.append(group_id)

    if member != creator:
        for group_id in group_ids:
            _add_user_to_group(
                zone_hostname,
                admin_credentials,
                group_id,
                users[member].user_id,
                privileges=None,
            )

    creator_client = login_to_oz(
        creator,
        creator_credentials.password,
        zone_hostname,
    )
    group_api = GroupApi(creator_client)
    parent_id = get_group(parent, creator_client).group_id
    for group_id in group_ids:
        token = group_api.create_child_group_token(parent_id)
        group_api.join_parent_group(group_id, data=token)


def fail_to_add_subgroups_using_rest(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    parent: str,
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    group_api = GroupApi(user_client)
    for group_name in group_list:
        parent_id = get_group(parent, user_client).group_id
        child_id = get_group(group_name, user_client).group_id
        token = group_api.create_child_group_token(parent_id)
        with pytest.raises(ApiException):
            group_api.join_parent_group(child_id, data=token)


@wt(
    parsers.re(
        r"(?P<user1>\w+) invites (?P<user2>\w+) to join group"
        r' "(?P<group_name>.*)" using REST'
    )
)
def create_group_token_using_rest(
    user1: str,
    user2: str,
    group_name: str,
    tmp_memory: TmpMemory,
    users: Users,
    hosts: Hosts,
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user1, users[user1].password, hosts[host]["hostname"])
    group = get_group(group_name, user_client)
    group_api = GroupApi(user_client)
    token = group_api.create_user_group_invite_token(group.group_id)
    tmp_memory[user2]["mailbox"]["token"] = token.token


@wt(parsers.re(r"(?P<user>\w+) joins group he was invited to using REST"))
def join_group_using_rest(
    user: str,
    tmp_memory: TmpMemory,
    hosts: Hosts,
    users: Users,
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    data = {"token": tmp_memory[user]["mailbox"]["token"]}
    UserApi(user_client).join_group(data)


@wt(
    parsers.re(
        rf"(?P<user>\w+) using REST sees that users? "
        rf"(?P<user_list>{ELEMENTS_SEQUENCE_PATTERN}) belongs? to groups? "
        rf"(?P<group_list>{ELEMENTS_SEQUENCE_PATTERN})"
    ),
    converters={
        "group_list": parse_elements_sequence,
        "user_list": parse_elements_sequence,
    },
)
def assert_users_in_groups_using_rest(
    user: str,
    user_list: list[str],
    group_list: list[str],
    users: Users,
    hosts: Hosts,
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    group_api = GroupApi(user_client)
    for group_name in group_list:
        group = get_group(group_name, user_client)
        users_id = group_api.list_group_users(group.group_id).users

        for user_name in user_list:
            assert users[user_name].user_id in users_id


@wt(
    parsers.re(
        rf"(?P<user>\w+) sees groups? "
        rf"(?P<group_list>{ELEMENTS_SEQUENCE_PATTERN}) as subgroup"
        r' to group "(?P<parent>.*)" using REST'
    ),
    converters={
        "group_list": parse_elements_sequence,
    },
)
def assert_subgroups_using_rest(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    parent: str,
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    group_api = GroupApi(user_client)
    subgroups = group_api.list_child_groups(get_group(parent, user_client).group_id)
    subgroups_names = [group.name for group in [group_api.get_group(g) for g in subgroups.groups]]
    for child in group_list:
        assert child in subgroups_names


@wt(
    parsers.re(
        rf"(?P<user>\w+) removes groups? "
        rf"(?P<group_list>{ELEMENTS_SEQUENCE_PATTERN}) as "
        r'subgroup of group "(?P<parent_name>.*)" using REST'
    ),
    converters={
        "group_list": parse_elements_sequence,
    },
)
def remove_subgroups_using_rest(
    user: str,
    users: Users,
    hosts: Hosts,
    group_list: list[str],
    parent_name: str,
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    group_api = GroupApi(user_client)
    parent = get_group(parent_name, user_client)
    for group_name in group_list:
        group = get_group(group_name, user_client)
        group_api.remove_child_group(parent.group_id, group.group_id)


@wt(
    parsers.re(
        rf"(?P<user>\w+) fails to see groups? "
        rf"(?P<group_list>{ELEMENTS_SEQUENCE_PATTERN}) as "
        r'subgroup to group "(?P<parent>.*)" using REST'
    ),
    converters={
        "group_list": parse_elements_sequence,
    },
)
def fail_to_see_subgroups_using_rest(
    user: str,
    users: Users,
    group_list: list[str],
    parent: str,
    hosts: Hosts,
    host: str = "onezone",
) -> None:
    user_client = login_to_oz(user, users[user].password, hosts[host]["hostname"])
    group_api = GroupApi(user_client)
    subgroups = group_api.list_child_groups(get_group(parent, user_client).group_id)
    subgroups_names = [group.name for group in [group_api.get_group(g) for g in subgroups.groups]]
    for child in group_list:
        assert child not in subgroups_names
