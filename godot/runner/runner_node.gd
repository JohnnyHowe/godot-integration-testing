extends Node

signal quit_requested(exit_code: int)


const TestInstanceLoader := preload("./test_instance_loader.gd")
const StatusLogger := preload("./status_logger.gd")
const UserArgumentParser := preload("./user_argument_parser.gd")

const TEST_SCRIPT_ARG_NAME := &"test_script_path"
const TIMED_OUT_EXIT_CODE := 124


var _test_instance: IntegrationTesting.Test
var _timeout_timer: SceneTreeTimer
var _completed := false


func _ready() -> void:
	StatusLogger.start_section("Staring Runner")

	var args := UserArgumentParser.parse_cmdline_user_args()

	if not args.has(TEST_SCRIPT_ARG_NAME):
		push_error("Missing required argument \"%s\"." % TEST_SCRIPT_ARG_NAME)
		quit(1)
		return

	_test_instance = TestInstanceLoader.load_from_path(args.get(TEST_SCRIPT_ARG_NAME))

	if _test_instance == null:
		push_error("Error loading test script. There should be an error above.")
		quit(1)
		return

	var timeout_seconds := _test_instance.get_timeout_seconds()
	if timeout_seconds <= 0:
		push_error("Test timeout must be greater than zero.")
		quit(1)
		return

	_test_instance.passed.connect(_on_test_passed)
	_timeout_timer = get_tree().create_timer(timeout_seconds)
	_timeout_timer.timeout.connect(_on_test_timed_out)

	get_tree().root.add_child(_test_instance)


func _on_test_passed() -> void:
	if _completed:
		return

	_completed = true
	StatusLogger.start_section("Test Passed")
	quit(0)


func _on_test_timed_out() -> void:
	if _completed:
		return

	_completed = true
	var timeout_seconds := _test_instance.get_timeout_seconds()
	StatusLogger.start_section("Test Timed Out")
	push_error("Integration test timed out after %.3f seconds." % timeout_seconds)
	quit(TIMED_OUT_EXIT_CODE)


func quit(exit_code: int) -> void:
	quit_requested.emit(exit_code)
