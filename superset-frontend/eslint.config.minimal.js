/**
 * Licensed to the Apache Software Foundation (ASF) under one
 * or more contributor license agreements.  See the NOTICE file
 * distributed with this work for additional information
 * regarding copyright ownership.  The ASF licenses this file
 * to you under the Apache License, Version 2.0 (the
 * "License"); you may not use this file except in compliance
 * with the License.  You may obtain a copy of the License at
 *
 *   http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing,
 * software distributed under the License is distributed on an
 * "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
 * KIND, either express or implied.  See the License for the
 * specific language governing permissions and limitations
 * under the License.
 */

// Register TypeScript require hook so ESLint can load .ts plugin files
require('tsx/cjs');

const globals = require('globals');
const prettierPlugin = require('eslint-plugin-prettier');
const babelParser = require('@babel/eslint-parser');

const themeColorsPlugin = require('./eslint-rules/eslint-plugin-theme-colors/index.ts');
const iconsPlugin = require('./eslint-rules/eslint-plugin-icons/index.ts');
const i18nStringsPlugin = require('./eslint-rules/eslint-plugin-i18n-strings/index.ts');

/**
 * MINIMAL ESLint config - ONLY for rules OXC doesn't support
 * This config is designed to be run alongside OXC linter
 *
 * Only covers:
 * - Custom Superset plugins (theme-colors, icons, i18n)
 * - Prettier formatting
 */
module.exports = [
  // Global ignores
  {
    ignores: [
      'node_modules/**',
      'dist/**',
      'build/**',
      '.next/**',
      'coverage/**',
      '**/*.min.js',
      'vendor/**',
      'packages/**',
      'plugins/**',
      '**/*.generated.*',
      '*.config.js',
      'webpack.*',
      '*.js',
      '*.json',
    ],
  },

  // Main config
  {
    plugins: {
      'theme-colors': themeColorsPlugin,
      icons: iconsPlugin,
      'i18n-strings': i18nStringsPlugin,
      prettier: prettierPlugin,
    },
    languageOptions: {
      parser: babelParser,
      parserOptions: {
        ecmaVersion: 2020,
        sourceType: 'module',
        ecmaFeatures: {
          jsx: true,
        },
        requireConfigFile: false,
        babelOptions: {
          presets: ['@babel/preset-react', '@babel/preset-env'],
        },
      },
      globals: {
        ...globals.browser,
        ...globals.node,
        ...globals.es2020,
      },
    },
    linterOptions: {
      reportUnusedDisableDirectives: false,
    },
    rules: {
      // Prettier integration (formatting)
      'prettier/prettier': 'error',

      // Custom Superset plugins
      'theme-colors/no-literal-colors': 'error',
      'icons/no-fa-icons-usage': 'error',
      'i18n-strings/no-template-vars': 'error',

      // Explicitly turn off all other rules to avoid conflicts
      'import/no-unresolved': 'off',
      'import/extensions': 'off',
      '@typescript-eslint/naming-convention': 'off',
    },
  },

  // Disable custom rules in test/story files
  {
    files: [
      '**/*.test.*',
      '**/*.spec.*',
      '**/*.stories.*',
      '**/test/**',
      '**/tests/**',
      '**/spec/**',
      '**/__tests__/**',
      '**/__mocks__/**',
      'cypress-base/**',
      'packages/superset-ui-core/src/theme/index.tsx',
    ],
    rules: {
      'theme-colors/no-literal-colors': 0,
      'icons/no-fa-icons-usage': 0,
      'i18n-strings/no-template-vars': 0,
    },
  },
];
