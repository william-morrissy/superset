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

import { createRequire } from 'module';
import path from 'path';
import process from 'process';
import { fileURLToPath } from 'url';

import { fixupPluginRules } from '@eslint/compat';
import eslintJs from '@eslint/js';
import tseslint from 'typescript-eslint';
import globals from 'globals';
import eslintConfigPrettier from 'eslint-config-prettier';
import importPlugin from 'eslint-plugin-import';
import prettierPlugin from 'eslint-plugin-prettier';
import lodashPlugin from 'eslint-plugin-lodash';
import noOnlyTestsPlugin from 'eslint-plugin-no-only-tests';
import reactPreferFunctionComponentPlugin from 'eslint-plugin-react-prefer-function-component';
import reactYouMightNotNeedAnEffectPlugin from 'eslint-plugin-react-you-might-not-need-an-effect';
import jestDomPlugin from 'eslint-plugin-jest-dom';
import testingLibraryPlugin from 'eslint-plugin-testing-library';
import storybook from 'eslint-plugin-storybook';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Use createRequire for CJS-only custom plugins (TypeScript sources loaded via tsx)
const require = createRequire(import.meta.url);

// Register TypeScript require hook so custom .ts plugin files can be loaded
require('tsx/cjs');

const themeColorsPlugin = require('./eslint-rules/eslint-plugin-theme-colors');
const iconsPlugin = require('./eslint-rules/eslint-plugin-icons');
const i18nStringsPlugin = require('./eslint-rules/eslint-plugin-i18n-strings');

const packageConfig = require('./package.json');

const importCoreModules = [];
Object.entries(packageConfig.dependencies).forEach(([pkg]) => {
  if (/@superset-ui/.test(pkg)) {
    importCoreModules.push(pkg);
  }
});

// Ignore patterns (replaces .eslintignore)
const ignorePatterns = [
  '**/*{.,-}min.js',
  '**/*.sh',
  'coverage/**',
  'dist/*',
  'src/assets/images/*',
  'node_modules/*',
  'node_modules*/*',
  'vendor/*',
  'docs/*',
  'src/dashboard/deprecated/*',
  'src/temp/*',
  '**/node_modules',
  '**/*.d.ts',
  'coverage/',
  'esm/',
  'lib/',
  'tmp/',
  'storybook-static/',
];

// Production-only ignore patterns
if (process.env.NODE_ENV === 'production') {
  ignorePatterns.push(
    '*.test.{js,ts,jsx,tsx}',
    'plugins/**/test/**/*',
    'packages/**/test/**/*',
    'packages/generator-superset/**/*',
  );
}

const restrictedImportsRules = {
  'no-design-icons': {
    name: '@ant-design/icons',
    message:
      'Avoid importing icons directly from @ant-design/icons. Use the src/components/Icons component instead.',
  },
  'no-moment': {
    name: 'moment',
    message:
      'Please use the dayjs library instead of moment.js. See https://day.js.org',
  },
  'no-lodash-memoize': {
    name: 'lodash/memoize',
    message: 'Lodash Memoize is unsafe! Please use memoize-one instead',
  },
  'no-testing-library-react': {
    name: '@superset-ui/core/spec',
    message: 'Please use spec/helpers/testing-library instead',
  },
  'no-testing-library-react-dom-utils': {
    name: '@testing-library/react-dom-utils',
    message: 'Please use spec/helpers/testing-library instead',
  },
  'no-antd': {
    name: 'antd',
    message: 'Please import Ant components from the index of src/components',
  },
  'no-superset-theme': {
    name: '@superset-ui/core',
    importNames: ['supersetTheme'],
    message:
      'Please use the theme directly from the ThemeProvider rather than importing supersetTheme.',
  },
  'no-query-string': {
    name: 'query-string',
    message: 'Please use the URLSearchParams API instead of query-string.',
  },
  'no-jest-mock-console': {
    name: 'jest-mock-console',
    message: 'Please use native Jest spies, i.e. jest.spyOn(console, "warn")',
  },
};

// Test file patterns (shared across multiple config overrides)
const testFilePatterns = [
  '**/*.test.ts',
  '**/*.test.tsx',
  '**/*.test.js',
  '**/*.test.jsx',
  '**/*.stories.tsx',
  '**/*.stories.jsx',
  '**/fixtures.*',
  '**/test/**/*',
  '**/tests/**/*',
  'spec/**/*',
  '**/fixtures/**/*',
  '**/__mocks__/**/*',
  '**/spec/**/*',
];

export default tseslint.config(
  // Global ignores
  {
    ignores: ignorePatterns,
  },

  // Base recommended config (replaces 'eslint:recommended')
  eslintJs.configs.recommended,

  // Storybook flat recommended config
  ...storybook.configs['flat/recommended'],

  // Prettier config (replaces 'prettier' in extends — disables conflicting rules)
  eslintConfigPrettier,

  // Base config for all JS/TS files
  {
    files: ['**/*.{js,jsx,ts,tsx}'],
    plugins: {
      import: fixupPluginRules(importPlugin),
      lodash: fixupPluginRules(lodashPlugin),
      'theme-colors': themeColorsPlugin,
      icons: iconsPlugin,
      'i18n-strings': i18nStringsPlugin,
      'react-prefer-function-component': fixupPluginRules(
        reactPreferFunctionComponentPlugin,
      ),
      'react-you-might-not-need-an-effect': fixupPluginRules(
        reactYouMightNotNeedAnEffectPlugin,
      ),
      prettier: prettierPlugin,
    },
    languageOptions: {
      ecmaVersion: 2020,
      sourceType: 'module',
      parser: tseslint.parser,
      parserOptions: {
        ecmaFeatures: { jsx: true },
      },
      globals: {
        ...globals.browser,
        ...globals.node,
        ...globals.es2020,
      },
    },
    settings: {
      'import/resolver': {
        node: {
          extensions: ['.js', '.jsx', '.ts', '.tsx', '.json'],
          moduleDirectory: ['node_modules', '.'],
        },
        typescript: {
          alwaysTryTypes: true,
          project: [
            './tsconfig.json',
            './packages/superset-ui-core/tsconfig.json',
            './packages/superset-ui-chart-controls/',
            './plugins/*/tsconfig.json',
          ],
        },
      },
      'import/core-modules': importCoreModules,
      react: {
        version: 'detect',
      },
    },
    rules: {
      // Prettier integration
      'prettier/prettier': 'error',

      // Custom Superset rules
      'theme-colors/no-literal-colors': 'error',
      'icons/no-fa-icons-usage': 'error',
      'i18n-strings/no-template-vars': 'error',

      // Core ESLint overrides for Superset
      'no-console': 'warn',
      'no-unused-vars': 'off',
      camelcase: [
        'error',
        {
          allow: ['^UNSAFE_', '__REDUX_DEVTOOLS_EXTENSION_COMPOSE__'],
          properties: 'never',
        },
      ],
      'prefer-destructuring': ['error', { object: true, array: false }],
      'no-prototype-builtins': 0,
      curly: 'off',

      // Import plugin overrides
      'import/extensions': [
        'error',
        'ignorePackages',
        {
          js: 'never',
          jsx: 'never',
          ts: 'never',
          tsx: 'never',
        },
      ],
      'import/no-cycle': 0,
      'import/prefer-default-export': 0,
      'import/no-named-as-default-member': 0,
      'import/no-extraneous-dependencies': [
        'error',
        {
          devDependencies: [
            'test/**',
            'tests/**',
            'spec/**',
            '**/__tests__/**',
            '**/__mocks__/**',
            '*.test.{js,jsx,ts,tsx}',
            '*.spec.{js,jsx,ts,tsx}',
            '**/*.test.{js,jsx,ts,tsx}',
            '**/*.spec.{js,jsx,ts,tsx}',
            '**/jest.config.js',
            '**/jest.setup.js',
            '**/webpack.config.js',
            '**/webpack.config.*.js',
            '**/.eslintrc*.js',
            '**/eslint.config.*',
          ],
          optionalDependencies: false,
        },
      ],

      // React plugin overrides
      'react-prefer-function-component/react-prefer-function-component': 1,

      // React effect best practices
      'react-you-might-not-need-an-effect/no-pass-live-state-to-parent':
        'error',
      'react-you-might-not-need-an-effect/no-initialize-state': 'error',
      'react-you-might-not-need-an-effect/no-reset-all-state-on-prop-change':
        'error',
      'react-you-might-not-need-an-effect/no-chain-state-updates': 'error',
      'react-you-might-not-need-an-effect/no-event-handler': 'error',
      'react-you-might-not-need-an-effect/no-derived-state': 'error',
      'react-you-might-not-need-an-effect/no-adjust-state-on-prop-change':
        'error',
      'react-you-might-not-need-an-effect/no-pass-data-to-parent': 'error',

      // Lodash
      'lodash/import-scope': [2, 'member'],

      // Restricted imports
      'no-restricted-imports': [
        'error',
        {
          paths: Object.values(restrictedImportsRules).filter(Boolean),
          patterns: ['antd/*'],
        },
      ],

      // Temporarily disabled for migration
      'no-unsafe-optional-chaining': 0,
      'no-import-assign': 0,
      'import/no-relative-packages': 0,
      'no-promise-executor-return': 0,
      'import/no-import-module-exports': 0,

      // Restrict certain syntax patterns
      'no-restricted-syntax': [
        'error',
        {
          selector:
            "ImportDeclaration[source.value='react'] :matches(ImportDefaultSpecifier, ImportNamespaceSpecifier)",
          message:
            'Default React import is not required due to automatic JSX runtime in React 16.4',
        },
        {
          selector:
            'ImportNamespaceSpecifier[parent.source.value!=/^(\\\\.|src)/]',
          message: 'Wildcard imports are not allowed',
        },
      ],
    },
  },

  // Ban JavaScript files in src/
  {
    files: ['src/**/*.js', 'src/**/*.jsx'],
    rules: {
      'no-restricted-syntax': [
        'error',
        {
          selector: 'Program',
          message:
            'JavaScript files are not allowed in src/. Please use TypeScript (.ts/.tsx) instead.',
        },
      ],
    },
  },

  // Ban JavaScript files in plugins/
  {
    files: ['plugins/**/src/**/*.js', 'plugins/**/src/**/*.jsx'],
    rules: {
      'no-restricted-syntax': [
        'error',
        {
          selector: 'Program',
          message:
            'JavaScript files are not allowed in plugins/. Please use TypeScript (.ts/.tsx) instead.',
        },
      ],
    },
  },

  // Ban JavaScript files in packages/ (with exceptions)
  {
    files: ['packages/**/src/**/*.js', 'packages/**/src/**/*.jsx'],
    ignores: [
      'packages/generator-superset/**/*',
      'packages/**/__mocks__/**/*',
    ],
    rules: {
      'no-restricted-syntax': [
        'error',
        {
          selector: 'Program',
          message:
            'JavaScript files are not allowed in packages/. Please use TypeScript (.ts/.tsx) instead.',
        },
      ],
    },
  },

  // TypeScript-specific overrides
  {
    files: ['**/*.ts', '**/*.tsx'],
    extends: [...tseslint.configs.recommended],
    languageOptions: {
      parser: tseslint.parser,
      parserOptions: {
        ecmaFeatures: { jsx: true },
        tsconfigRootDir: __dirname,
        project: ['./tsconfig.json'],
      },
    },
    settings: {
      'import/resolver': {
        typescript: {},
      },
    },
    rules: {
      '@typescript-eslint/ban-ts-ignore': 0,
      '@typescript-eslint/ban-ts-comment': 0,
      '@typescript-eslint/ban-types': 0,
      '@typescript-eslint/no-empty-object-type': 0,
      '@typescript-eslint/no-unsafe-function-type': 0,
      '@typescript-eslint/no-wrapper-object-types': 0,
      '@typescript-eslint/naming-convention': [
        'error',
        {
          selector: 'enum',
          format: ['PascalCase'],
        },
        {
          selector: 'enumMember',
          format: ['PascalCase'],
        },
      ],
      '@typescript-eslint/no-empty-function': 0,
      '@typescript-eslint/no-explicit-any': 0,
      '@typescript-eslint/no-use-before-define': 'error',
      '@typescript-eslint/no-non-null-assertion': 0,
      '@typescript-eslint/explicit-function-return-type': 0,
      '@typescript-eslint/explicit-module-boundary-types': 0,
      '@typescript-eslint/no-unused-vars': 'warn',
      '@typescript-eslint/prefer-optional-chain': 'error',

      // Disable base rules that conflict with TS versions
      'no-unused-vars': 'off',
      'no-use-before-define': 'off',
      'no-shadow': 'off',

      // Import overrides for TypeScript
      'import/extensions': [
        'error',
        'ignorePackages',
        {
          js: 'never',
          jsx: 'never',
          ts: 'never',
          tsx: 'never',
        },
      ],
    },
  },

  // Packages overrides
  {
    files: ['packages/**/*.{js,jsx,ts,tsx}'],
    rules: {
      'import/no-extraneous-dependencies': [
        'error',
        { devDependencies: true },
      ],
      'no-restricted-imports': [
        'error',
        {
          paths: [
            restrictedImportsRules['no-moment'],
            restrictedImportsRules['no-lodash-memoize'],
            restrictedImportsRules['no-superset-theme'],
          ],
          patterns: [],
        },
      ],
    },
  },

  // Plugins overrides
  {
    files: ['plugins/**/*.{js,jsx,ts,tsx}'],
    rules: {
      'no-restricted-imports': [
        'error',
        {
          paths: [
            restrictedImportsRules['no-moment'],
            restrictedImportsRules['no-lodash-memoize'],
          ],
          patterns: [],
        },
      ],
    },
  },

  // Components and theme overrides
  {
    files: ['src/components/**/*.{js,jsx,ts,tsx}', 'src/theme/**/*.{js,jsx,ts,tsx}'],
    rules: {
      'no-restricted-imports': [
        'error',
        {
          paths: Object.values(restrictedImportsRules).filter(
            r => r.name !== 'antd',
          ),
          patterns: [],
        },
      ],
    },
  },

  // Test file overrides
  {
    files: testFilePatterns,
    ignores: ['cypress-base/cypress/**/*'],
    plugins: {
      'jest-dom': fixupPluginRules(jestDomPlugin),
      'no-only-tests': noOnlyTestsPlugin,
      'testing-library': fixupPluginRules(testingLibraryPlugin),
    },
    rules: {
      ...jestDomPlugin.configs.recommended.rules,
      ...testingLibraryPlugin.configs['flat/react'].rules,

      'import/no-extraneous-dependencies': [
        'error',
        { devDependencies: true },
      ],
      'prefer-promise-reject-errors': 0,
      'max-classes-per-file': 0,

      // Temporary for migration
      'testing-library/await-async-queries': 0,
      'testing-library/await-async-utils': 0,
      'testing-library/no-await-sync-events': 0,
      'testing-library/no-render-in-lifecycle': 0,
      'testing-library/no-unnecessary-act': 0,
      'testing-library/no-wait-for-multiple-assertions': 0,
      'testing-library/prefer-screen-queries': 0,
      'testing-library/await-async-events': 0,
      'testing-library/no-node-access': 0,
      'testing-library/no-wait-for-side-effects': 0,
      'testing-library/prefer-presence-queries': 0,
      'testing-library/render-result-naming-convention': 0,
      'testing-library/no-container': 0,
      'testing-library/prefer-find-by': 0,
      'testing-library/no-manual-cleanup': 0,

      'no-restricted-syntax': [
        'error',
        {
          selector:
            "ImportDeclaration[source.value='react'] :matches(ImportDefaultSpecifier, ImportNamespaceSpecifier)",
          message:
            'Default React import is not required due to automatic JSX runtime in React 16.4',
        },
      ],
      'no-restricted-imports': 0,
    },
  },

  // Disable custom rules for test/fixture/story/theme files
  {
    files: [
      ...testFilePatterns,
      'cypress-base/cypress/**/*',
      'Stories.tsx',
      'packages/superset-ui-core/src/theme/index.tsx',
    ],
    rules: {
      'theme-colors/no-literal-colors': 0,
      'icons/no-fa-icons-usage': 0,
      'i18n-strings/no-template-vars': 0,
      'no-restricted-imports': 0,
    },
  },

  // Package stories/fixtures overrides
  {
    files: [
      'packages/**/*.stories.*',
      'packages/**/*.overview.*',
      'packages/**/fixtures.*',
    ],
    rules: {
      'import/no-extraneous-dependencies': 'off',
    },
  },

  // Playwright files
  {
    files: ['playwright/**/*.ts', 'playwright/**/*.js'],
    rules: {
      'import/no-extraneous-dependencies': [
        'error',
        { devDependencies: true },
      ],
    },
  },
);
