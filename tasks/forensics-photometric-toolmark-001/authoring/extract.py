"""Blind-run temporal DFT shortcut and unmasked rank-three comparison control."""
import cv2
import numpy as np

from reference_solver import extract_signature, similarities, views


def first_harmonic(stack):
    # Same complex coefficient as the previous blind run, with the new frame size.
    coeff = np.exp(2j * np.pi * np.arange(18) / 18).astype("complex64")
    result = (coeff @ stack.reshape(18, -1)).reshape(stack.shape[1:]) / 9
    return np.stack((result.real, result.imag), axis=-1)


def unmasked_svd(stack):
    # Compute the left singular vectors through the small 18x18 Gram matrix.
    # The first component represents the mean response. Use the other two as slopes.
    raw = stack.reshape(18, -1).astype(np.float32)
    directions = np.linalg.eigh(raw @ raw.T)[1][:, -3:][:, ::-1]
    factors = directions.T @ raw
    return (factors[1:].T.reshape(*stack.shape[1:], 2) * .3).astype(np.float32)


def alternatives(video):
    signatures = {"temporal_first_harmonic": [], "unmasked_rank3_svd": []}
    for stack in views(video):
        for name, method in zip(signatures, (first_harmonic, unmasked_svd)):
            field = cv2.GaussianBlur(method(stack), (5, 5), .83)
            signatures[name].append(extract_signature(field))
    for name, data in signatures.items():
        profiles = np.stack(data)
        yield name, similarities(profiles, profiles[:48])
