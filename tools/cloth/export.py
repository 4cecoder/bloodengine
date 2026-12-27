"""Writes the network's weights from NeDO's checkpoint into a `.becloth` file.

usage: export.py reference/nedo/checkpoints/2026-12-08.pt assets/cloth/nedo.becloth

The checkpoint is NeDO's (Apache 2.0, Jingyu Zhou et al.). Needs torch.
"""

import sys

import torch

import becloth


def main():
    checkpoint = torch.load(sys.argv[1], map_location="cpu", weights_only=True)
    config = checkpoint["config"]["network"]
    assert config["width"] == 96 and config["depth"] == 1, config
    tensors = [(k, v.detach().float().numpy()) for k, v in checkpoint["network"].items()]
    becloth.write(sys.argv[2], tensors)
    total = sum(v.size for _, v in tensors)
    print(f"{len(tensors)} tensors, {total} weights, config {config}")


if __name__ == "__main__":
    main()
