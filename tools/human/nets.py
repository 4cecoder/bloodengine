"""Turns GNM's small networks into the files engine/human's `Net` loads.

usage: nets.py FOLDER, which holds gnm_head.npz, gnm_openxr_head.npz and the two *_decoder_model.npz

faces.benet    named expressions, such as "happy", to the models' expression numbers
people.benet   a mix of the kinds of people Google scanned, to the head model's identity
headset.benet  OpenXR face tracking to the models' expression numbers
"""

import sys

import numpy as np

from convert import names

# From GNM's semantic_sampler.py, in its order
FACES = ("surprise disgust suck compress_face stretch_face happy squint platysma blow funneler smile_wide "
         "corners_down pucker wink_left wink_right mouth_left mouth_right lips_roll_in snarl tongue_center").split()
PEOPLE = "female male middle_eastern asian white black".split()


def net(noise, inputs, outputs, layers):
    """`layers`: weights (in, out), biases (out,), and whether negatives are cut to 0."""
    out = b"BENET001" + np.array([noise, len(inputs), len(outputs), len(layers)], "<u4").tobytes()
    out += names(inputs) + names(outputs)
    for weights, biases, relu in layers:
        out += np.array([weights.shape[1], int(relu)], "<u4").tobytes()
        out += np.ascontiguousarray(weights).astype("<f4").tobytes() + biases.astype("<f4").tobytes()
    return out


def decoder(data, inputs, outputs):
    kinds = [str(kind) for kind in data["activations"]]
    if set(kinds) - {"relu", "linear"} or int(data["condition_dim"]) != len(inputs):
        raise ValueError("this isn't a decoder we know")
    layers = [(data[f"kernel_{i}"], data[f"bias_{i}"], kind == "relu") for i, kind in enumerate(kinds)]
    if layers[-1][0].shape[1] != len(outputs):
        raise ValueError("the decoder's outputs don't match the model")
    return net(int(data["latent_dim"]), inputs, outputs, layers)


def moves(data):
    """How each expression moves the face, (3V, expressions), but for the upper teeth, which don't move."""
    groups = dict(zip(map(str, data["vertex_group_names"]), data["vertex_groups"] > 1e-4))
    seen = groups["skin"] | groups["lower_teeth_and_gums"] | groups["tongue"]
    basis = data["expression_basis"][:, seen & ~groups["upper_teeth_and_gums"]]
    return basis.reshape(len(basis), -1).T


def headset(head, openxr):
    """The nearest the head model gets to each of the headset's shapes. From GNM's openxr_to_pca."""
    ours, theirs = moves(head), moves(openxr)
    matrix = np.linalg.inv(ours.T @ ours + 1e-4 * np.eye(ours.shape[1])) @ ours.T @ theirs
    return matrix.T.astype(np.float32)


def main(folder):
    head, openxr = np.load(f"{folder}/gnm_head.npz"), np.load(f"{folder}/gnm_openxr_head.npz")
    matrix = headset(head, openxr)
    built = {
        "faces": decoder(np.load(f"{folder}/expression_decoder_model.npz"), FACES, head["expression_names"]),
        "people": decoder(np.load(f"{folder}/identity_decoder_model.npz"), PEOPLE, head["identity_names"]),
        "headset": net(0, openxr["expression_names"], head["expression_names"],
                       [(matrix, np.zeros(matrix.shape[1]), False)]),
    }
    for name, data in built.items():
        with open(f"{folder}/{name}.benet", "wb") as out:
            out.write(data)
        print(f"{folder}/{name}.benet: {len(data) / 1e6:.1f} MB")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
