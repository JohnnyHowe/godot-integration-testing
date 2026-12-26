# Integration Test User Data Isolation

Integration tests that read from or write to `user://` should not use the normal
game data directory. Sharing that directory can make tests depend on existing
player data, leak state between test cases, or interfere with concurrently
running tests.

Godot 4.6 does not provide a `--user-data-dir` command-line option. Instead, the
integration test runner can give each test case a unique custom user directory
before loading the test.

Godot documents the relevant settings in the
[ProjectSettings reference](https://docs.godotengine.org/en/4.6/classes/class_projectsettings.html#class-projectsettings-property-application-config-use-custom-user-dir).

## Pass a Unique Directory Name

Generate a unique directory name in `CaseRunner` and pass it to the GDScript
runner as a user argument:

```python
from uuid import uuid4


TEST_USER_DIR_ARG_NAME = "test_user_dir_name"


def _build_command(self) -> List[str]:
    test_user_dir_name = f"dwarfhold-integration-tests/{uuid4()}"

    command = [self._godot_executable_path]

    if self._headless:
        command.append("--headless")

    command.extend([
        "--script",
        find_godot_runner(),
        "--",
        f'test_script_path="{self._path_to_cmd_str(self._test_script_path)}"',
        f'{TEST_USER_DIR_ARG_NAME}="{test_user_dir_name}"',
    ])

    return list(self._converted_paths_to_str(command))
```

This produces a different directory name for every case, such as:

```text
dwarfhold-integration-tests/5bb2f061-7713-4664-b6ef-c83eadd850b6
```

## Configure Godot Before Loading the Test

In `runner.gd`, apply the custom directory settings before loading or
instantiating the test:

```gdscript
const TEST_USER_DIR_ARG_NAME := &"test_user_dir_name"


func _initialize() -> void:
    StatusLogger.start_section("Starting Runner")

    var args := UserArgumentParser.parse_cmdline_user_args()

    if not args.has(TEST_USER_DIR_ARG_NAME):
        push_error("Missing test user directory argument.")
        quit(1)
        return

    ProjectSettings.set_setting(
        "application/config/use_custom_user_dir",
        true,
    )
    ProjectSettings.set_setting(
        "application/config/custom_user_dir_name",
        args.get(TEST_USER_DIR_ARG_NAME),
    )

    # Load and run the test only after user:// has been configured.
    _test_instance = TestInstanceLoader.load_from_path(...)
```

The resulting `user://` path resembles:

```text
<OS user data directory>/dwarfhold-integration-tests/<UUID>/
```

This must happen before the test is loaded. It may not isolate an autoload that
accesses `user://` during its own initialization, because autoload initialization
can happen before the runner's `_initialize()` method.

## Isolate the Entire OS Data Root

For stronger isolation on Linux, give the Godot process a temporary
`XDG_DATA_HOME`. A `TemporaryDirectory` also makes cleanup automatic:

```python
import os
import tempfile


with tempfile.TemporaryDirectory(prefix="dwarfhold-test-") as temp_dir:
    environment = os.environ.copy()
    environment["XDG_DATA_HOME"] = temp_dir

    process = subprocess.Popen(
        command,
        cwd=self._godot_project_path,
        env=environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    # Consume output and wait for Godot while the temporary directory exists.
```

This approach isolates anything that accesses `user://`, including code that
runs before the test instance is loaded. It also supports parallel test cases,
provided each process receives its own temporary directory.

Environment variables for the platform data directory differ between operating
systems. `XDG_DATA_HOME` is appropriate for Linux. Windows and macOS need
platform-specific handling and should be tested on those platforms before this
mechanism is enabled there.

## Recommended Design

Use both mechanisms:

1. Create one temporary OS data root for every `CaseRunner.run()` invocation.
2. Pass a unique custom user directory name to the GDScript runner.
3. Configure the project settings before loading the test instance.
4. Keep the temporary directory alive until Godot has exited and all output has
   been consumed.
5. Allow `TemporaryDirectory` to remove the isolated persistence data afterward.

This provides explicit test-level namespacing, safe parallel execution, and
automatic cleanup without touching normal player data.
