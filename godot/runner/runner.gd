extends SceneTree

const RELATIVE_RUNNER_SCRIPT_PATH := &"./runner_node.gd"


func _initialize() -> void:
	var this_path: StringName = get_script().resource_path
	var this_dir := this_path.get_base_dir()
	var runner_path = this_dir + "/" + RELATIVE_RUNNER_SCRIPT_PATH

	var runner = load(runner_path).new()
	runner.quit_requested.connect(quit)

	root.add_child.call_deferred(runner)
