# a14. [Publishing installable release packages](a14_published_packages_test.py)

## a14.1 packing release targets

### a14.1.2 installs airlock from its python wheel

### a14.1.3 starts cerberus with its declared runtime dependencies

Airlock builds a Python wheel and source archive. The wheel must install in an isolated environment and expose the release CLI.

Cerberus starts from an isolated wheel installation, with its workspace Airlock dependency supplied as a built wheel.
