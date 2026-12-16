"""YAML loader that remembers the line of every mapping (so a disagreement can name file and line). AI draft, not reviewed by a person."""
import yaml


class LDict(dict):
    """a dict that knows the 1-based line where its mapping starts"""
    line = 0


class _Loader(yaml.SafeLoader):
    pass


def _map(loader, node):
    d = LDict()
    d.line = node.start_mark.line + 1
    yield d
    d.update(loader.construct_mapping(node, deep=True))


_Loader.add_constructor("tag:yaml.org,2002:map", _map)


def load(text):
    return yaml.load(text, Loader=_Loader)


def load_file(path):
    with open(path, encoding="utf-8") as f:
        return load(f.read())


def line_of(x, default=0):
    return getattr(x, "line", default) or default
