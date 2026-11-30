# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

### Feat

- **grammar**: require declaration order with imports before patterns and definition before use
- **grammar**: group alternatives as typed sequences; wildcard dual role, import interleaving, empty-pipeline rejection

### Refactor

- **lib**: update lib.py comments to avoid doc drift compared to grammar and regenerate py/js
- **core**: parse errors yield no program instead of an empty one

## 0.3.0 (2026-11-24)

### Feat

- **core**: improve canopus-dsl robustness (#1)

## v0.1.0 (2026-05-21)

### Feat

- **imports**: Add imports instruction for others patterns 'in scope'
- **js**: Add canopus-dsl javascript library
- **grammar**: Add support for comments in grammar
- **antlr**: Add base DSL grammar and antlr parser/listener

### Refactor

- **utils**: Add the utils subpackage to ease canopus_dsl usage
- **package**: Restructure the repo for canopus_dsl as a package
