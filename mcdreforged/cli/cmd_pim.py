import os
import shlex
import subprocess
import sys
import tempfile
from argparse import ArgumentParser, Namespace, ArgumentDefaultsHelpFormatter
from typing import Callable
from typing import Optional, List
from zipfile import ZipFile

from mcdreforged.constants import plugin_constant
from mcdreforged.plugin.installer.catalogue_access import PluginCatalogueAccess
from mcdreforged.plugin.installer.meta_holder import CatalogueMetaRegistryHolder
from mcdreforged.plugin.installer.types import MetaRegistry
from mcdreforged.plugin.meta.metadata import RequirementsFileSpec
from mcdreforged.plugin.meta.schema import PluginMetadataJsonModel
from mcdreforged.utils import function_utils
from mcdreforged.utils.replier import NoopReplier, StdoutReplier, Replier


def create(parser_factory: Callable[..., ArgumentParser]) -> ArgumentParser:
	parser = parser_factory(name='pim', help='A simple version of Plugin Installer for MCDReforged', formatter_class=ArgumentDefaultsHelpFormatter)
	subparsers = parser.add_subparsers(title='Command', help='Available commands', dest='pim_command')

	parser_list = subparsers.add_parser('browse', help='Browse plugins in the official plugin catalogue')
	parser_list.add_argument('keyword', nargs='?', default=None, help='Search keyword to filter the plugins')

	parser_download = subparsers.add_parser('download', help='Download given plugins. No dependency resolution will be made, i.e. only the given plugins will be downloaded')
	parser_download.add_argument('plugin_ids', nargs='+', help='IDs of the plugins to be downloaded')
	parser_download.add_argument('-o', '--output', default='.', help='Path of the directory to store the downloaded plugins')

	parser_pipi = subparsers.add_parser('pipi', help='Call "pip install" with the Python requirements file declared by the given packed plugin')
	parser_pipi.add_argument('plugin_paths', nargs='+', help='The packed plugin files to be processed')
	parser_pipi.add_argument('-a', '--args', help='Extra arguments passing to the pip process, e.g. --args "--proxy http://localhost:8080", --args "-i https://pypi.org/simple/"')

	return parser


def entry(parser: ArgumentParser, args: Namespace):
	pcmd = args.pim_command

	if pcmd is None:
		parser.print_help()
		sys.exit(1)

	replier = NoopReplier() if args.quiet else StdoutReplier()

	if pcmd == 'browse':
		cmd_browse(replier, args.keyword)
	elif pcmd == 'download':
		cmd_download(replier, args.plugin_ids, args.output)
	elif pcmd == 'pipi':
		cmd_pipi(args.plugin_paths, extra_args=args.args, quiet=args.quiet)
	else:
		print('unknown pcmd {!r}'.format(pcmd))
		sys.exit(1)


def __fetch_meta(replier: Replier) -> MetaRegistry:
	meta_holder = CatalogueMetaRegistryHolder()
	replier.reply('Fetching catalogue meta')
	return meta_holder.fetch_and_get_registry()


def cmd_browse(replier: Replier, keyword: str):
	meta = __fetch_meta(replier)
	PluginCatalogueAccess.list_plugin(meta=meta, replier=replier, keyword=keyword)


def cmd_download(replier: Replier, plugin_reqs: List[str], output_dir: str):
	meta = __fetch_meta(replier)
	if not PluginCatalogueAccess.download_plugin(meta=meta, replier=replier, plugin_ids=plugin_reqs, target_dir=output_dir):
		sys.exit(1)


def cmd_pipi(plugin_paths: List[str], extra_args: Optional[str] = None, *, quiet: bool = False):
	writeln = print if not quiet else function_utils.NONE

	requirement_lines: List[bytes] = []
	for plugin_path in plugin_paths:
		try:
			with ZipFile(plugin_path) as zip_file:
				metadata_model = PluginMetadataJsonModel.model_validate_json(
					zip_file.read(plugin_constant.PLUGIN_META_FILE),
					strict=True,
				)
				if metadata_model.schema_version > plugin_constant.PLUGIN_METADATA_SCHEMA_VERSION:
					writeln('[WARN] Plugin metadata schema version {} in {!r} is newer than the latest supported version {}, parsing known fields only'.format(
						metadata_model.schema_version, plugin_path, plugin_constant.PLUGIN_METADATA_SCHEMA_VERSION,
					))
				requirements_file = RequirementsFileSpec.from_model(metadata_model)
				if requirements_file.mode is RequirementsFileSpec.Mode.DISABLED:
					continue
				assert requirements_file.path is not None
				req_file_name = requirements_file.path
				try:
					requirements_content = zip_file.read(req_file_name)
				except KeyError:
					if requirements_file.mode is RequirementsFileSpec.Mode.AUTO:
						continue
					writeln('Plugin {!r} does not contain required requirements file {!r}'.format(plugin_path, req_file_name))
					sys.exit(1)
				for line in requirements_content.splitlines():
					line = line.split(b'#', 1)[0].lstrip()
					if len(line) == 0:
						continue
					import packaging.requirements as pr
					try:
						req = pr.Requirement(line.decode('utf8'))
					except (UnicodeError, pr.InvalidRequirement):
						pass
					else:
						if req.name != 'mcdreforged':
							requirement_lines.append(line)
		except Exception as e:
			writeln('Failed to read plugin from {!r}: {}'.format(plugin_path, e))
			sys.exit(2)

	writeln('Installing requirements from {}'.format(', '.join(plugin_paths)))
	subprocess.call([sys.executable, '-m', 'pip', '-V'])

	temp_file = None
	try:
		# cannot set delete=True, or pip cannot access it
		with tempfile.NamedTemporaryFile(delete=False) as temp_file:
			temp_file.write(b'\n'.join(requirement_lines))
			temp_file.flush()

		args = [sys.executable, '-m', 'pip', 'install', '-r', temp_file.name]
		if extra_args is not None:
			args.extend(shlex.split(extra_args))
		if quiet:
			args.append('-q')

		ret = subprocess.call(args)
		if ret == 0:
			writeln('Pip install succeeded')
		else:
			writeln('Pip process failed with return code {}'.format(ret))
			sys.exit(ret)
	finally:
		if temp_file is not None:
			try:
				os.unlink(temp_file.name)
			except OSError:
				pass
