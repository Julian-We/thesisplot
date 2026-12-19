"""Tests never use the network: the stored colour scheme is used."""

import os

os.environ["THESISPLOT_OFFLINE"] = "1"
