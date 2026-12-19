"""Build hook: refresh the stored colour scheme from the gist at install time.

All metadata is in pyproject.toml. When the package is built (`pip install`,
`pip install -U`), the current gist is downloaded and written into the built
package as thesisplot/colorscheme.json. If that fails (no internet, invalid
content), the committed copy is installed unchanged; the install never fails
because of this.
"""

import json
import re
import urllib.request
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py

GIST_URL = ("https://gist.githubusercontent.com/Julian-We/"
            "de93701cad3c72bf402e750096541ca8/raw/pth_colorscheme.json")
# Only hex colours are accepted here (matplotlib is not available at build
# time); the runtime loader re-checks everything with matplotlib.
HEX = re.compile(r"^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$")


def fetch_scheme(timeout=5.0):
    with urllib.request.urlopen(GIST_URL, timeout=timeout) as response:
        text = response.read().decode("utf-8")
    data = json.loads(re.sub(r",\s*([}\]])", r"\1", text))
    if not isinstance(data, dict) or "accent" not in data:
        raise ValueError('scheme must be a JSON object with "accent"')
    for key, value in data.items():
        if not (isinstance(key, str) and isinstance(value, str)
                and HEX.match(value)):
            raise ValueError(f"invalid entry {key!r}: {value!r}")
    return data


class BuildPyWithScheme(build_py):
    def run(self):
        super().run()
        target = Path(self.build_lib) / "thesisplot" / "colorscheme.json"
        try:
            data = fetch_scheme()
        except Exception as exc:  # never break the install
            print(f"thesisplot: colour scheme not fetched ({exc}); "
                  "installing the stored copy.")
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print("thesisplot: colour scheme refreshed from the gist.")


setup(cmdclass={"build_py": BuildPyWithScheme})
