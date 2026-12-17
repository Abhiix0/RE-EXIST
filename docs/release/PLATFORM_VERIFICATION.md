# Platform verification

| Platform | Result |
| --- | --- |
| Windows x64, CPython 3.12.13 | Locked engineering gates, terminal and JSON tests, wheel and source distribution builds and isolated installations passed. |
| Windows x64, CPython 3.13.14 | A separate locked environment passed 636 tests with three optional live skips. The CLI version and configuration JSON also passed. |
| Linux | The only WSL distribution was the stopped Docker Desktop utility distribution. The Docker Linux engine was unavailable. The Ubuntu CI job remains configured for future runs. |
| macOS | No runner was available in this workspace. |
| CPython 3.14 and newer | No local interpreter was available for execution. |

The Windows subprocess checks include narrow columns, redirected JSON
and `NO_COLOR`. See [distribution verification](DISTRIBUTION_VERIFICATION.md)
for installation details. These results describe the actual host and interpreters.
