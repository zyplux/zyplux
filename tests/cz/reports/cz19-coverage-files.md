# cz19. [Coverage files](cz19-coverage-files.test.ts)

## cz19.1 selecting files for coverage

### cz19.1.1 counts untested TypeScript wherever the source oracle requires tests

**Feature** — New TypeScript sources that require tests count towards coverage even before a test imports them.

**Test** — Supply a new package, scripts, declarations, Python and a TypeScript file with `needs_tests` disabled. Check that only the required executable TypeScript paths reach the coverage list.
