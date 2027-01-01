# Testing principles

**Tests and their supporting code should exercise production functionality exclusively through its declared public interfaces.**

The same boundary applies to fixtures, helpers and type annotations. Arrange inputs and substitute external dependencies. Assert observable behaviour.

## Python CLI tests

Use Typer for CLI commands and Rich for presentation. Test every Python CLI in process with `typer.testing.CliRunner`. Import the public `app` from the CLI entry module and call `runner.invoke(app, args)`. Assert the exit code and the relevant stdout or stderr. Use `result.output` when checking their combined order.

Use the installed command in an isolated process when the behaviour itself requires a real terminal, process replacement or OS privileges.
