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

import pytest
from sqlalchemy.exc import OperationalError

from superset.app import AppRootMiddleware, create_app, SupersetApp
from superset.constants import (
    CHANGE_ME_GUEST_TOKEN_JWT_SECRET,
    CHANGE_ME_SECRET_KEY,
    DEFAULT_SECRET_VALUES,
)
from superset.initialization import SupersetAppInitializer


class TestSupersetApp:
    @patch("superset.app.logger")
    def test_sync_config_to_db_skips_when_no_tables(self, mock_logger):
        """Test that sync is skipped when database is not up-to-date."""
        # Setup
        app = SupersetApp(__name__)
        app.config = {"SQLALCHEMY_DATABASE_URI": "postgresql://user:pass@host:5432/db"}

        # Mock _is_database_up_to_date to return False
        with patch.object(app, "_is_database_up_to_date", return_value=False):
            # Execute
            app.sync_config_to_db()

        # Assert
        mock_logger.info.assert_called_once_with(
            "Pending database migrations: run 'superset db upgrade'"
        )

    @patch("superset.extensions.db")
    @patch("superset.app.logger")
    def test_sync_config_to_db_handles_operational_error(self, mock_logger, mock_db):
        """Test that OperationalError during migration check is handled gracefully."""
        # Setup
        app = SupersetApp(__name__)
        app.config = {"SQLALCHEMY_DATABASE_URI": "postgresql://user:pass@host:5432/db"}
        error_msg = "Cannot connect to database"

        # Mock db.engine.connect to raise an OperationalError
        mock_db.engine.connect.side_effect = OperationalError(error_msg, None, None)

        # Execute
        app.sync_config_to_db()

        # Assert - _is_database_up_to_date should catch the error and return False
        # which causes the info log about pending migrations
        mock_logger.info.assert_called_once_with(
            "Pending database migrations: run 'superset db upgrade'"
        )

    @patch("superset.extensions.feature_flag_manager")
    @patch("superset.app.logger")
    @patch("superset.commands.theme.seed.SeedSystemThemesCommand")
    def test_sync_config_to_db_initializes_when_tables_exist(
        self,
        mock_seed_themes_command,
        mock_logger,
        mock_feature_flag_manager,
    ):
        """Test that features are initialized when database is up-to-date."""
        # Setup
        app = SupersetApp(__name__)
        app.config = {"SQLALCHEMY_DATABASE_URI": "postgresql://user:pass@host:5432/db"}
        mock_feature_flag_manager.is_feature_enabled.return_value = True
        mock_seed_themes = MagicMock()
        mock_seed_themes_command.return_value = mock_seed_themes

        # Mock _is_database_up_to_date to return True
        with (
            patch.object(app, "_is_database_up_to_date", return_value=True),
            patch(
                "superset.tags.core.register_sqla_event_listeners"
            ) as mock_register_listeners,
        ):
            # Execute
            app.sync_config_to_db()

        # Assert
        mock_feature_flag_manager.is_feature_enabled.assert_called_with(
            "TAGGING_SYSTEM"
        )
        mock_register_listeners.assert_called_once()
        # Should seed themes
        mock_seed_themes_command.assert_called_once()
        mock_seed_themes.run.assert_called_once()
        # Should log successful completion
        mock_logger.info.assert_any_call("Syncing configuration to database...")
        mock_logger.info.assert_any_call(
            "Configuration sync to database completed successfully"
        )


class TestSupersetAppInitializer:
    @patch("superset.initialization.logger")
    def test_init_app_in_ctx_calls_sync_config_to_db(self, mock_logger):
        """Test that initialization calls app.sync_config_to_db()."""
        # Setup
        mock_app = MagicMock()
        mock_app.config = {
            "SQLALCHEMY_DATABASE_URI": "postgresql://user:pass@host:5432/db",
            "FLASK_APP_MUTATOR": None,
        }
        app_initializer = SupersetAppInitializer(mock_app)

        # Execute init_app_in_ctx which calls sync_config_to_db
        with (
            patch.object(app_initializer, "configure_fab"),
            patch.object(app_initializer, "configure_url_map_converters"),
            patch.object(app_initializer, "configure_data_sources"),
            patch.object(app_initializer, "configure_auth_provider"),
            patch.object(app_initializer, "configure_async_queries"),
            patch.object(app_initializer, "configure_ssh_manager"),
            patch.object(app_initializer, "configure_stats_manager"),
            patch.object(app_initializer, "init_views"),
        ):
            app_initializer.init_app_in_ctx()

        # Assert that sync_config_to_db was called on the app
        mock_app.sync_config_to_db.assert_called_once()

    def test_database_uri_lazy_property(self):
        """Test database_uri property uses lazy initialization with smart caching."""
        # Setup
        mock_app = MagicMock()
        test_uri = "postgresql://user:pass@host:5432/testdb"
        mock_app.config = {"SQLALCHEMY_DATABASE_URI": test_uri}
        app_initializer = SupersetAppInitializer(mock_app)

        # Ensure cache is None initially
        assert app_initializer._db_uri_cache is None

        # First access should set the cache (valid URI)
        uri = app_initializer.database_uri
        assert uri == test_uri
        assert app_initializer._db_uri_cache is not None
        assert app_initializer._db_uri_cache == test_uri

        # Second access should use cache (not call config.get again)
        # Change the config to verify cache is being used
        mock_app.config["SQLALCHEMY_DATABASE_URI"] = "different_uri"
        uri2 = app_initializer.database_uri
        assert (
            uri2 == test_uri
        )  # Should still return cached value (not "different_uri")

    def test_database_uri_doesnt_cache_fallback_values(self):
        """Test that fallback values like 'nouser' are not cached."""
        # Setup
        mock_app = MagicMock()

        # Initially return the fallback nouser URI
        config_dict = {
            "SQLALCHEMY_DATABASE_URI": "postgresql://nouser:nopassword@nohost:5432/nodb"
        }
        mock_app.config = config_dict
        app_initializer = SupersetAppInitializer(mock_app)

        # First access returns fallback but shouldn't cache it
        uri1 = app_initializer.database_uri
        assert uri1 == "postgresql://nouser:nopassword@nohost:5432/nodb"
        assert app_initializer._db_uri_cache is None  # Should NOT be cached

        # Now config is properly loaded - update the same dict
        config_dict["SQLALCHEMY_DATABASE_URI"] = (
            "postgresql://realuser:realpass@realhost:5432/realdb"
        )

        # Second access should get the new value since fallback wasn't cached
        uri2 = app_initializer.database_uri
        assert uri2 == "postgresql://realuser:realpass@realhost:5432/realdb"
        assert app_initializer._db_uri_cache is not None  # Now it should be cached
        assert (
            app_initializer._db_uri_cache
            == "postgresql://realuser:realpass@realhost:5432/realdb"
        )


class TestCreateAppRoot:
    """Test app root resolution precedence in create_app."""

    @patch("superset.initialization.SupersetAppInitializer.init_app")
    def test_default_app_root_no_middleware(self, mock_init_app):
        """No param, no config, no env var: app_root is '/', no middleware."""
        env = os.environ.copy()
        env.pop("SUPERSET_APP_ROOT", None)
        env.pop("SUPERSET_CONFIG", None)
        with patch.dict(os.environ, env, clear=True):
            app = create_app()

        assert not isinstance(app.wsgi_app, AppRootMiddleware)

    @patch("superset.initialization.SupersetAppInitializer.init_app")
    def test_application_root_config_activates_middleware(self, mock_init_app):
        """APPLICATION_ROOT in config activates AppRootMiddleware."""
        env = os.environ.copy()
        env.pop("SUPERSET_APP_ROOT", None)
        env.pop("SUPERSET_CONFIG", None)
        with (
            patch.dict(os.environ, env, clear=True),
            patch("superset.config.APPLICATION_ROOT", "/from-config", create=True),
        ):
            app = create_app()

        assert isinstance(app.wsgi_app, AppRootMiddleware)
        assert app.wsgi_app.app_root == "/from-config"

    @patch("superset.initialization.SupersetAppInitializer.init_app")
    def test_env_var_activates_middleware(self, mock_init_app):
        """SUPERSET_APP_ROOT env var activates AppRootMiddleware."""
        env = os.environ.copy()
        env.pop("SUPERSET_CONFIG", None)
        env["SUPERSET_APP_ROOT"] = "/from-env"
        with patch.dict(os.environ, env, clear=True):
            app = create_app()

        assert isinstance(app.wsgi_app, AppRootMiddleware)
        assert app.wsgi_app.app_root == "/from-env"

    @patch("superset.initialization.SupersetAppInitializer.init_app")
    def test_env_var_takes_precedence_over_config(self, mock_init_app):
        """SUPERSET_APP_ROOT env var wins over APPLICATION_ROOT config."""
        env = os.environ.copy()
        env.pop("SUPERSET_CONFIG", None)
        env["SUPERSET_APP_ROOT"] = "/from-env"
        with (
            patch.dict(os.environ, env, clear=True),
            patch("superset.config.APPLICATION_ROOT", "/from-config", create=True),
        ):
            app = create_app()

        assert isinstance(app.wsgi_app, AppRootMiddleware)
        assert app.wsgi_app.app_root == "/from-env"

    @patch("superset.initialization.SupersetAppInitializer.init_app")
    def test_param_takes_precedence_over_env_var(self, mock_init_app):
        """superset_app_root param wins over SUPERSET_APP_ROOT env var."""
        env = os.environ.copy()
        env.pop("SUPERSET_CONFIG", None)
        env["SUPERSET_APP_ROOT"] = "/from-env"
        with patch.dict(os.environ, env, clear=True):
            app = create_app(superset_app_root="/from-param")

        assert isinstance(app.wsgi_app, AppRootMiddleware)
        assert app.wsgi_app.app_root == "/from-param"


class TestCheckDefaultSecrets:
    """Tests for SupersetAppInitializer.check_default_secrets()."""

    def _make_initializer(
        self, config: dict[str, object], debug: bool = False, testing: bool = False
    ) -> SupersetAppInitializer:
        mock_app = MagicMock()
        mock_app.debug = debug
        mock_app.config = config
        config.setdefault("TESTING", testing)
        initializer = SupersetAppInitializer(mock_app)
        return initializer

    @patch("superset.initialization.logger")
    def test_no_warning_when_all_secrets_changed(self, mock_logger: MagicMock) -> None:
        """No warning or exit when all secrets are overridden."""
        config = {
            "SECRET_KEY": "a-very-secure-production-key-1234567890",
            "GUEST_TOKEN_JWT_SECRET": "another-secure-token-abcdefgh",
            "SMTP_PASSWORD": "real-smtp-password",
            "GLOBAL_ASYNC_QUERIES_JWT_SECRET": "a" * 32,
            "TESTING": False,
        }
        initializer = self._make_initializer(config, debug=False)
        # Should not raise or exit
        initializer.check_default_secrets()
        # _log_config_warning should not have been called
        mock_logger.warning.assert_not_called()
        mock_logger.error.assert_not_called()

    @patch("superset.initialization.logger")
    def test_warning_in_debug_mode_with_defaults(self, mock_logger: MagicMock) -> None:
        """Emits warning but does not exit in debug mode."""
        config = {
            "SECRET_KEY": CHANGE_ME_SECRET_KEY,
            "GUEST_TOKEN_JWT_SECRET": CHANGE_ME_GUEST_TOKEN_JWT_SECRET,
            "SMTP_PASSWORD": "superset",
            "GLOBAL_ASYNC_QUERIES_JWT_SECRET": "test-secret-change-me",
            "TESTING": False,
        }
        initializer = self._make_initializer(config, debug=True)
        # Should not raise SystemExit
        initializer.check_default_secrets()
        # Should log warning about insecure secrets
        mock_logger.warning.assert_called()
        warning_calls = [str(c) for c in mock_logger.warning.call_args_list]
        assert any("Insecure default secrets" in c for c in warning_calls)

    @patch("superset.initialization.logger")
    def test_warning_in_testing_mode_with_defaults(
        self, mock_logger: MagicMock
    ) -> None:
        """Emits warning but does not exit in testing mode."""
        config = {
            "SECRET_KEY": CHANGE_ME_SECRET_KEY,
            "GUEST_TOKEN_JWT_SECRET": CHANGE_ME_GUEST_TOKEN_JWT_SECRET,
            "SMTP_PASSWORD": "superset",
            "GLOBAL_ASYNC_QUERIES_JWT_SECRET": "test-secret-change-me",
            "TESTING": True,
        }
        initializer = self._make_initializer(config, debug=False, testing=True)
        # Should not raise SystemExit
        initializer.check_default_secrets()
        mock_logger.warning.assert_called()

    @patch("superset.initialization.is_test", return_value=False)
    @patch("superset.initialization.logger")
    def test_exits_in_production_with_defaults(
        self, mock_logger: MagicMock, mock_is_test: MagicMock
    ) -> None:
        """Calls sys.exit(1) in production mode when defaults are detected."""
        config = {
            "SECRET_KEY": CHANGE_ME_SECRET_KEY,
            "GUEST_TOKEN_JWT_SECRET": "secure-override",
            "SMTP_PASSWORD": "superset",
            "GLOBAL_ASYNC_QUERIES_JWT_SECRET": "test-secret-change-me",
            "TESTING": False,
        }
        initializer = self._make_initializer(config, debug=False)
        with pytest.raises(SystemExit) as exc_info:
            initializer.check_default_secrets()
        assert exc_info.value.code == 1
        mock_logger.error.assert_called()

    @patch("superset.initialization.logger")
    def test_partial_defaults_detected(self, mock_logger: MagicMock) -> None:
        """Only keys still at default are reported."""
        config = {
            "SECRET_KEY": "safe-key-override",
            "GUEST_TOKEN_JWT_SECRET": "safe-guest-override",
            "SMTP_PASSWORD": "superset",  # still default
            "GLOBAL_ASYNC_QUERIES_JWT_SECRET": "a" * 32,
            "TESTING": False,
        }
        initializer = self._make_initializer(config, debug=True)
        initializer.check_default_secrets()
        warning_calls = [str(c) for c in mock_logger.warning.call_args_list]
        joined = " ".join(warning_calls)
        assert "SMTP_PASSWORD" in joined
        assert "SECRET_KEY" not in joined

    def test_default_secret_values_contains_expected_keys(self) -> None:
        """DEFAULT_SECRET_VALUES includes the four required entries."""
        assert "SECRET_KEY" in DEFAULT_SECRET_VALUES
        assert "GUEST_TOKEN_JWT_SECRET" in DEFAULT_SECRET_VALUES
        assert "SMTP_PASSWORD" in DEFAULT_SECRET_VALUES
        assert "GLOBAL_ASYNC_QUERIES_JWT_SECRET" in DEFAULT_SECRET_VALUES
