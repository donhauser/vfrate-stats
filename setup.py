from setuptools import setup, find_packages

with open("requirements.txt") as f:
    requirements = f.read().splitlines()

setup(
    name="vfrate-stats",
    version="0.1.0",
    description='Statistical Analysis for the Paper "VFrate – Vocal Fold Rating by Visual Assessment of High-Speed Video Endoscopic Recordings"',
    author="Jonas Donhauser",
    packages=find_packages(),
    install_requires=requirements,
)
