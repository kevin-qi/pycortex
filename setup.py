"""
Setup script for PyCortex - Python wrapper for Cortex Motion Capture SDK.
"""

from setuptools import setup, find_packages
import os

# Read README for long description
readme_path = os.path.join(os.path.dirname(__file__), "README.md")
if os.path.exists(readme_path):
    with open(readme_path, "r", encoding="utf-8") as fh:
        long_description = fh.read()
else:
    long_description = "Python wrapper for Cortex Motion Capture SDK"

setup(
    name="pycortex",
    version="1.0.0",
    author="PyCortex Contributors",
    author_email="pycortex@example.com",
    description="Python wrapper for Cortex Motion Capture SDK with configuration management",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/pycortex",
    project_urls={
        "Bug Reports": "https://github.com/yourusername/pycortex/issues",
        "Source": "https://github.com/yourusername/pycortex",
        "Documentation": "https://github.com/yourusername/pycortex#readme",
    },
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Operating System :: Microsoft :: Windows",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Topic :: Scientific/Engineering",
        "Topic :: Scientific/Engineering :: Human Machine Interfaces",
        "Topic :: Multimedia :: Graphics :: 3D Modeling",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    keywords="motion capture, cortex, sdk, real-time, 3d, tracking, biomechanics",
    python_requires=">=3.8",
    install_requires=[
        # Core dependencies - keep minimal for broad compatibility
    ],
    extras_require={
        "visualization": [
            "numpy>=1.20.0",
            "matplotlib>=3.5.0",
        ],
        "dev": [
            "pytest>=6.0",
            "black>=22.0",
            "flake8>=4.0",
            "mypy>=0.900",
        ],
        "all": [
            "numpy>=1.20.0",
            "matplotlib>=3.5.0",
        ],
    },
    package_data={
        "pycortex": [
            "*.dll",  # Include DLL if bundled with package
            "*.json", # Include default config files
        ],
    },
    include_package_data=True,
    entry_points={
        "console_scripts": [
            "pycortex-test=examples.test:main",
            "pycortex-demo=examples.stream_markers:main",
            "pycortex-config=pycortex.config:save_example_config",
        ],
    },
    zip_safe=False,  # DLL files can't be in zip
)
