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

# pylint: disable=invalid-name, unused-argument, redefined-outer-name

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from flask_appbuilder.security.sqla.models import PermissionView, Role, User
from flask_login import AnonymousUserMixin
from pytest_mock import MockerFixture

from superset.errors import SupersetErrorType
from superset.exceptions import SupersetSecurityException
from superset.extensions import appbuilder
from superset.security.guest_token import (
    GuestToken,
    GuestTokenResourceType,
    GuestUser,
)
from superset.security.manager import (
    freeze_value,
    SupersetSecurityManager,
)
from superset.sql.parse import Table

# ---------------------------------------------------------------------------
# freeze_value
# ---------------------------------------------------------------------------


def test_freeze_value_sorts_dict_keys() -> None:
    """freeze_value produces a deterministic JSON string with sorted keys."""
    assert freeze_value({"b": 2, "a": 1}) == '{"a": 1, "b": 2}'


def test_freeze_value_with_nested_dicts() -> None:
    """freeze_value recurses into nested dicts and sorts keys."""
    result = freeze_value({"z": {"b": 2, "a": 1}})
    assert '"a": 1' in result
    assert '"z"' in result


def test_freeze_value_with_list() -> None:
    """freeze_value serializes a list."""
    assert freeze_value([3, 1, 2]) == "[3, 1, 2]"


def test_freeze_value_with_string() -> None:
    """freeze_value serializes a plain string."""
    assert freeze_value("hello") == '"hello"'


# ---------------------------------------------------------------------------
# Static permission helpers
# ---------------------------------------------------------------------------


def test_get_database_perm() -> None:
    """get_database_perm returns '[name].(id:N)' format."""
    assert SupersetSecurityManager.get_database_perm(42, "my_db") == "[my_db].(id:42)"


def test_get_dataset_perm() -> None:
    """get_dataset_perm returns '[db].[table](id:N)' format."""
    assert (
        SupersetSecurityManager.get_dataset_perm(7, "my_table", "my_db")
        == "[my_db].[my_table](id:7)"
    )


# ---------------------------------------------------------------------------
# Error object / message helpers
# ---------------------------------------------------------------------------


def test_get_dashboard_access_error_object(app_context: None) -> None:
    """get_dashboard_access_error_object returns the right error type."""
    sm = SupersetSecurityManager(appbuilder)
    dashboard = MagicMock()
    err = sm.get_dashboard_access_error_object(dashboard)
    assert err.error_type == SupersetErrorType.DASHBOARD_SECURITY_ACCESS_ERROR
    assert "access" in err.message.lower()


def test_get_chart_access_error_object(app_context: None) -> None:
    """get_chart_access_error_object returns the right error type."""
    sm = SupersetSecurityManager(appbuilder)
    chart = MagicMock()
    err = sm.get_chart_access_error_object(chart)
    assert err.error_type == SupersetErrorType.CHART_SECURITY_ACCESS_ERROR
    assert "access" in err.message.lower()


def test_get_table_access_error_msg(app_context: None) -> None:
    """get_table_access_error_msg includes quoted table names."""
    sm = SupersetSecurityManager(appbuilder)
    tables = {Table("users", "public", None)}
    msg = sm.get_table_access_error_msg(tables)
    assert "`public.users`" in msg
    assert "all_database_access" in msg


def test_get_table_access_error_msg_multiple_tables(app_context: None) -> None:
    """get_table_access_error_msg lists multiple tables."""
    sm = SupersetSecurityManager(appbuilder)
    tables = {Table("t1", "s1", None), Table("t2", "s2", None)}
    msg = sm.get_table_access_error_msg(tables)
    assert "all_datasource_access" in msg


def test_get_table_access_error_object(
    app_context: None, mocker: MockerFixture
) -> None:
    """get_table_access_error_object returns a SupersetError with table info."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "get_table_access_link", return_value=None)
    tables = {Table("events", "analytics", None)}
    err = sm.get_table_access_error_object(tables)
    assert err.error_type == SupersetErrorType.TABLE_SECURITY_ACCESS_ERROR
    assert err.extra is not None
    assert "events" in str(err.extra.get("tables"))


def test_get_table_access_link(app_context: None, mocker: MockerFixture) -> None:
    """get_table_access_link reads PERMISSION_INSTRUCTIONS_LINK config."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch(
        "superset.security.manager.get_conf",
        return_value={"PERMISSION_INSTRUCTIONS_LINK": "https://example.com/access"},
    )
    tables = {Table("t", "s", None)}
    assert sm.get_table_access_link(tables) == "https://example.com/access"


def test_get_table_access_link_missing(
    app_context: None, mocker: MockerFixture
) -> None:
    """get_table_access_link returns None when config key is absent."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch(
        "superset.security.manager.get_conf",
        return_value={},
    )
    assert sm.get_table_access_link(set()) is None


# ---------------------------------------------------------------------------
# can_access / can_access_all_*
# ---------------------------------------------------------------------------


def test_can_access_anonymous_user_public(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access checks is_item_public for anonymous users."""
    sm = SupersetSecurityManager(appbuilder)
    anon = AnonymousUserMixin()
    mocker.patch("superset.security.manager.g", user=anon)
    mock_is_public = mocker.patch.object(sm, "is_item_public", return_value=True)
    assert sm.can_access("can_read", "SomeView") is True
    mock_is_public.assert_called_once_with("can_read", "SomeView")


def test_can_access_anonymous_user_private(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access returns False for anonymous user on non-public resource."""
    sm = SupersetSecurityManager(appbuilder)
    anon = AnonymousUserMixin()
    mocker.patch("superset.security.manager.g", user=anon)
    mocker.patch.object(sm, "is_item_public", return_value=False)
    assert sm.can_access("can_write", "SecretView") is False


def test_can_access_authenticated_user(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access delegates to _has_view_access for authenticated users."""
    sm = SupersetSecurityManager(appbuilder)
    user = MagicMock(spec=User)
    user.is_anonymous = False
    mocker.patch("superset.security.manager.g", user=user)
    mocker.patch.object(sm, "_has_view_access", return_value=True)
    assert sm.can_access("can_list", "DashboardView") is True


def test_can_access_all_queries(mocker: MockerFixture, app_context: None) -> None:
    """can_access_all_queries delegates to can_access with correct args."""
    sm = SupersetSecurityManager(appbuilder)
    mock_can_access = mocker.patch.object(sm, "can_access", return_value=True)
    assert sm.can_access_all_queries() is True
    mock_can_access.assert_called_with("all_query_access", "all_query_access")


def test_can_access_all_datasources_via_databases(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access_all_datasources returns True when all_database_access."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_databases", return_value=True)
    assert sm.can_access_all_datasources() is True


def test_can_access_all_datasources_via_datasource_perm(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access_all_datasources returns True via all_datasource_access."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_databases", return_value=False)
    mocker.patch.object(
        sm, "can_access", side_effect=lambda p, v: p == "all_datasource_access"
    )
    assert sm.can_access_all_datasources() is True


def test_can_access_all_databases(mocker: MockerFixture, app_context: None) -> None:
    """can_access_all_databases delegates to can_access."""
    sm = SupersetSecurityManager(appbuilder)
    mock_can_access = mocker.patch.object(sm, "can_access", return_value=False)
    assert sm.can_access_all_databases() is False
    mock_can_access.assert_called_with("all_database_access", "all_database_access")


# ---------------------------------------------------------------------------
# can_access_database
# ---------------------------------------------------------------------------


def test_can_access_database_via_all_datasources(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access_database returns True if user has all_datasource_access."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_datasources", return_value=True)
    database = MagicMock()
    assert sm.can_access_database(database) is True


def test_can_access_database_via_database_perm(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access_database falls through to database-level permission."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_datasources", return_value=False)
    mocker.patch.object(sm, "can_access_all_databases", return_value=False)
    database = MagicMock()
    database.perm = "[test_db].(id:1)"
    mocker.patch.object(
        sm,
        "can_access",
        side_effect=lambda p, v: p == "database_access" and v == "[test_db].(id:1)",
    )
    assert sm.can_access_database(database) is True


def test_can_access_database_denied(mocker: MockerFixture, app_context: None) -> None:
    """can_access_database returns False when all checks fail."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_datasources", return_value=False)
    mocker.patch.object(sm, "can_access_all_databases", return_value=False)
    mocker.patch.object(sm, "can_access", return_value=False)
    database = MagicMock()
    database.perm = "[db].(id:1)"
    assert sm.can_access_database(database) is False


# ---------------------------------------------------------------------------
# can_access_catalog
# ---------------------------------------------------------------------------


def test_can_access_catalog_via_all_datasources(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access_catalog returns True via all_datasource_access."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_datasources", return_value=True)
    database = MagicMock()
    database.database_name = "my_db"
    assert sm.can_access_catalog(database, "cat1") is True


def test_can_access_catalog_via_catalog_perm(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access_catalog falls through to catalog-level perm."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_datasources", return_value=False)
    mocker.patch.object(sm, "can_access_database", return_value=False)
    database = MagicMock()
    database.database_name = "my_db"
    mocker.patch.object(
        sm, "can_access", side_effect=lambda p, v: p == "catalog_access"
    )
    assert sm.can_access_catalog(database, "cat1") is True


# ---------------------------------------------------------------------------
# can_access_schema
# ---------------------------------------------------------------------------


def test_can_access_schema_all_datasources(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access_schema returns True when user has all_datasource_access."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_datasources", return_value=True)
    datasource = MagicMock()
    assert sm.can_access_schema(datasource) is True


def test_can_access_schema_via_database_access(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access_schema returns True when user has database-level access."""
    from superset.connectors.sqla.models import BaseDatasource

    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_datasources", return_value=False)
    mocker.patch.object(sm, "can_access_database", return_value=True)
    datasource = MagicMock(spec=BaseDatasource)
    datasource.database = MagicMock()
    assert sm.can_access_schema(datasource) is True


def test_can_access_schema_via_schema_perm(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access_schema returns True when user has schema_access."""
    from superset.connectors.sqla.models import BaseDatasource

    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_datasources", return_value=False)
    mocker.patch.object(sm, "can_access_database", return_value=False)
    mocker.patch.object(sm, "can_access", side_effect=lambda p, v: p == "schema_access")
    datasource = MagicMock(spec=BaseDatasource)
    datasource.database = MagicMock()
    datasource.catalog = None
    datasource.schema_perm = "[db].[public]"
    assert sm.can_access_schema(datasource) is True


def test_can_access_schema_denied(mocker: MockerFixture, app_context: None) -> None:
    """can_access_schema returns False when all checks fail."""
    from superset.connectors.sqla.models import BaseDatasource

    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_datasources", return_value=False)
    mocker.patch.object(sm, "can_access_database", return_value=False)
    mocker.patch.object(sm, "can_access", return_value=False)
    datasource = MagicMock(spec=BaseDatasource)
    datasource.database = MagicMock()
    datasource.catalog = None
    datasource.schema_perm = "[db].[public]"
    assert sm.can_access_schema(datasource) is False


def test_can_access_schema_via_catalog_access(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access_schema returns True when user has catalog-level access."""
    from superset.connectors.sqla.models import BaseDatasource

    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_datasources", return_value=False)
    mocker.patch.object(sm, "can_access_database", return_value=False)
    mocker.patch.object(sm, "can_access_catalog", return_value=True)
    datasource = MagicMock(spec=BaseDatasource)
    datasource.database = MagicMock()
    datasource.catalog = "my_catalog"
    assert sm.can_access_schema(datasource) is True


def test_can_access_schema_non_sql_explorable(
    mocker: MockerFixture, app_context: None
) -> None:
    """can_access_schema returns False for non-SQL explorables without all access."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "can_access_all_datasources", return_value=False)
    datasource = MagicMock()
    # Not a BaseDatasource instance
    datasource.__class__ = type("SomeExplorable", (), {})
    assert sm.can_access_schema(datasource) is False


# ---------------------------------------------------------------------------
# can_access_datasource / can_access_dashboard / can_access_chart
# ---------------------------------------------------------------------------


def test_can_access_datasource_true(mocker: MockerFixture, app_context: None) -> None:
    """can_access_datasource returns True when raise_for_access does not raise."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "raise_for_access")
    datasource = MagicMock()
    assert sm.can_access_datasource(datasource) is True


def test_can_access_datasource_false(mocker: MockerFixture, app_context: None) -> None:
    """can_access_datasource returns False on security exception."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(
        sm,
        "raise_for_access",
        side_effect=SupersetSecurityException(
            MagicMock(error_type=SupersetErrorType.DATASOURCE_SECURITY_ACCESS_ERROR)
        ),
    )
    datasource = MagicMock()
    assert sm.can_access_datasource(datasource) is False


def test_can_access_dashboard_true(mocker: MockerFixture, app_context: None) -> None:
    """can_access_dashboard returns True when raise_for_access succeeds."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "raise_for_access")
    dashboard = MagicMock()
    assert sm.can_access_dashboard(dashboard) is True


def test_can_access_dashboard_false(mocker: MockerFixture, app_context: None) -> None:
    """can_access_dashboard returns False on security exception."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(
        sm,
        "raise_for_access",
        side_effect=SupersetSecurityException(
            MagicMock(error_type=SupersetErrorType.DASHBOARD_SECURITY_ACCESS_ERROR)
        ),
    )
    dashboard = MagicMock()
    assert sm.can_access_dashboard(dashboard) is False


def test_can_access_chart_true(mocker: MockerFixture, app_context: None) -> None:
    """can_access_chart returns True when raise_for_access succeeds."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "raise_for_access")
    chart = MagicMock()
    assert sm.can_access_chart(chart) is True


def test_can_access_chart_false(mocker: MockerFixture, app_context: None) -> None:
    """can_access_chart returns False on security exception."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(
        sm,
        "raise_for_access",
        side_effect=SupersetSecurityException(
            MagicMock(error_type=SupersetErrorType.CHART_SECURITY_ACCESS_ERROR)
        ),
    )
    chart = MagicMock()
    assert sm.can_access_chart(chart) is False


# ---------------------------------------------------------------------------
# can_access_table
# ---------------------------------------------------------------------------


def test_can_access_table_true(mocker: MockerFixture, app_context: None) -> None:
    """can_access_table returns True when raise_for_access succeeds."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "raise_for_access")
    database = MagicMock()
    table = Table("events", "analytics", None)
    assert sm.can_access_table(database, table) is True


def test_can_access_table_false(mocker: MockerFixture, app_context: None) -> None:
    """can_access_table returns False on security exception."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(
        sm,
        "raise_for_access",
        side_effect=SupersetSecurityException(
            MagicMock(error_type=SupersetErrorType.TABLE_SECURITY_ACCESS_ERROR)
        ),
    )
    database = MagicMock()
    table = Table("events", "analytics", None)
    assert sm.can_access_table(database, table) is False


# ---------------------------------------------------------------------------
# get_anonymous_user / get_user_roles (anonymous path)
# ---------------------------------------------------------------------------


def test_get_anonymous_user(app_context: None) -> None:
    """get_anonymous_user returns an AnonymousUserMixin."""
    sm = SupersetSecurityManager(appbuilder)
    anon = sm.get_anonymous_user()
    assert isinstance(anon, AnonymousUserMixin)


def test_get_user_roles_anonymous_with_public_role(
    mocker: MockerFixture, app_context: None
) -> None:
    """get_user_roles returns [Public] for anonymous user."""
    sm = SupersetSecurityManager(appbuilder)
    anon = AnonymousUserMixin()
    mocker.patch(
        "superset.security.manager.get_conf",
        return_value={"AUTH_ROLE_PUBLIC": "Public"},
    )
    public_role = MagicMock(spec=Role)
    mocker.patch.object(sm, "get_public_role", return_value=public_role)
    roles = sm.get_user_roles(anon)
    assert roles == [public_role]


def test_get_user_roles_anonymous_without_public_role(
    mocker: MockerFixture, app_context: None
) -> None:
    """get_user_roles returns [] for anonymous user when AUTH_ROLE_PUBLIC is unset."""
    sm = SupersetSecurityManager(appbuilder)
    anon = AnonymousUserMixin()
    mocker.patch(
        "superset.security.manager.get_conf",
        return_value={"AUTH_ROLE_PUBLIC": None},
    )
    roles = sm.get_user_roles(anon)
    assert roles == []


# ---------------------------------------------------------------------------
# is_admin
# ---------------------------------------------------------------------------


def test_is_admin_true(mocker: MockerFixture, app_context: None) -> None:
    """is_admin returns True when the user has the Admin role."""
    sm = SupersetSecurityManager(appbuilder)
    admin_role = MagicMock(spec=Role)
    admin_role.name = "Admin"
    mocker.patch.object(sm, "get_user_roles", return_value=[admin_role])
    mocker.patch(
        "superset.security.manager.get_conf",
        return_value={"AUTH_ROLE_ADMIN": "Admin"},
    )
    assert sm.is_admin() is True


def test_is_admin_false(mocker: MockerFixture, app_context: None) -> None:
    """is_admin returns False when the user does not have the Admin role."""
    sm = SupersetSecurityManager(appbuilder)
    gamma_role = MagicMock(spec=Role)
    gamma_role.name = "Gamma"
    mocker.patch.object(sm, "get_user_roles", return_value=[gamma_role])
    mocker.patch(
        "superset.security.manager.get_conf",
        return_value={"AUTH_ROLE_ADMIN": "Admin"},
    )
    assert sm.is_admin() is False


# ---------------------------------------------------------------------------
# is_guest_user
# ---------------------------------------------------------------------------


def test_is_guest_user_true(mocker: MockerFixture, app_context: None) -> None:
    """is_guest_user returns True for a GuestUser when EMBEDDED_SUPERSET enabled."""
    mocker.patch("superset.is_feature_enabled", return_value=True)
    token: GuestToken = {
        "iat": 1.0,
        "exp": 2.0,
        "user": {},
        "resources": [],
        "rls_rules": [],
    }
    guest = GuestUser(token=token, roles=[])
    mocker.patch("superset.security.manager.get_current_user", return_value=guest)
    mocker.patch("superset.security.manager.g", user=guest)
    assert SupersetSecurityManager.is_guest_user() is True


def test_is_guest_user_false_feature_disabled(
    mocker: MockerFixture, app_context: None
) -> None:
    """is_guest_user returns False when EMBEDDED_SUPERSET is disabled."""
    mocker.patch("superset.is_feature_enabled", return_value=False)
    assert SupersetSecurityManager.is_guest_user() is False


def test_is_guest_user_false_regular_user(
    mocker: MockerFixture, app_context: None
) -> None:
    """is_guest_user returns False for a regular User object."""
    mocker.patch("superset.is_feature_enabled", return_value=True)
    user = MagicMock(spec=User)
    mocker.patch("superset.security.manager.get_current_user", return_value=user)
    mocker.patch("superset.security.manager.g", user=user)
    assert SupersetSecurityManager.is_guest_user() is False


def test_is_guest_user_no_current_user(
    mocker: MockerFixture, app_context: None
) -> None:
    """is_guest_user returns False when there is no current user."""
    mocker.patch("superset.is_feature_enabled", return_value=True)
    mocker.patch("superset.security.manager.get_current_user", return_value=None)
    assert SupersetSecurityManager.is_guest_user() is False


def test_is_guest_user_explicit_user_arg(
    mocker: MockerFixture, app_context: None
) -> None:
    """is_guest_user can accept an explicit user argument."""
    mocker.patch("superset.is_feature_enabled", return_value=True)
    token: GuestToken = {
        "iat": 1.0,
        "exp": 2.0,
        "user": {},
        "resources": [],
        "rls_rules": [],
    }
    guest = GuestUser(token=token, roles=[])
    assert SupersetSecurityManager.is_guest_user(guest) is True


# ---------------------------------------------------------------------------
# has_guest_access
# ---------------------------------------------------------------------------


def test_has_guest_access_matching_dashboard_id(
    mocker: MockerFixture, app_context: None
) -> None:
    """has_guest_access returns True when guest has access to the dashboard by id."""
    sm = SupersetSecurityManager(appbuilder)
    token: GuestToken = {
        "iat": 1.0,
        "exp": 2.0,
        "user": {},
        "resources": [{"type": GuestTokenResourceType.DASHBOARD, "id": "5"}],
        "rls_rules": [],
    }
    guest = GuestUser(token=token, roles=[])
    mocker.patch.object(sm, "get_current_guest_user_if_guest", return_value=guest)

    dashboard = MagicMock()
    dashboard.id = 5
    dashboard.embedded = [MagicMock(uuid="some-uuid")]
    assert sm.has_guest_access(dashboard) is True


def test_has_guest_access_matching_embedded_uuid(
    mocker: MockerFixture, app_context: None
) -> None:
    """has_guest_access matches on embedded dashboard UUID."""
    sm = SupersetSecurityManager(appbuilder)
    token: GuestToken = {
        "iat": 1.0,
        "exp": 2.0,
        "user": {},
        "resources": [{"type": GuestTokenResourceType.DASHBOARD, "id": "emb-uuid-123"}],
        "rls_rules": [],
    }
    guest = GuestUser(token=token, roles=[])
    mocker.patch.object(sm, "get_current_guest_user_if_guest", return_value=guest)

    dashboard = MagicMock()
    dashboard.id = 99
    embedded = MagicMock()
    embedded.uuid = "emb-uuid-123"
    dashboard.embedded = [embedded]
    assert sm.has_guest_access(dashboard) is True


def test_has_guest_access_no_guest_user(
    mocker: MockerFixture, app_context: None
) -> None:
    """has_guest_access returns False when user is not a guest."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "get_current_guest_user_if_guest", return_value=None)
    dashboard = MagicMock()
    assert sm.has_guest_access(dashboard) is False


def test_has_guest_access_no_embedded(mocker: MockerFixture, app_context: None) -> None:
    """has_guest_access returns False when dashboard has no embedded config."""
    sm = SupersetSecurityManager(appbuilder)
    token: GuestToken = {
        "iat": 1.0,
        "exp": 2.0,
        "user": {},
        "resources": [{"type": GuestTokenResourceType.DASHBOARD, "id": "5"}],
        "rls_rules": [],
    }
    guest = GuestUser(token=token, roles=[])
    mocker.patch.object(sm, "get_current_guest_user_if_guest", return_value=guest)

    dashboard = MagicMock()
    dashboard.embedded = []
    assert sm.has_guest_access(dashboard) is False


def test_has_guest_access_no_matching_resource(
    mocker: MockerFixture, app_context: None
) -> None:
    """has_guest_access returns False when no resource matches the dashboard."""
    sm = SupersetSecurityManager(appbuilder)
    token: GuestToken = {
        "iat": 1.0,
        "exp": 2.0,
        "user": {},
        "resources": [{"type": GuestTokenResourceType.DASHBOARD, "id": "999"}],
        "rls_rules": [],
    }
    guest = GuestUser(token=token, roles=[])
    mocker.patch.object(sm, "get_current_guest_user_if_guest", return_value=guest)

    dashboard = MagicMock()
    dashboard.id = 5
    embedded = MagicMock()
    embedded.uuid = "other-uuid"
    dashboard.embedded = [embedded]
    assert sm.has_guest_access(dashboard) is False


# ---------------------------------------------------------------------------
# get_guest_rls_filters
# ---------------------------------------------------------------------------


def test_get_guest_rls_filters_with_guest_user(
    mocker: MockerFixture, app_context: None
) -> None:
    """get_guest_rls_filters returns matching rules for guest user."""
    sm = SupersetSecurityManager(appbuilder)
    token: GuestToken = {
        "iat": 1.0,
        "exp": 2.0,
        "user": {},
        "resources": [],
        "rls_rules": [
            {"clause": "org_id = 1", "dataset": None},
            {"clause": "team_id = 5", "dataset": "42"},
        ],
    }
    guest = GuestUser(token=token, roles=[])
    mocker.patch.object(sm, "get_current_guest_user_if_guest", return_value=guest)

    dataset = MagicMock()
    dataset.data = {"id": 42}
    filters = sm.get_guest_rls_filters(dataset)
    assert len(filters) == 2


def test_get_guest_rls_filters_no_guest_user(
    mocker: MockerFixture, app_context: None
) -> None:
    """get_guest_rls_filters returns empty list when not guest."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "get_current_guest_user_if_guest", return_value=None)
    dataset = MagicMock()
    assert sm.get_guest_rls_filters(dataset) == []


def test_get_guest_rls_filters_scoped_mismatch(
    mocker: MockerFixture, app_context: None
) -> None:
    """get_guest_rls_filters excludes rules scoped to a different dataset."""
    sm = SupersetSecurityManager(appbuilder)
    token: GuestToken = {
        "iat": 1.0,
        "exp": 2.0,
        "user": {},
        "resources": [],
        "rls_rules": [
            {"clause": "team_id = 5", "dataset": "99"},
        ],
    }
    guest = GuestUser(token=token, roles=[])
    mocker.patch.object(sm, "get_current_guest_user_if_guest", return_value=guest)

    dataset = MagicMock()
    dataset.data = {"id": 42}
    filters = sm.get_guest_rls_filters(dataset)
    assert len(filters) == 0


# ---------------------------------------------------------------------------
# get_guest_rls_filters_str / get_rls_sorted / get_rls_cache_key
# ---------------------------------------------------------------------------


def test_get_guest_rls_filters_str(mocker: MockerFixture, app_context: None) -> None:
    """get_guest_rls_filters_str returns clause strings."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(
        sm,
        "get_guest_rls_filters",
        return_value=[
            {"clause": "org_id = 1", "dataset": None},
            {"clause": "active = true", "dataset": None},
        ],
    )
    table = MagicMock()
    result = sm.get_guest_rls_filters_str(table)
    assert result == ["org_id = 1", "active = true"]


def test_get_rls_sorted(mocker: MockerFixture, app_context: None) -> None:
    """get_rls_sorted returns filters sorted by id."""
    sm = SupersetSecurityManager(appbuilder)
    f1 = SimpleNamespace(id=10, group_key=None, clause="a > 1")
    f2 = SimpleNamespace(id=5, group_key=None, clause="b < 2")
    mocker.patch.object(sm, "get_rls_filters", return_value=[f1, f2])
    table = MagicMock()
    result = sm.get_rls_sorted(table)
    assert result[0].id == 5
    assert result[1].id == 10


def test_get_rls_cache_key(mocker: MockerFixture, app_context: None) -> None:
    """get_rls_cache_key combines guest rls strings and rls filter clauses."""
    sm = SupersetSecurityManager(appbuilder)
    f1 = SimpleNamespace(id=1, group_key="g1", clause="x = 1")
    mocker.patch.object(sm, "get_rls_sorted", return_value=[f1])
    mocker.patch.object(sm, "get_guest_rls_filters_str", return_value=["org = 1"])
    datasource = MagicMock()
    datasource.is_rls_supported = True
    result = sm.get_rls_cache_key(datasource)
    assert "org = 1" in result
    assert "x = 1-g1" in result


def test_get_rls_cache_key_no_rls_support(
    mocker: MockerFixture, app_context: None
) -> None:
    """get_rls_cache_key only returns guest rls when is_rls_supported is False."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "get_guest_rls_filters_str", return_value=["org = 1"])
    datasource = MagicMock()
    datasource.is_rls_supported = False
    result = sm.get_rls_cache_key(datasource)
    assert result == ["org = 1"]


# ---------------------------------------------------------------------------
# _get_current_epoch_time / _get_guest_token_jwt_audience
# ---------------------------------------------------------------------------


def test_get_current_epoch_time() -> None:
    """_get_current_epoch_time returns a float."""
    result = SupersetSecurityManager._get_current_epoch_time()
    assert isinstance(result, float)
    assert result > 0


def test_get_guest_token_jwt_audience_string(
    mocker: MockerFixture, app_context: None
) -> None:
    """_get_guest_token_jwt_audience returns string audience from config."""
    mocker.patch(
        "superset.security.manager.get_conf",
        return_value={"GUEST_TOKEN_JWT_AUDIENCE": "https://example.com"},
    )
    assert (
        SupersetSecurityManager._get_guest_token_jwt_audience() == "https://example.com"
    )


def test_get_guest_token_jwt_audience_callable(
    mocker: MockerFixture, app_context: None
) -> None:
    """_get_guest_token_jwt_audience calls the function when audience is callable."""
    mocker.patch(
        "superset.security.manager.get_conf",
        return_value={"GUEST_TOKEN_JWT_AUDIENCE": lambda: "https://dynamic.com"},
    )
    assert (
        SupersetSecurityManager._get_guest_token_jwt_audience() == "https://dynamic.com"
    )


def test_get_guest_token_jwt_audience_fallback(
    mocker: MockerFixture, app_context: None
) -> None:
    """_get_guest_token_jwt_audience falls back to get_url_host when config is empty."""
    mocker.patch(
        "superset.security.manager.get_conf",
        return_value={"GUEST_TOKEN_JWT_AUDIENCE": ""},
    )
    mocker.patch(
        "superset.security.manager.get_url_host",
        return_value="http://localhost:8088",
    )
    assert (
        SupersetSecurityManager._get_guest_token_jwt_audience()
        == "http://localhost:8088"
    )


# ---------------------------------------------------------------------------
# get_accessible_databases
# ---------------------------------------------------------------------------


def test_get_accessible_databases(mocker: MockerFixture, app_context: None) -> None:
    """get_accessible_databases extracts database IDs from perms."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(
        sm,
        "user_view_menu_names",
        return_value={
            "[db1].(id:1)",
            "[db2].(id:42)",
            "invalid_perm_string",
        },
    )
    ids = sm.get_accessible_databases()
    assert sorted(ids) == [1, 42]


def test_get_accessible_databases_empty(
    mocker: MockerFixture, app_context: None
) -> None:
    """get_accessible_databases returns empty list when user has no database perms."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "user_view_menu_names", return_value=set())
    assert sm.get_accessible_databases() == []


# ---------------------------------------------------------------------------
# Role classification methods
# ---------------------------------------------------------------------------


def test_is_admin_only_read_only_view_with_write_perm(
    app_context: None,
) -> None:
    """_is_admin_only returns True for write perms on read-only views."""
    sm = SupersetSecurityManager(appbuilder)
    pvm = MagicMock(spec=PermissionView)
    pvm.permission.name = "can_write"
    pvm.view_menu.name = (
        list(sm.READ_ONLY_MODEL_VIEWS)[0]
        if sm.READ_ONLY_MODEL_VIEWS
        else "ReportScheduleView"
    )
    if (
        pvm.view_menu.name in sm.READ_ONLY_MODEL_VIEWS
        and pvm.permission.name not in sm.READ_ONLY_PERMISSION
    ):
        assert sm._is_admin_only(pvm) is True


def test_is_alpha_only_alpha_only_pmv(app_context: None) -> None:
    """_is_alpha_only returns True for permissions in ALPHA_ONLY_PMVS."""
    sm = SupersetSecurityManager(appbuilder)
    if sm.ALPHA_ONLY_PMVS:
        perm_name, view_name = next(iter(sm.ALPHA_ONLY_PMVS))
        pvm = MagicMock(spec=PermissionView)
        pvm.permission.name = perm_name
        pvm.view_menu.name = view_name
        assert sm._is_alpha_only(pvm) is True


def test_is_accessible_to_all(app_context: None) -> None:
    """_is_accessible_to_all returns True for ACCESSIBLE_PERMS permissions."""
    sm = SupersetSecurityManager(appbuilder)
    if sm.ACCESSIBLE_PERMS:
        perm_name = next(iter(sm.ACCESSIBLE_PERMS))
        pvm = MagicMock(spec=PermissionView)
        pvm.permission.name = perm_name
        assert sm._is_accessible_to_all(pvm) is True


def test_is_admin_pvm(app_context: None) -> None:
    """_is_admin_pvm returns True for non-user-defined permissions."""
    sm = SupersetSecurityManager(appbuilder)
    pvm = MagicMock(spec=PermissionView)
    pvm.permission.name = "can_list"
    pvm.view_menu.name = "SomeView"
    # can_list is not in OBJECT_SPEC_PERMISSIONS
    assert sm._is_admin_pvm(pvm) is True


def test_is_admin_pvm_user_defined(app_context: None) -> None:
    """_is_admin_pvm returns False for user-defined permissions."""
    sm = SupersetSecurityManager(appbuilder)
    if sm.OBJECT_SPEC_PERMISSIONS:
        pvm = MagicMock(spec=PermissionView)
        pvm.permission.name = next(iter(sm.OBJECT_SPEC_PERMISSIONS))
        assert sm._is_admin_pvm(pvm) is False


def test_is_sql_lab_only(app_context: None) -> None:
    """_is_sql_lab_only returns True for SQLLAB_ONLY_PERMISSIONS."""
    sm = SupersetSecurityManager(appbuilder)
    if sm.SQLLAB_ONLY_PERMISSIONS:
        perm_name, view_name = next(iter(sm.SQLLAB_ONLY_PERMISSIONS))
        pvm = MagicMock(spec=PermissionView)
        pvm.permission.name = perm_name
        pvm.view_menu.name = view_name
        assert sm._is_sql_lab_only(pvm) is True


def test_is_sql_lab_pvm_includes_extra(app_context: None) -> None:
    """_is_sql_lab_pvm returns True for SQLLAB_EXTRA_PERMISSION_VIEWS."""
    sm = SupersetSecurityManager(appbuilder)
    if sm.SQLLAB_EXTRA_PERMISSION_VIEWS:
        perm_name, view_name = next(iter(sm.SQLLAB_EXTRA_PERMISSION_VIEWS))
        pvm = MagicMock(spec=PermissionView)
        pvm.permission.name = perm_name
        pvm.view_menu.name = view_name
        assert sm._is_sql_lab_pvm(pvm) is True


# ---------------------------------------------------------------------------
# get_datasource_access_error_msg / get_datasource_access_link
# ---------------------------------------------------------------------------


def test_get_datasource_access_error_msg() -> None:
    """get_datasource_access_error_msg references the datasource ID."""
    datasource = MagicMock()
    datasource.data = {"id": 123}
    msg = SupersetSecurityManager.get_datasource_access_error_msg(datasource)
    assert "123" in msg
    assert "all_datasource_access" in msg


def test_get_datasource_access_link(mocker: MockerFixture, app_context: None) -> None:
    """get_datasource_access_link reads PERMISSION_INSTRUCTIONS_LINK."""
    mocker.patch(
        "superset.security.manager.get_conf",
        return_value={"PERMISSION_INSTRUCTIONS_LINK": "https://perms.example.com"},
    )
    datasource = MagicMock()
    link = SupersetSecurityManager.get_datasource_access_link(datasource)
    assert link == "https://perms.example.com"


# ---------------------------------------------------------------------------
# merge_perm (deprecated wrapper)
# ---------------------------------------------------------------------------


def test_merge_perm_delegates(mocker: MockerFixture, app_context: None) -> None:
    """merge_perm delegates to add_permission_view_menu."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "add_permission_view_menu")
    sm.merge_perm("can_read", "MyView")
    sm.add_permission_view_menu.assert_called_once_with("can_read", "MyView")


# ---------------------------------------------------------------------------
# _is_user_defined_permission
# ---------------------------------------------------------------------------


def test_is_user_defined_permission_true(app_context: None) -> None:
    """_is_user_defined_permission returns True for OBJECT_SPEC_PERMISSIONS."""
    sm = SupersetSecurityManager(appbuilder)
    if sm.OBJECT_SPEC_PERMISSIONS:
        perm = MagicMock()
        perm.permission.name = next(iter(sm.OBJECT_SPEC_PERMISSIONS))
        assert sm._is_user_defined_permission(perm) is True


def test_is_user_defined_permission_false(app_context: None) -> None:
    """_is_user_defined_permission returns False for non-object-spec perms."""
    sm = SupersetSecurityManager(appbuilder)
    perm = MagicMock()
    perm.permission.name = "can_list"
    assert sm._is_user_defined_permission(perm) is False


# ---------------------------------------------------------------------------
# find_roles_by_id
# ---------------------------------------------------------------------------


def test_find_roles_by_id(app_context: None) -> None:
    """find_roles_by_id queries by list of IDs."""
    sm = SupersetSecurityManager(appbuilder)
    session = sm.session
    engine = session.get_bind()
    Role.metadata.create_all(engine)

    r1 = Role(name="TestRole1")
    r2 = Role(name="TestRole2")
    session.add_all([r1, r2])
    session.flush()

    found = sm.find_roles_by_id([r1.id, r2.id])
    assert len(found) == 2
    names = {r.name for r in found}
    assert names == {"TestRole1", "TestRole2"}


def test_find_roles_by_id_empty(app_context: None) -> None:
    """find_roles_by_id returns empty list for empty input."""
    sm = SupersetSecurityManager(appbuilder)
    session = sm.session
    engine = session.get_bind()
    Role.metadata.create_all(engine)
    found = sm.find_roles_by_id([])
    assert found == []


# ---------------------------------------------------------------------------
# get_rls_filters (no user scenario)
# ---------------------------------------------------------------------------


def test_get_rls_filters_no_user(mocker: MockerFixture, app_context: None) -> None:
    """get_rls_filters returns empty list when there is no user in g."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch("superset.security.manager.g", new=SimpleNamespace())
    table = MagicMock()
    assert sm.get_rls_filters(table) == []


def test_get_rls_filters_user_is_none(mocker: MockerFixture, app_context: None) -> None:
    """get_rls_filters returns empty when g.user is None."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch("superset.security.manager.g", new=SimpleNamespace(user=None))
    table = MagicMock()
    assert sm.get_rls_filters(table) == []


# ---------------------------------------------------------------------------
# request_loader
# ---------------------------------------------------------------------------


def test_request_loader_embedded_disabled(
    mocker: MockerFixture, app_context: None
) -> None:
    """request_loader returns None when EMBEDDED_SUPERSET is disabled."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch(
        "superset.extensions.feature_flag_manager.is_feature_enabled",
        return_value=False,
    )
    request = MagicMock()
    assert sm.request_loader(request) is None


def test_request_loader_embedded_enabled(
    mocker: MockerFixture, app_context: None
) -> None:
    """request_loader delegates to get_guest_user_from_request when enabled."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch(
        "superset.extensions.feature_flag_manager.is_feature_enabled",
        return_value=True,
    )
    guest = MagicMock()
    mocker.patch.object(sm, "get_guest_user_from_request", return_value=guest)
    request = MagicMock()
    assert sm.request_loader(request) is guest


# ---------------------------------------------------------------------------
# get_datasource_access_error_object
# ---------------------------------------------------------------------------


def test_get_datasource_access_error_object(
    mocker: MockerFixture, app_context: None
) -> None:
    """get_datasource_access_error_object returns proper SupersetError."""
    sm = SupersetSecurityManager(appbuilder)
    mocker.patch.object(sm, "get_datasource_access_link", return_value=None)
    datasource = MagicMock()
    datasource.data = {"id": 42, "name": "my_table"}
    err = sm.get_datasource_access_error_object(datasource)
    assert err.error_type == SupersetErrorType.DATASOURCE_SECURITY_ACCESS_ERROR
    assert err.extra is not None
    assert err.extra["datasource"] == 42
    assert err.extra["datasource_name"] == "my_table"


# ---------------------------------------------------------------------------
# SupersetRoleApi.pre_delete
# ---------------------------------------------------------------------------


def test_role_api_pre_delete_clears_permissions() -> None:
    """SupersetRoleApi.pre_delete clears role permissions before deletion."""
    from superset.security.manager import SupersetRoleApi

    api = SupersetRoleApi.__new__(SupersetRoleApi)
    role = MagicMock(spec=Role)
    role.permissions = [MagicMock(), MagicMock()]
    api.pre_delete(role)
    assert role.permissions == []


# ---------------------------------------------------------------------------
# SupersetUserApi.pre_delete
# ---------------------------------------------------------------------------


def test_user_api_pre_delete_clears_roles() -> None:
    """SupersetUserApi.pre_delete clears user roles before deletion."""
    from superset.security.manager import SupersetUserApi

    api = SupersetUserApi.__new__(SupersetUserApi)
    user = MagicMock(spec=User)
    user.roles = [MagicMock(), MagicMock()]
    api.pre_delete(user)
    assert user.roles == []
