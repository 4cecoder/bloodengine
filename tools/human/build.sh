#!/bin/sh
# Downloads Google's GNM v4 weights and MakeHuman's body (for its toes), checks them, and builds what engine/human loads into assets/human.
# Needs uv (https://docs.astral.sh/uv). About 170 MB to download.
set -eu
cd "$(dirname "$0")/../.."
weights=https://huggingface.co/google/gnm-v4/resolve/8d61589a34a9d2edbaf29a36bf280421f3aab632/v4_0
data=https://raw.githubusercontent.com/google/GNM/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/data
makehuman=https://raw.githubusercontent.com/makehumancommunity/makehuman/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/3dobjs
out=assets/human
mkdir -p $out
get() { # sha256 url
    file="$out/${2##*/}"
    if [ ! -f "$file" ]; then
        curl -fL --retry 3 -o "$file.part" "$2"
        mv "$file.part" "$file"
    fi
    echo "$1  $file" | shasum -a 256 -c -
}
get 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353 $weights/gnm_body.npz
get 89bfb586614cf9baf7afbbe552877d6e96ea9d1877117fb8d01ebca0b0a2fc44 $weights/gnm_head.npz
get 92b12b276fa9612c529ff58ff68847691ba31ec3551f498f8f7e32a5dc544229 $weights/gnm_openxr_head.npz
get c49f8c409bb179ead7765aaea1606eaf3b7d2220064f8bdfe3db4a1b833eec4a $data/semantic_sampler/expression_decoder_model.npz
get 8fea40438bcf168a4e921964900576f45b480fad5bb7bd73601aab6f7b2ea309 $data/semantic_sampler/identity_decoder_model.npz
get d8b6066a87ca37c48bcf4d0834542db841709b65cb983e873fa1e441a22219d0 $data/landmarks/head_sparse_68.txt
get 8e761e6624b8f54536409135d1636da63b32486a90d4897f84e121d144f6fb4c $makehuman/base.obj
python() { uv run -q --no-project --with numpy python "$@"; }
python tools/human/convert.py $out/gnm_body.npz $out/body.behuman $out/base.obj
python tools/human/convert.py $out/gnm_head.npz $out/head.behuman $out/head_sparse_68.txt
python tools/human/nets.py $out
python tools/human/transfer.py "$out"
python tools/human/lod.py $out/gnm_body.npz $out/base.obj $out/body_throng.belod --levels=620,125
python tools/human/lod.py $out/gnm_body.npz $out/base.obj $out/body_lod.belod --measure
