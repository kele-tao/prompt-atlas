"""Single source of the package version.

`__init__.py` re-exports it as `prompt_atlas.__version__`, so the CLI, the HTML
footer and the library defaults can never disagree about which release they
are describing.
"""

from __future__ import annotations

__version__ = "1.1.0"
