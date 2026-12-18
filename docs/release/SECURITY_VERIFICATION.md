# Release security verification

The 2026-12-17 dependency audit submitted the 60 locked public PyPI
package names and versions to OSV's batched advisory endpoint. The initial
scan identified one advisory against the development-only pytest 8.4.2
dependency. OSV associates GHSA-6w46-j5rx-g56g and PYSEC-2026-1845 with
CVE-2025-71176 and records 9.0.3 as the first fixed pytest release.
[OSV batch query documentation](https://google.github.io/osv.dev/post-v1-querybatch/)
[OSV advisory record](https://osv.dev/vulnerability/PYSEC-2026-1845)

The development requirements now require a patched pytest and a compatible
pytest-asyncio. The updated lock resolved pytest 9.2.0 and pytest-asyncio 1.5.0.
A repeat OSV query returned zero advisories for all 60 locked public PyPI
package versions. Runtime dependency declarations were preserved.

A tracked-tree scan found zero files matching common GitHub, Groq, AWS
credential and private-key patterns. The tracked environment file is an
example. Both archives excluded live environment files and databases.
Forty-two targeted security regressions passed before the dependency update.
The full regression suite was rerun with the updated development stack.

This audit covers the checked lockfile and specified secret signatures.
It leaves host configuration, unpublished advisories, other token formats
and historical secret exposure outside its measured scope.
