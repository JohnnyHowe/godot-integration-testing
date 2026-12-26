extends RefCounted


const _LOG_PREFIX := &"[%s][Integration Test]"


func log(message: Variant) -> void:
	print_rich("[color=#888888]%s[/color] %s" % [get_log_prefix(), message])


func log_error(message: Variant) -> void:
	push_error("%s %s" % [get_log_prefix(), message])


func get_log_prefix() -> String:
	return _LOG_PREFIX % [Engine.get_process_frames()]
