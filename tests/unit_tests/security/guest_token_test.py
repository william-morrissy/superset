# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.

from superset.security.guest_token import (
    GuestToken,
    GuestTokenResourceType,
    GuestUser,
)


def _make_token(**overrides: object) -> GuestToken:
    base: GuestToken = {
        "iat": 1000.0,
        "exp": 2000.0,
        "user": {"username": "embed_user", "first_name": "Embed", "last_name": "User"},
        "resources": [{"type": GuestTokenResourceType.DASHBOARD, "id": "abc123"}],
        "rls_rules": [],
    }
    base.update(overrides)  # type: ignore
    return base


def test_guest_user_is_authenticated() -> None:
    """GuestUser.is_authenticated returns True."""
    user = GuestUser(token=_make_token(), roles=[])
    assert user.is_authenticated is True


def test_guest_user_is_not_anonymous() -> None:
    """GuestUser.is_anonymous returns False so it is not treated as Public."""
    user = GuestUser(token=_make_token(), roles=[])
    assert user.is_anonymous is False


def test_guest_user_is_active() -> None:
    """GuestUser.active / is_active are both True."""
    user = GuestUser(token=_make_token(), roles=[])
    assert user.active is True
    assert user.is_active is True


def test_guest_user_is_guest_user_flag() -> None:
    """GuestUser has is_guest_user set to True."""
    user = GuestUser(token=_make_token(), roles=[])
    assert user.is_guest_user is True


def test_guest_user_attributes_from_token() -> None:
    """GuestUser extracts username, first_name, last_name from token."""
    user = GuestUser(token=_make_token(), roles=[])
    assert user.username == "embed_user"
    assert user.first_name == "Embed"
    assert user.last_name == "User"


def test_guest_user_default_attributes_when_missing() -> None:
    """GuestUser falls back to defaults when user fields are missing."""
    token = _make_token()
    token["user"] = {}
    user = GuestUser(token=token, roles=[])
    assert user.username == "guest_user"
    assert user.first_name == "Guest"
    assert user.last_name == "User"


def test_guest_user_resources_from_token() -> None:
    """GuestUser exposes the resources list from the token."""
    token = _make_token()
    user = GuestUser(token=token, roles=[])
    assert len(user.resources) == 1
    assert user.resources[0]["type"] == GuestTokenResourceType.DASHBOARD
    assert user.resources[0]["id"] == "abc123"


def test_guest_user_rls_from_token() -> None:
    """GuestUser exposes the rls_rules from the token."""
    token = _make_token()
    token["rls_rules"] = [{"clause": "org_id = 1", "dataset": None}]
    user = GuestUser(token=token, roles=[])
    assert len(user.rls) == 1
    assert user.rls[0]["clause"] == "org_id = 1"


def test_guest_user_rls_empty_when_missing_key() -> None:
    """GuestUser.rls defaults to empty when rls_rules key is absent."""
    token = _make_token()
    del token["rls_rules"]  # type: ignore
    user = GuestUser(token=token, roles=[])
    assert user.rls == []


def test_guest_user_empty_groups() -> None:
    """GuestUser always has an empty groups list."""
    user = GuestUser(token=_make_token(), roles=[])
    assert user.groups == []


def test_guest_token_resource_type_values() -> None:
    """GuestTokenResourceType enum has the expected value."""
    assert GuestTokenResourceType.DASHBOARD.value == "dashboard"
