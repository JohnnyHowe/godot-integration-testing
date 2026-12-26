extends Node


@warning_ignore("UNUSED_SIGNAL")
signal passed


const ConsoleLogger := preload("./console_logger.gd")

const DEFAULT_TIMEOUT_SECONDS := 30.0


var _logger := ConsoleLogger.new()


## Maximum duration from when the test enters the scene tree.
func get_timeout_seconds() -> float:
	return DEFAULT_TIMEOUT_SECONDS

#region Waiting

func wait_frames(n_frames: int) -> void:
	var tree := get_tree()
	for i in range(n_frames):
		await tree.process_frame


func wait_real_time(seconds: float) -> void:
	if seconds <= 0.0:
		return

	await get_tree().create_timer(
		seconds,
		true, # Continue processing while the scene tree is paused.
		false, # Do not process in the physics loop.
		true, # Ignore Engine.time_scale.
	).timeout


func wait_engine_time(seconds: float) -> void:
	if seconds <= 0.0:
		return

	await get_tree().create_timer(
		seconds,
		false, # Pause with the scene tree.
		false, # Do not process in the physics loop.
		false, # Obey Engine.time_scale.
	).timeout

#endregion

#region Logging

func print_log(message: Variant) -> void:
	_logger.log(message)


func pretty_assert(condition: bool, message: Variant) -> void:
	if condition:
		return

	var message_str := str(message)
	_logger.log_error(message)

	assert(message_str)

#endregion
