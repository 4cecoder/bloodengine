#!/bin/sh
# Fetches the projects we port from or study, each at a pinned commit, source code only: their models,
# clips and pictures often have other licences. One already here is left alone: delete its folder to
# fetch it again. `fetch.sh` gets everything, `fetch.sh jolt spark` just those.
set -eu
cd "$(dirname "$0")"
# If a download folder vanishes, git must fail, not go on to work on Blood Engine itself.
export GIT_CEILING_DIRECTORIES="$PWD"
wanted=" $* "
failed=$(mktemp)
trap 'rm -f "$failed"' EXIT

download() { # name repo commit [--no-cone] paths...
    name=$1 repo=$2 commit=$3
    shift 3
    tmp=".fetch-$name-$$"
    git init -q "$tmp" &&
        git -C "$tmp" remote add origin "https://github.com/$repo" &&
        git -C "$tmp" sparse-checkout set "$@" &&
        git -C "$tmp" fetch -q --depth 1 --filter=blob:none origin "$commit" &&
        git -C "$tmp" checkout -q FETCH_HEAD &&
        [ ! -e "$name" ] && mv "$tmp" "$name" && echo "$name: $commit" || { rm -rf "$tmp"; echo "$name" >> "$failed"; }
}

running=0
fetch() {
    case $wanted in "  " | *" $1 "*) ;; *) return 0 ;; esac
    if [ -d "$1" ]; then
        echo "$1: already here"
        return 0
    fi
    download "$@" &
    running=$((running + 1))
    if [ $((running % 8)) -eq 0 ]; then wait; fi
}

# Being ported
fetch cheetah PurrNet/Cheetah aeacde23a3949ccbce95eab1a0c21ed18b20fbee \
    engine relay platform/include platform/src docs tests/conformance examples/network \
    packages/box3d packages/navigation packages/vehicles packages/animator cmake
fetch gnm google/GNM 69a73d4e70c0daacdb2af9e71cc8e52260868781 gnm/shape
fetch jolt jrouwe/JoltPhysics cf16769bb0ede9c45d57d06068ff0689e9702f5c Jolt Docs
fetch treegen SamG-Coder/ProcThreeTree c7b5fd57b5a43af0daf56aab553f4e7918e08a28 src test docs/guides
fetch treegen-native SamG-Coder/treegen-native 6c5558c16d0b433b8cc844e9d5cb91a649b3ac57 src include samples tests tools pbr
fetch vrooom google/vrooom 66eae3665d598a7fb9eea356f5106a659758a306 crates docs tests

# Graphics
fetch wgpu gfx-rs/wgpu a0c9d51b7b2e08407b077462542eecdcc1e4a934 wgpu-hal wgpu-types naga/src
fetch sokol floooh/sokol 62c0c4b423ec9d7a2a253c56543c099f19e92986 util
fetch solstice SamG-Coder/solstice 7f12a9e7e22088c67099092ba39b46b3bca509d1 crates apps tools scripts
fetch meshoptimizer zeux/meshoptimizer 67a14bf4845963b35b67f857234ab3baf62260d9 src demo
fetch cluster-lod nvpro-samples/nv_cluster_lod_builder e27f05a8cb3d4537f0fd4dd40f6f28d0fcd8fb7b src include test
fetch tinybvh jbikker/tinybvh 58439efd892f6738f7ffc4e7fcf3cd50ecb9a3b2 --no-cone '/*.h' /LICENSE '/*.md' /kernels/
fetch surface-cascades aevyrie/surface-cascades cbcf28c92760dec2fe0e728c44c80b736eb233e2 src crates docs
fetch src-dgi mxcop/src-dgi 01fc1465fc296b982c933be5fb051eb21b275b06 \
    --no-cone '/*.md' /LICENSE '/src/' '/examples/' '/assets/**/*.slang' '/assets/**/*.hlsl' '/assets/**/*.glsl'
fetch kajiya EmbarkStudios/kajiya 9fdec0f074f9f822d395f9cfd041b58749e32303 \
    --no-cone '/LICENSE*' '/README.md' /crates/ /docs/ /assets/shaders/ '!*.png' '!*.jpg'
fetch xegtao GameTechDev/XeGTAO a5b1686c7ea37788eeb3576b5be47f7c03db532c \
    --no-cone /LICENSE /README.md '/Source/Rendering/Shaders/XeGTAO*' '/Source/Rendering/Shaders/vaGTAO*' '/Source/Rendering/Effects/*GTAO*'
fetch sky sebh/UnrealEngineSkyAtmosphere 183ead5bdacc701b3b626347a680a2f3cd3d4fbd \
    --no-cone /LICENSE /README.md /Application/ '/Resources/*.hlsl'
fetch tree-impostors SamG-Coder/SmartImposter a38419b6dbb6d33f1b720b510da7269cee072b4b src shaders tools
fetch spark sparkjsdev/spark 6af54f082c6d11a39418e6ca50a17bccb45170c6 src rust test
fetch spz nianticlabs/spz 467602e5fb483717f1b83a7cc3b63a11d1f1b6ab src tests
fetch iso-native SamG-Coder/iso-native 5df43f7b8c40604b5d391e4002b2db947dba76bf src include shaders docs
fetch nanite-webgpu Scthe/nanite-webgpu b9cd33f65bb3cdba0464717e0fa621d330d2116f src
fetch occlusion GameTechDev/MaskedOcclusionCulling 1fd7974456cffa481a1a534328a1d02523d19ce8 Example
fetch fsr2 GPUOpen-Effects/FidelityFX-FSR2 1680d1edd5c034f88ebbbb793d8b88f8842cf804 src/ffx-fsr2-api docs
fetch material-maker RodZill4/material-maker bc8ed144edba4229d50913ad485664b7bc40b6af addons/material_maker
fetch effekseer effekseer/Effekseer b5700082b49bc5f919610880dafddc90211a9a4e Dev/Cpp/Effekseer Dev/Cpp/EffekseerRendererCommon

# Hair, cloth, water, destruction
fetch tressfx GPUOpen-Effects/TressFX ba0bdacdfb964e38522fda812bf23169bc5fa603 src
fetch strand-hair Scthe/frostbitten-hair-webgpu 4478dd129525ff7db92978178b55f760716cbd72 src
fetch avbd savant117/avbd-demo3d 7701bd427d55ca5d03ea1fdf331912ded9169f4b source
fetch opencloth mmmovania/opencloth 4be34f2c652c6878fe1df6d1ba082f6641aad221 core demos shaders docs
fetch physx NVIDIA-Omniverse/PhysX f87feb8a733d81fe168e427656bdcc11be104187 physx/source physx/include blast/include blast/source
fetch newton newton-physics/newton da8c7b541526c99be817e2992eb11fc57782e7bd --no-cone '/LICENSE*' '/README.md' '/newton/**/*.py' /newton/licenses/
fetch fluid matsuoka-601/WebGPU-Ocean 3bd932778650b5e756ba2590969ed618313843ad render sph mls-mpm
fetch ocean-waves 2Retr0/GodotOceanWaves a171446f8174348895aaafc426576c26261058b9 \
    --no-cone '/LICENSE' '/README.md' '/assets/**/*.g*' '!*.glb' '!*.gltf'
fetch web-ocean Noniv/web-ocean a07c7fd522ef0a897601c114f927a49d93d95520 js
fetch grass 2Retr0/GodotGrass 3785bec8e2567f57faf3b9a6c0e617af710d090a \
    --no-cone '/LICENSE' '/README.md' '/assets/**/*.g*' '/*.gd' '!*.glb' '!*.gltf'
fetch rivers SamG-Coder/MountainRIver ed17b133ce37f8c97e93262681041d2aded2d8e2 src
fetch fire SamG-Coder/RealFireThreeJS 7a1f993a80726dd694d2384ee2dd3c24ada5682d src
fetch splish InteractiveComputerGraphics/SPlisHSPlasH 043c373094728d599f4b3999a043fe6520bae662 SPlisHSPlasH
fetch ppf-contact st-tech/ppf-contact-solver 6be140eb846500457438b47b4ab64345ab150d82 crates eigsys
fetch off-road SamG-Coder/aussie-outback-4x4 f87d79d32c7e9df642107747845fbcaf33f3ed77 \
    crates/solstice-vehicle crates/solstice-physics crates/solstice-procgen crates/solstice-bake

# People: movement and behaviour
fetch motion-matching orangeduck/Motion-Matching 57b7250e0d34a4e456a34d47e24c2f05fdcc711e \
    --no-cone '/*.*' /LICENSE '/resources/*.py' '/resources/*.fs' '/resources/*.vs' '!*.png' '!*.gif'
fetch env-motion-matching UPC-ViRVIG/Environment-aware-Motion-Matching 273928addc94ddf4a3bd7b8bf1ef17c360b0000e \
    --no-cone /LICENSE /README.md '*.cs' '*.compute'
fetch motionbricks NVlabs/motionbricks 54fc563aeaaf819a753d72cc9fdc6713989cdd43 --no-cone '/LICENSE' '/*.md' '*.py' '/docs/*.md' /licenses/
fetch kimodo nv-tlabs/kimodo e1c219c99b4b94ba48be1fb6a1cbc64ecee4c954 --no-cone '/LICENSE' '/*.md' '*.py' /MotionCorrection/ '/docs/**/*.md'
fetch ozz guillaumeblanc/ozz-animation 744eb9d99f606eda849acb0b1204f7a3dc20bca1 src include samples howtos
fetch dem-bones electronicarts/dem-bones 09b899b4158ebb59c0c7a7f58e996eef52be77e3 include src
fetch recast recastnavigation/recastnavigation 9f4ce64458dfae86e1239c525ddc219c4e9e06f1 \
    Recast Detour DetourCrowd DetourTileCache Tests
fetch behavior-tree BehaviorTree/BehaviorTree.CPP 4a4d1ca18c2fba690e950ec2ef0a883c49162346 include src examples docs
fetch human-gen SamG-Coder/HumanGenProc 63a1591eea999e4c18aa57abc78348ad09da1212 crates docs
fetch mhr facebookresearch/MHR f03a9bf60d630801093edf096de03d92eeea46cd mhr tools
fetch audio2face NVIDIA/Audio2Face-3D-SDK 1ca0f02535ed774f5dbcd724a31cd486368dc783 audio2face-sdk audio2x-common licenses
fetch rhubarb DanielSWolf/rhubarb-lip-sync 9b9573cd21b253c9ba58739bbd1aa0b50b991bff rhubarb/src
fetch mimickit xbpeng/MimicKit f4f3203cea51336572c70b9b126fcf899878858a mimickit
fetch england-rpg SamG-Coder/EnglandRPG 2d4a622644ac2e38969aa01e5fb52654dc294978 src shaders

# People: skin, eyes and sweat, falling and balance; and waves on lakes and rivers
fetch neural-shaders DragonLord1998/NeuralShaders 32cdd8405531f85568168d8e30b047c8664210d0 src train tests tools
fetch emil-ragdoll temabot41-dev/emil-ragdoll 818545974234385e31e5307cd40c8e034afef190 core docs bench
fetch wavelets lecopivo/WaterSurfaceWavelets 69c88a77b1832b17f2e60e762128df465f7076ab src modules
fetch flip-sph jeantimex/fluid 9daf3ae2add7dedc3eadcc10da5e4a44ef1b771f src

# Papers of 2025 and 2026 with code
fetch nedo zhojyu/nedo c9134bfb432291fb196ecbac6e19c8f402718c62 nedo checkpoints examples
fetch tiny-nedo wrong-nebula/tinyNeDO 4add69b0a58375a8cace0a77036ca5d99e071dfa --no-cone '/LICENSE*' '/README.md' '**/*.js' '**/*.wgsl' '**/*.ts'
fetch newton-neural newton-physics/newton-neural 0973e30d15d09c9a16b89d6aeba30495f1c5395e --no-cone '/LICENSE*' '/README.md' '**/*.py'
fetch fast-collision LuckyIYI/fast-collision-detection 47f460342bbdd64c2ecf6a30f4267368fd4a21b7 --no-cone '/LICENSE*' '/README.md' '**/*.metal' '**/*.swift' '**/*.h' '**/*.c' '**/*.cu' '**/*.py'
fetch avbd-web sbobyn/three-avbd 40e4db872220b89589c9731b3064f279b92eef02 src
fetch mpm-lite f1shel/mpm-lite 3c0d06fa44efe93735f1dc2d21a8385c6604ae5a --no-cone '/LICENSE*' '/README.md' '**/*.py'
fetch fast-vem oliver-zrz-cyber/FastVEM-Code 8fbbea92caa2b03c640befdf4e39a582604cbf83 --no-cone '/LICENSE*' '/README.md' '**/*.cpp' '**/*.h' '**/*.cu' '**/*.hpp'
fetch gaussian-fluids xjr01/Gaussian-Fluids-Code 1aaa0e9656d95f1d34730c12fb46f2b72df66e65 --no-cone '/LICENSE*' '/README.md' '**/*.py'
fetch geotransport erosiv/geotransport 97e893502f7c2e45e4ffa3c93518a7dfd9aa9454 --no-cone '/LICENSE*' '/README.md' '**/*.py' '**/*.cu' '**/*.hpp' '**/*.cpp'
fetch ardy nv-tlabs/ardy e706e27acc88070918308a10922b8f7174d0825e --no-cone '/LICENSE*' '/README.md' '**/*.py'
fetch unirig VAST-AI-Research/UniRig 6793c6640ff01c8fb389f3993434124bb43d2933 src configs
fetch open-cloth-sim ig-shadow-walker/openClothSim 129885ee89d7b9cbfde94f5983d709034e8798ca --no-cone '/LICENSE*' '/README.md' '**/*.cs' '**/*.js' '**/*.ts' '**/*.compute' '**/*.wgsl' '**/*.hlsl'

fetch bloodshot anomalyco/bloodshot bb6c29a50643bf8378e94b7d0ce74047ca7d8063 src docs skills

# Worlds
fetch fast-noise Auburn/FastNoiseLite 785f37a9ad76e283586a379675085f2063ae03f7 C GLSL HLSL
fetch wfc mxgmn/WaveFunctionCollapse de7d22e705e816b62b4d613199d0463820fcaef3 samples
fetch markov-junior mxgmn/MarkovJunior 42aaf24bcf54ae164fba49c0a59348297904a676 source models
fetch erosion dandrino/terrain-erosion-3-ways 58cdebf74bf9b0b08de61187fbd0ecebd4bb2386 --no-cone '/*.py' '/*.md' '/LICENSE*'
fetch infinigen princeton-vl/infinigen 3a33ea7191a9cece395eb572ee6136643b3c2a80 \
    --no-cone /LICENSE '/README.md' '/src/**/*.py' '/src/**/*.cpp' '/src/**/*.h' '/src/**/*.glsl' '/src/**/LICENSE*' '/src/**/NOTICE*'
fetch terraforge Jaysmito101/TerraForge3D 1915e90551b420a73f794083c0400c0ac9c34b28 TerraForge3D/include TerraForge3D/src
fetch city-tour jstrait/city-tour 0a39ac62e2ef9a66a8ce9861e9ed0894b43621a2 src test
fetch city-gpu SamG-Coder/stratum aa500b0bcfe3fa1abb1a313255cc0e5b4d913795 kernels src docs
fetch smart-core SamG-Coder/SmartCore 9b09130a8c4721a05e6210a60b6266dd32ed0e66 src docs
fetch manifold elalish/manifold 32fa4d833716696336d151e117f70b5c26ccf8d6 src include
fetch coacd SarahWeiii/CoACD 841fcd66e8720722db48abf633f59172dba5d2f8 src
fetch xatlas jpcy/xatlas f700c7790aaa030e794b52ba7791a05c085faf0c source/xatlas

# Sound and files
fetch steam-audio ValveSoftware/steam-audio b93101c9dc1c80c7489b15755aea3e2b69873077 core/src core/doc
fetch miniaudio mackron/miniaudio 877ea4a7c2601c7b0f2a44e83dfac42e6470fea6 --no-cone '/miniaudio.*' /LICENSE /README.md /examples/ '!*.mp3' '!*.wav' '!*.flac'
fetch cgltf jkuhlmann/cgltf 85cd62382dfea638278962690cf515023f33ed00 test
fetch rmlui mikke89/RmlUi c77e89e5b3e82f9eba7586b53787645da3493916 Source Include
fetch msdfgen Chlumsky/msdfgen 231498ffac0961fb444197c438363e5364aba200 core ext

wait
if [ -s "$failed" ]; then
    echo "Failed, run again to retry: $(tr '\n' ' ' < "$failed")" >&2
    exit 1
fi
