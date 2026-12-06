from importlib.metadata import version

from businessglossary.lookup import DATA_DIR, concept, label, load

__version__ = version("businessglossary")  # single source: pyproject.toml

__all__ = ["DATA_DIR", "__version__", "concept", "label", "load"]
