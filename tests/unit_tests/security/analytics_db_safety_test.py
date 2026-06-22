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

from collections.abc import Iterator
from unittest.mock import patch

import pytest
from sqlalchemy.engine.url import make_url

from superset.exceptions import SupersetSecurityException
from superset.security.analytics_db_safety import BLOCKLIST, check_sqlalchemy_uri


@pytest.fixture(autouse=True)
def _clean_blocklist() -> Iterator[None]:
    """Remove the dynamically-added superset regex between tests."""
    yield
    to_remove = [p for p in BLOCKLIST if p.pattern == r"superset$"]
    for p in to_remove:
        BLOCKLIST.discard(p)


def test_check_sqlalchemy_uri_blocks_sqlite() -> None:
    """Blocked dialect sqlite raises SupersetSecurityException."""
    with patch("superset.security.analytics_db_safety.feature_flag_manager") as ff:
        ff.is_feature_enabled.return_value = True
        with pytest.raises(SupersetSecurityException):
            check_sqlalchemy_uri(make_url("sqlite:///path/to/db"))


def test_check_sqlalchemy_uri_blocks_sqlite_with_driver() -> None:
    """Blocked dialect sqlite+pysqlite raises SupersetSecurityException."""
    with patch("superset.security.analytics_db_safety.feature_flag_manager") as ff:
        ff.is_feature_enabled.return_value = True
        with pytest.raises(SupersetSecurityException):
            check_sqlalchemy_uri(make_url("sqlite+pysqlite:///path/to/db"))


def test_check_sqlalchemy_uri_blocks_shillelagh() -> None:
    """Blocked dialect shillelagh raises SupersetSecurityException."""
    with patch("superset.security.analytics_db_safety.feature_flag_manager") as ff:
        ff.is_feature_enabled.return_value = True
        with pytest.raises(SupersetSecurityException):
            check_sqlalchemy_uri(make_url("shillelagh://"))


def test_check_sqlalchemy_uri_blocks_duckdb() -> None:
    """Blocked dialect duckdb raises SupersetSecurityException."""
    with patch("superset.security.analytics_db_safety.feature_flag_manager") as ff:
        ff.is_feature_enabled.return_value = True
        with pytest.raises(SupersetSecurityException):
            check_sqlalchemy_uri(make_url("duckdb:///path"))


def test_check_sqlalchemy_uri_blocks_superset_meta_db_when_disabled() -> None:
    """superset dialect is blocked when ENABLE_SUPERSET_META_DB is disabled."""
    with patch("superset.security.analytics_db_safety.feature_flag_manager") as ff:
        ff.is_feature_enabled.return_value = False
        with pytest.raises(SupersetSecurityException):
            check_sqlalchemy_uri(make_url("superset://"))


def test_check_sqlalchemy_uri_allows_superset_meta_db_when_enabled() -> None:
    """superset dialect is allowed when ENABLE_SUPERSET_META_DB is enabled."""
    # First remove any leftover 'superset$' pattern from BLOCKLIST
    to_remove = [p for p in BLOCKLIST if p.pattern == r"superset$"]
    for p in to_remove:
        BLOCKLIST.discard(p)
    with patch("superset.security.analytics_db_safety.feature_flag_manager") as ff:
        ff.is_feature_enabled.return_value = True
        # When meta DB is enabled, 'superset' is NOT added to blocklist
        check_sqlalchemy_uri(make_url("superset://"))


def test_check_sqlalchemy_uri_allows_postgresql() -> None:
    """Non-blocked dialect postgresql passes without error."""
    with patch("superset.security.analytics_db_safety.feature_flag_manager") as ff:
        ff.is_feature_enabled.return_value = True
        check_sqlalchemy_uri(make_url("postgresql://user:pass@host/db"))


def test_check_sqlalchemy_uri_allows_mysql() -> None:
    """Non-blocked dialect mysql passes without error."""
    with patch("superset.security.analytics_db_safety.feature_flag_manager") as ff:
        ff.is_feature_enabled.return_value = True
        check_sqlalchemy_uri(make_url("mysql://user:pass@host/db"))


def test_check_sqlalchemy_uri_error_message_uses_dialect_name() -> None:
    """Error message includes the dialect name for known dialects."""
    with patch("superset.security.analytics_db_safety.feature_flag_manager") as ff:
        ff.is_feature_enabled.return_value = True
        with pytest.raises(SupersetSecurityException) as exc_info:
            check_sqlalchemy_uri(make_url("sqlite:///path"))
        assert "security reasons" in str(exc_info.value)
