from setuptools import setup, find_packages

setup(
    name="hermes-wsl-workflow",
    version="0.1.0",
    description="Hermes Agent WSL Multi-Model Scheduling Workflow",
    author="fj981114-hub",
    packages=find_packages(),
    install_requires=[
        "pyyaml>=6.0",
        "requests>=2.31.0",
    ],
    entry_points={
        "console_scripts": [
            "wsl-workflow=src.cli:main",
        ],
    },
)
