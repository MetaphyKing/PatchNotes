#!/usr/bin/env python3
"""Setup configuration for PatchNotes."""

from setuptools import setup

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="patchnotes",
    version="1.0.0",
    description="Human-Curated Release Notes Manager & Multi-Format Publisher",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="ATLAS (Team Brain)",
    author_email="atlas@teambrain.ai",
    url="https://github.com/DonkRonk17/PatchNotes",
    py_modules=["patchnotes"],
    python_requires=">=3.7",
    entry_points={
        "console_scripts": [
            "patchnotes=patchnotes:main",
        ],
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Documentation",
        "Topic :: Utilities",
        "Environment :: Console",
        "Operating System :: OS Independent",
    ],
    keywords="release notes changelog patch notes documentation cli",
)
