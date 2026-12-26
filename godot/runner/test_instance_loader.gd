
static func load_from_path(script_path: StringName) -> IntegrationTesting.Test:
	var script = load(script_path)
	if script == null:
		push_error("Could not find script at %s" % [script_path])
		return null

	if script is not GDScript:
		push_error("%s is not a GDScript!" % [script_path])
		return null

	return load_from_gdscript(script)


static func load_from_gdscript(script: GDScript) -> IntegrationTesting.Test:
	var test_instance = (script as GDScript).new()
	if test_instance is not IntegrationTesting.Test:
		push_error("%s does not extend IntegrationTesting.Test!" % [script.resource_path])
		return null

	return test_instance
