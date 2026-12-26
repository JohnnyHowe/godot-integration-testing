import argparse
from pathlib import Path
from queue import Empty, Queue
import subprocess
from threading import Thread
from time import monotonic
from typing import Iterable, List, TextIO

from ..log_parsing.log_line_parser import get_log_type
from ..log_parsing.log_type import LogType
from ..support.find_godot_project import find_godot_project
from ..support.find_godot_runner import find_godot_runner

from .result import CaseResult, ResultStatus


PASSED_MESSAGE = "[Integration Test Status] Test Passed"
TIMED_OUT_MESSAGE = "[Integration Test Status] Test Timed Out"
DEFAULT_PROCESS_TIMEOUT_SECONDS = 120.0
DEFAULT_FIXED_FPS = 30
PROCESS_TERMINATION_TIMEOUT_SECONDS = 1.0
_OUTPUT_COMPLETE = object()


class CaseRunner:
    def __init__(
        self,
        godot_project_path: Path,
        relative_test_script_path: Path,
        godot_executable_path: str = "godot",
        headless: bool = True,
        process_timeout_seconds: float = DEFAULT_PROCESS_TIMEOUT_SECONDS,
        print_live_output: bool = False,
        fixed_fps: int = DEFAULT_FIXED_FPS,
    ) -> None:
        """
        test_script_path must be relative to godot_project_path.
        TODO: make a runner configuration object for project path, executable path, other options
        """
        self._godot_project_path = godot_project_path
        self._test_script_path = relative_test_script_path
        self._godot_executable_path = godot_executable_path
        self._headless = headless
        self._process_timeout_seconds = process_timeout_seconds
        self._print_live_output = print_live_output
        self._fixed_fps = fixed_fps

        if process_timeout_seconds <= 0:
            raise ValueError("process_timeout_seconds must be greater than zero.")
        if fixed_fps < 1:
            raise ValueError("fixed_fps must be at least 1.")

        # TODO raise errors on paths not existing and/or script not being in godot project

    def run(self) -> CaseResult:
        start_time = monotonic()
        command = self._build_command()

        process = subprocess.Popen(
            command,
            cwd=self._godot_project_path,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        passed = False
        timed_out = False
        process_timed_out = False
        failure_reason = None

        output_queue: Queue[str | object] = Queue()
        output_thread = Thread(
            target=_read_output,
            args=(process.stdout, output_queue),
            daemon=True,
        )
        output_thread.start()

        deadline = start_time + self._process_timeout_seconds

        while True:
            remaining_seconds = deadline - monotonic()
            if remaining_seconds <= 0:
                process_timed_out = True
                break

            try:
                output_item = output_queue.get(timeout=remaining_seconds)
            except Empty:
                process_timed_out = True
                break

            if output_item is _OUTPUT_COMPLETE:
                break

            line = str(output_item).rstrip()

            if self._print_live_output:
                print(line, flush=True)

            if line == PASSED_MESSAGE:
                passed = True
            elif line == TIMED_OUT_MESSAGE:
                timed_out = True
            elif get_log_type(line) == LogType.ERROR and failure_reason is None:
                failure_reason = line

        if process_timed_out:
            if process.poll() is None:
                process.terminate()
                kill_or_terminate(process, timeout=PROCESS_TERMINATION_TIMEOUT_SECONDS)
            output_thread.join(timeout=PROCESS_TERMINATION_TIMEOUT_SECONDS)

            return self._build_result(
                ResultStatus.TIMED_OUT,
                start_time,
                failure_reason=(
                    "Godot process exceeded the "
                    f"{self._process_timeout_seconds:.3f}s process timeout."
                ),
                exit_code=process.returncode,
            )

        exit_code = process.wait()

        if timed_out:
            return self._build_result(
                ResultStatus.TIMED_OUT,
                start_time,
                failure_reason=failure_reason or "Godot reported that the test timed out.",
                exit_code=exit_code,
            )

        if passed:
            return self._build_result(
                ResultStatus.PASSED,
                start_time,
                exit_code=exit_code,
            )

        if failure_reason is not None:
            return self._build_result(
                ResultStatus.FAILED,
                start_time,
                failure_reason=failure_reason,
                exit_code=exit_code,
            )

        if exit_code != 0:
            return self._build_result(
                ResultStatus.FAILED,
                start_time,
                failure_reason=f"Godot exited with code {exit_code}.",
                exit_code=exit_code,
            )

        return self._build_result(
            ResultStatus.FAILED,
            start_time,
            failure_reason="Godot exited without reporting that the test passed.",
            exit_code=exit_code,
        )

    def _build_result(
        self,
        status: ResultStatus,
        start_time: float,
        failure_reason: str | None = None,
        exit_code: int | None = None,
    ) -> CaseResult:
        return CaseResult(
            test_script_path=self._test_script_path,
            status=status,
            duration_seconds=monotonic() - start_time,
            failure_reason=failure_reason,
            exit_code=exit_code,
        )


    def _build_command(self) -> List[str]:
        command = [self._godot_executable_path]

        if self._headless:
            command.append("--headless")

        command.extend(["--fixed-fps", str(self._fixed_fps)])

        command.extend([
            "--script", find_godot_runner(),
            "--",
            f"test_script_path=\"{CaseRunner._path_to_cmd_str(self._test_script_path)}\""
        ])
        return list(CaseRunner._converted_paths_to_str(command))

    @staticmethod
    def _converted_paths_to_str(items: Iterable[str | Path]) -> Iterable[str]:
        """ Gets a new list with all Path objects converted to strings using _path_to_cmd_str. """
        for item in items:
            if isinstance(item, Path):
                yield CaseRunner._path_to_cmd_str(item)
            else:
                yield item

    @staticmethod
    def _path_to_cmd_str(path: Path) -> str:
        return str(path)


def kill_or_terminate(process: subprocess.Popen, timeout: float = 1) -> int:
    try:
        return process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        return process.wait()


def _read_output(output: TextIO | None, output_queue: Queue[str | object]) -> None:
    try:
        if output is not None:
            for line in output:
                output_queue.put(line)
    finally:
        output_queue.put(_OUTPUT_COMPLETE)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run an integration test.")
    parser.add_argument("test_script_path", type=Path, help="Must be relative to Godot project root.")
    parser.add_argument(
        "--headless",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Run Godot without a display (default: enabled).",
    )
    parser.add_argument(
        "--fixed-fps",
        type=int,
        default=DEFAULT_FIXED_FPS,
        help=f"Run the Godot process at a fixed frame rate (default: {DEFAULT_FIXED_FPS}).",
    )
    parser.add_argument(
        "--process-timeout-seconds",
        type=float,
        default=DEFAULT_PROCESS_TIMEOUT_SECONDS,
        help=(
            "Maximum time to allow the Godot process to run "
            f"(default: {DEFAULT_PROCESS_TIMEOUT_SECONDS:g} seconds)."
        ),
    )
    args = parser.parse_args()

    case_runner = CaseRunner(
        find_godot_project(),
        args.test_script_path,
        headless=args.headless,
        process_timeout_seconds=args.process_timeout_seconds,
        print_live_output=True,
        fixed_fps=args.fixed_fps,
    )

    print(case_runner.run())


if __name__ == "__main__":
    main()
