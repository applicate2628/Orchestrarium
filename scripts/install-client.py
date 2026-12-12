#!/usr/bin/env python3
"""One command front door for every qualified client installation lifecycle."""
from pathlib import Path
import sys
from python_installer_bootstrap import ensure_supported_python

ensure_supported_python(str(Path(__file__).resolve()))
from production_installer import install, parse_client_arguments


def main(argv=None):
    provider, options = parse_client_arguments(sys.argv[1:] if argv is None else argv)
    return install(provider, options)


if __name__ == "__main__":
    raise SystemExit(main())
