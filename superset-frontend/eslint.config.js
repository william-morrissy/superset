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

const js = require('@eslint/js');
const { FlatCompat } = require('@eslint/eslintrc');
const globals = require('globals');
const typescriptEslint = require('@typescript-eslint/eslint-plugin');
const typescriptParser = require('@typescript-eslint/parser');
const babelParser = require('@babel/eslint-parser');
const importPlugin = require('eslint-plugin-import');
const lodashPlugin = require('eslint-plugin-lodash');
const prettierPlugin = require('eslint-plugin-prettier');
const reactPreferFunctionComponent = require('eslint-plugin-react-prefer-function-component');
const reactYouMightNotNeedAnEffect = require('eslint-plugin-react-you-might-not-need-an-effect');
const jestDomPlugin = require('eslint-plugin-jest-dom');
const noOnlyTestsPlugin = require('eslint-plugin-no-only-tests');
const testingLibraryPlugin = require('eslint-plugin-testing-library');
const jsxA11yPlugin = require('eslint-plugin-jsx-a11y');
const themeColorsPlugin = require('./eslint-rules/eslint-plugin-theme-colors');
const iconsPlugin = require('./eslint-rules/eslint-plugin-icons');
const i18nStringsPlugin = require('./eslint-rules/eslint-plugin-i18n-strings');

const path = require('path');
const packageConfig = require('./package.json');

const compat = new FlatCompat({
  baseDirectory: __dirname,
  recommendedConfig: js.configs.recommended,
});

const importCoreModules = [];
Object.entries(packageConfig.dependencies).forEach(([pkg]) => {
  if (/@superset-ui/.test(pkg)) {
    importCoreModules.push(pkg);
  }
});

// Ignore patterns for production mode
let ignorePatterns = [];
if (process.env.NODE_ENV === 'production') {
  ignorePatterns = [
    '*.test.{js,ts,jsx,tsx}',
    'plugins/**/test/**/*',
    'packages/**/test/**/*',
    'packages/generator-superset/**/*',
  ];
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

// Base config for all JS/JSX/TS/TSX files
const baseConfig = {
  files: ['**/*.{js,jsx,ts,tsx}'],
  linterOptions: {
    reportUnusedDisableDirectives: 'warn',
  },
  plugins: {
    import: importPlugin,
    lodash: lodashPlugin,
    'jsx-a11y': jsxA11yPlugin,
    'theme-colors': themeColorsPlugin,
    icons: iconsPlugin,
    'i18n-strings': i18nStringsPlugin,
    'react-prefer-function-component': reactPreferFunctionComponent,
    'react-you-might-not-need-an-effect': reactYouMightNotNeedAnEffect,
    prettier: prettierPlugin,
  },
  languageOptions: {
    ecmaVersion: 2020,
    sourceType: 'module',
    parser: babelParser,
    parserOptions: {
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
          '**/eslint.config.js',
        ],
        optionalDependencies: false,
      },
    ],

    // React plugin overrides
    'react-prefer-function-component/react-prefer-function-component': 1,

    // React effect best practices
    'react-you-might-not-need-an-effect/no-pass-live-state-to-parent': 'error',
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
        selector: 'ImportNamespaceSpecifier[parent.source.value!=/^(\\.|src)/]',
        message: 'Wildcard imports are not allowed',
      },
    ],
  },
};

// TypeScript files config
const typescriptConfig = {
  files: ['**/*.ts', '**/*.tsx'],
  plugins: {
    '@typescript-eslint': typescriptEslint,
  },
  languageOptions: {
    parser: typescriptParser,
    parserOptions: {
      ecmaFeatures: {
        jsx: true,
      },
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
    // TypeScript-specific rule overrides
    '@typescript-eslint/ban-ts-ignore': 0,
    '@typescript-eslint/ban-ts-comment': 0,
    '@typescript-eslint/ban-types': 0,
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
    'no-undef': 'off',
    'no-unused-vars': 'off',
    'no-use-before-define': 'off',
    'no-shadow': 'off',
    'no-redeclare': 'off',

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
};

// Ban JavaScript files in src/
const banJsInSrc = {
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
};

// Ban JavaScript files in plugins/
const banJsInPlugins = {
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
};

// Ban JavaScript files in packages/ (with exceptions)
const banJsInPackages = {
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
};

// Packages directory config
const packagesConfig = {
  files: ['packages/**/*.{js,jsx,ts,tsx}'],
  rules: {
    'import/no-extraneous-dependencies': ['error', { devDependencies: true }],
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
};

// Plugins directory config
const pluginsConfig = {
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
};

// Components and theme directory config
const componentsConfig = {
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
};

// Test files config
const testFilesConfig = {
  files: [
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
  ],
  ignores: ['cypress-base/cypress/**/*'],
  plugins: {
    'jest-dom': jestDomPlugin,
    'no-only-tests': noOnlyTestsPlugin,
    'testing-library': testingLibraryPlugin,
  },
  rules: {
    ...jestDomPlugin.configs['flat/recommended']?.rules,
    'import/no-extraneous-dependencies': ['error', { devDependencies: true }],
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
};

// Disable theme rules for test/story files
const disableThemeRulesForTests = {
  files: [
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
    'cypress-base/cypress/**/*',
    '**/Stories.tsx',
    'packages/superset-ui-core/src/theme/index.tsx',
  ],
  rules: {
    'theme-colors/no-literal-colors': 0,
    'icons/no-fa-icons-usage': 0,
    'i18n-strings/no-template-vars': 0,
    'no-restricted-imports': 0,
  },
};

// Package stories/overview/fixtures
const packageStoriesConfig = {
  files: [
    'packages/**/*.stories.*',
    'packages/**/*.overview.*',
    'packages/**/fixtures.*',
  ],
  rules: {
    'import/no-extraneous-dependencies': 'off',
  },
};

// Playwright files
const playwrightConfig = {
  files: ['playwright/**/*.ts', 'playwright/**/*.js'],
  rules: {
    'import/no-extraneous-dependencies': ['error', { devDependencies: true }],
  },
};

// Global ignores (migrated from .eslintignore)
const globalIgnores = {
  ignores: [
    '**/*{.,-}min.js',
    '**/*.sh',
    'coverage/**',
    'dist/*',
    'src/assets/images/*',
    'node_modules/**',
    '**/node_modules/**',
    'vendor/*',
    'docs/*',
    'src/dashboard/deprecated/*',
    'src/temp/*',
    '*.d.ts',
    'esm/',
    'lib/',
    'tmp/',
    'storybook-static/',
    'build/**',
    '.temp_cache/**',
    ...ignorePatterns,
  ],
};

module.exports = [
  globalIgnores,
  js.configs.recommended,
  baseConfig,
  typescriptConfig,
  banJsInSrc,
  banJsInPlugins,
  banJsInPackages,
  packagesConfig,
  pluginsConfig,
  componentsConfig,
  testFilesConfig,
  disableThemeRulesForTests,
  packageStoriesConfig,
  playwrightConfig,
];
