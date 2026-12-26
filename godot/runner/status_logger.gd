const FORMAT := "\n[Integration Test Status] %s\n"


static func start_section(section_name: String) -> void:
	print(FORMAT % [section_name])
