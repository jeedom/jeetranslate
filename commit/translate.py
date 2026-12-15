"""Generate and stage only the outputs of the two translators."""
import json
import os
import re
from pathlib import Path
from shutil import copyfile
from subprocess import run
from tempfile import TemporaryDirectory

from jeetranslate.translator import PluginTranslator
from translator.translator import Translator


def translate_docs(root, layout, languages, key):
    docs = root / 'docs'
    source = docs / ('changelog.md' if layout == 'flat' else 'fr_FR/changelog.md')
    if not source.is_file():
        raise FileNotFoundError(source)

    # Legacy plugins publish their other pages separately. Keep the original
    # paths, translation dictionaries and index files untouched.
    with TemporaryDirectory(dir=root) as tmp:
        folder = docs if layout == 'full' else Path(tmp)
        if folder != docs:
            (folder / 'fr_FR').mkdir()
            copyfile(source, folder / 'fr_FR/changelog.md')
            if layout == 'changelog' and not (docs / '.translation_memory').exists():
                (folder / 'i18n').mkdir()
                for lang in languages:
                    legacy = docs / 'i18n' / f'{lang}.json'
                    if legacy.is_file():
                        copyfile(legacy, folder / 'i18n' / legacy.name)

        memory = docs / '.translation_memory'
        translator = Translator(deepl_api_key=key, target_languages=languages, cwd=root,
                                docs_roots=[folder.name], memory_path=str(memory))
        if translator.start() != 0:
            raise RuntimeError('Documentation translation failed')
        files = []
        for lang in languages:
            for src in (folder / 'fr_FR').rglob('*.md'):
                relative = src.relative_to(folder / 'fr_FR')
                target = docs / lang / relative
                if folder != docs:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    content = (folder / lang / relative).read_text(encoding='utf-8')
                    if layout == 'flat' and content.startswith('---\n'):
                        content = re.sub(r'^lang: .*$', 'lang: ' + lang[:2], content, count=1, flags=re.M)
                    target.write_text(content, encoding='utf-8')
                if not target.read_text(encoding='utf-8').strip():
                    raise ValueError(f'Empty translation: {target}')
                files.append(target)
            files.append(memory / f'{lang}.json')
        return files


def main():
    key = os.environ['deepl_api_key'].strip()
    layout = os.environ['docs_layout']
    languages = os.environ['docs_languages'].split(',')
    targets = os.environ['target_languages'].split(',')
    if not key or layout not in ('flat', 'full', 'changelog') or not set(languages) <= set(targets):
        raise ValueError('Check DeepL key, documentation layout and languages')

    root = Path('plugin').resolve()
    PluginTranslator(Path.cwd()).start()
    files = [root / 'plugin_info/info.json']
    for lang in targets:
        path = root / 'core/i18n' / f'{lang}.json'
        if not json.loads(path.read_text(encoding='utf-8')):
            raise ValueError(f'Empty translation: {path}')
        files.append(path)
    files.extend(translate_docs(root, layout, languages, key))
    run(['git', 'add', '--', *files], cwd=root, check=True)


if __name__ == '__main__':
    main()
