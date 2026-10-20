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

import os
from unittest.mock import MagicMock, patch

from superset.constants import DEFAULT_ASYNC_QUERIES_JWT_SECRET, DEFAULT_SMTP_PASSWORD
from superset.initialization import SupersetAppInitializer


def _make_initializer(
    config_overrides: dict[str, object] | None = None,
    debug: bool = False,
    testing: bool = False,
) -> SupersetAppInitializer:
    mock_app = MagicMock()
    mock_app.debug = debug
    base_config: dict[str, object] = {
        "TESTING": testing,
        "INSECURE_SECRET_DEFAULTS": {
            "SMTP_PASSWORD": DEFAULT_SMTP_PASSWORD,
            "GLOBAL_ASYNC_QUERIES_JWT_SECRET": DEFAULT_ASYNC_QUERIES_JWT_SECRET,
        },
        "SMTP_PASSWORD": "my-secure-smtp-password",
        "GLOBAL_ASYNC_QUERIES_JWT_SECRET": "my-secure-jwt-secret-value-here",
    }
    if config_overrides:
        base_config.update(config_overrides)
    mock_app.config = base_config
    return SupersetAppInitializer(mock_app)


@patch("superset.initialization.logger")
def test_check_default_secrets_no_warning_when_overridden(
    mock_logger: MagicMock,
) -> None:
    """No warning is logged when all secrets have been changed from defaults."""
    initializer = _make_initializer()
    initializer.check_default_secrets()
    mock_logger.warning.assert_not_called()


@patch("superset.initialization.logger")
def test_check_default_secrets_warns_on_default_smtp_password(
    mock_logger: MagicMock,
) -> None:
    """A loud warning is emitted when SMTP_PASSWORD is the default value."""
    initializer = _make_initializer(
        config_overrides={"SMTP_PASSWORD": DEFAULT_SMTP_PASSWORD},
    )
    initializer.check_default_secrets()
    warning_calls = [str(c) for c in mock_logger.warning.call_args_list]
    assert any("SMTP_PASSWORD" in c for c in warning_calls)


@patch("superset.initialization.logger")
def test_check_default_secrets_warns_on_default_async_jwt(
    mock_logger: MagicMock,
) -> None:
    """A loud warning is emitted when GLOBAL_ASYNC_QUERIES_JWT_SECRET is default."""
    initializer = _make_initializer(
        config_overrides={
            "GLOBAL_ASYNC_QUERIES_JWT_SECRET": DEFAULT_ASYNC_QUERIES_JWT_SECRET,
        },
    )
    initializer.check_default_secrets()
    warning_calls = [str(c) for c in mock_logger.warning.call_args_list]
    assert any("GLOBAL_ASYNC_QUERIES_JWT_SECRET" in c for c in warning_calls)


@patch("superset.initialization.logger")
def test_check_default_secrets_warns_on_multiple_defaults(
    mock_logger: MagicMock,
) -> None:
    """Warnings are emitted for every secret still at its default value."""
    initializer = _make_initializer(
        config_overrides={
            "SMTP_PASSWORD": DEFAULT_SMTP_PASSWORD,
            "GLOBAL_ASYNC_QUERIES_JWT_SECRET": DEFAULT_ASYNC_QUERIES_JWT_SECRET,
        },
    )
    initializer.check_default_secrets()
    warning_calls = [str(c) for c in mock_logger.warning.call_args_list]
    assert any("SMTP_PASSWORD" in c for c in warning_calls)
    assert any("GLOBAL_ASYNC_QUERIES_JWT_SECRET" in c for c in warning_calls)


@patch.dict(os.environ, {"SUPERSET_ENV": "production"})
@patch("superset.initialization.logger")
def test_check_default_secrets_exits_in_production(mock_logger: MagicMock) -> None:
    """In production (SUPERSET_ENV=production), sys.exit(1) is called."""
    initializer = _make_initializer(
        config_overrides={"SMTP_PASSWORD": DEFAULT_SMTP_PASSWORD},
    )
    with patch("superset.initialization.sys") as mock_sys:
        initializer.check_default_secrets()
        mock_sys.exit.assert_called_once_with(1)
    mock_logger.error.assert_called_once()


@patch.dict(os.environ, {}, clear=False)
@patch("superset.initialization.logger")
def test_check_default_secrets_does_not_exit_outside_production(
    mock_logger: MagicMock,
) -> None:
    """Outside production, a warning is logged but the app is not stopped."""
    env = os.environ.copy()
    env.pop("SUPERSET_ENV", None)
    with patch.dict(os.environ, env, clear=True):
        initializer = _make_initializer(
            config_overrides={"SMTP_PASSWORD": DEFAULT_SMTP_PASSWORD},
        )
        with patch("superset.initialization.sys") as mock_sys:
            initializer.check_default_secrets()
            mock_sys.exit.assert_not_called()
    warning_calls = [str(c) for c in mock_logger.warning.call_args_list]
    assert any("SMTP_PASSWORD" in c for c in warning_calls)


@patch("superset.initialization.logger")
def test_check_default_secrets_skips_missing_config_key(
    mock_logger: MagicMock,
) -> None:
    """If a key in INSECURE_SECRET_DEFAULTS is absent from config, skip it."""
    initializer = _make_initializer()
    # Remove one key entirely from config
    del initializer.config["SMTP_PASSWORD"]
    initializer.check_default_secrets()
    warning_calls = [str(c) for c in mock_logger.warning.call_args_list]
    assert not any("SMTP_PASSWORD" in c for c in warning_calls)


@patch("superset.initialization.logger")
def test_check_default_secrets_empty_defaults_map(mock_logger: MagicMock) -> None:
    """No warnings when INSECURE_SECRET_DEFAULTS is empty."""
    initializer = _make_initializer(
        config_overrides={"INSECURE_SECRET_DEFAULTS": {}},
    )
    initializer.check_default_secrets()
    mock_logger.warning.assert_not_called()
