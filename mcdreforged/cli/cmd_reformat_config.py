import sys
from typing import Optional

from ruamel.yaml import YAML

from mcdreforged.config.mcdr_config_manager import MCDReforgedConfigManager
from mcdreforged.utils import function_utils, resources_utils
from mcdreforged.utils.yaml_data_storage import YamlDataStorage


def reformat_config(input_path: str, output_path: Optional[str], *, quiet: bool = False):
	if output_path is None:
		output_path = input_path

	writeln = print if not quiet else function_utils.NONE
	writeln('Reformatting configuration file {!r} to {!r}'.format(input_path, output_path))

	try:
		with open(input_path, 'r', encoding='utf8') as f:
			data = YAML(typ='safe').load(f)
	except FileNotFoundError:
		writeln('Input file {!r} does not exist'.format(input_path))
		sys.exit(1)
	except OSError as e:
		writeln('Failed to read input file {!r}: {}'.format(input_path, e))
		sys.exit(1)
	except ValueError as e:
		writeln('Failed to load yaml from file {!r}: {}'.format(input_path, e))
		sys.exit(1)

	new_data = resources_utils.get_yaml(MCDReforgedConfigManager.DEFAULT_CONFIG_RESOURCE_PATH)
	YamlDataStorage.merge_dict(data, new_data)

	try:
		with open(output_path, 'w', encoding='utf8') as f:
			yaml = YAML()
			yaml.width = 1048576  # prevent yaml breaks long string into multiple lines
			yaml.dump(new_data, f)
	except OSError as e:
		writeln('Failed to write output file {!r}: {}'.format(output_path, e))
		sys.exit(1)

	writeln('Reformatting completed')
