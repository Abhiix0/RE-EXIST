# Distribution verification

Windows x64 with CPython 3.12.13 built both `reexist-0.1.0-py3-none-any.whl`
and `reexist-0.1.0.tar.gz`. The wheel contains the installed `reexist`
package and entry point. Both artifacts included the integrated runtime
and excluded local environment files, credential files and databases.

Both distributions installed into separate new virtual environments
using runtime constraints exported by
`uv export --locked --no-dev --no-emit-project --no-hashes`.
After the missing registry packages were cached, both clean installs
succeeded offline. Each installed copy passed `reexist --version`,
`reexist --help`, JSON configuration parsing and an empty SQLite
history listing from a disposable directory. Python imported the
package from each environment's site-packages directory.

An empty offline cache cannot perform installation. The first attempt
needed additional public PyPI wheel data. Source installation also
requires the build backend in the cache for offline use.
