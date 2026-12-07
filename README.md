# VFrate-Stats

Statistical analysis code and scripts accompanying the publication on VFrate for vocal fold rating:

> Donhauser, J., Schützenberger, A., Patel, R., Werz, J., Wang, R., Semmler, M., & Döllinger, M. (2026). VFrate – Vocal fold rating by visual assessment of high-speed video endoscopic recordings. *Journal of Voice*. [https://doi.org/10.1016/j.jvoice.2026.10.087](https://doi.org/10.1016/j.jvoice.2026.10.087)

## Overview

This repository contains the code used for statistical evaluation, data processing, and figure generation related to the study. The underlying ratings were collected using [VFrate](https://github.com/donhauser/vfrate), a Python-based open-source software for the systematic visual assessment of laryngeal high-speed videoendoscopic recordings. It provides a digital workflow for dataset annotation by pairing video playback with interactive 3D vocal fold models and standardized motion animations as visual references.

## Installation and Usage

Clone the repository and install the package locally (including dependencies such as `pandas`) via `setup.py`:

```bash
git clone https://github.com/donhauser/vfrate-stats
cd vfrate-stats
pip install -e .
```

Download the dataset (`rec.xlsx`, `rating.xlsx`, `retest.xlsx`, `gat.xlsx`) from [Zenodo](https://doi.org/10.5281/zenodo.18621438) and place the files in the `data/` directory.

The evaluation pipeline can then be executed via the Jupyter notebook `main.ipynb`:

```bash
jupyter notebook main.ipynb
```

## License & Citation

Licensed under the MIT License. Please cite the paper when utilizing these statistical scripts.
