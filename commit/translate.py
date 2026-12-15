"""Generate and stage only the outputs of the two translators."""
import json
import os
from pathlib import Path
from subprocess import run

from jeetranslate.translator import PluginTranslator
from translator.translator import Translator


def translate_docs(root, key):
    docs = root / 'docs'
    source = docs / 'fr_FR'
    for name in ('index.md', 'changelog.md'):
        if not (source / name).read_text(encoding='utf-8').strip():
            raise ValueError(f'Empty French source: {name}')

    languages = ['en_US', 'es_ES', 'de_DE']
    translator = Translator(deepl_api_key=key, target_languages=languages, cwd=root)
    if translator.start() != 0:
        raise RuntimeError('Documentation translation failed')

    files = []
    for lang in languages:
        for page in source.rglob('*.md'):
            target = docs / lang / page.relative_to(source)
            if not target.read_text(encoding='utf-8').strip():
                raise ValueError(f'Empty translation: {target}')
            files.append(target)
        files.append(docs / '.translation_memory' / f'{lang}.json')
    return files


def main():
    key = os.environ['deepl_api_key'].strip()
    if not key:
        raise ValueError('Missing DeepL API key')
    root = Path('plugin').resolve()
    PluginTranslator(Path.cwd()).start()
    files = [root / 'plugin_info/info.json']
    for lang in os.environ['target_languages'].split(','):
        path = root / 'core/i18n' / f'{lang}.json'
        if not json.loads(path.read_text(encoding='utf-8')):
            raise ValueError(f'Empty translation: {path}')
        files.append(path)
    files.extend(translate_docs(root, key))
    run(['git', 'add', '--', *files], cwd=root, check=True)


if __name__ == '__main__':
    main()
