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

/**
 * MINIMAL ESLint config - ONLY for rules OXC doesn't support
 * This config is designed to be run alongside OXC linter
 *
 * Only covers:
 * - Custom Superset plugins (theme-colors, icons, i18n)
 * - Prettier formatting
 */

const globals = require('globals');
const prettierPlugin = require('eslint-plugin-prettier');
const themeColorsPlugin = require('eslint-plugin-theme-colors');
const iconsPlugin = require('eslint-plugin-icons');
const i18nStringsPlugin = require('eslint-plugin-i18n-strings');

module.exports = [
  {
    ignores: [
      'node_modules',
      'dist',
      'build',
      '.next',
      'coverage',
      '*.min.js',
      'vendor',
      'packages/**',
      'plugins/**',
      '*.generated.*',
      '*.config.js',
      'webpack.*',
      '*.js',
      '*.json',
    ],
  },
  {
    files: ['src/**/*.{ts,tsx}'],
    linterOptions: {
      reportUnusedDisableDirectives: false,
    },
    languageOptions: {
      ecmaVersion: 2020,
      sourceType: 'module',
      parserOptions: {
        ecmaFeatures: { jsx: true },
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
    plugins: {
      'theme-colors': themeColorsPlugin,
      icons: iconsPlugin,
      'i18n-strings': i18nStringsPlugin,
      prettier: prettierPlugin,
    },
    rules: {
      'prettier/prettier': 'error',
      'theme-colors/no-literal-colors': 'error',
      'icons/no-fa-icons-usage': 'error',
      'i18n-strings/no-template-vars': 'error',
    },
  },
  {
    files: [
      'src/**/*.test.*',
      'src/**/*.spec.*',
      'src/**/*.stories.*',
      'src/**/test/**',
      'src/**/tests/**',
      'src/**/spec/**',
      'src/**/__tests__/**',
      'src/**/__mocks__/**',
    ],
    rules: {
      'theme-colors/no-literal-colors': 0,
      'icons/no-fa-icons-usage': 0,
      'i18n-strings/no-template-vars': 0,
    },
  },
];
