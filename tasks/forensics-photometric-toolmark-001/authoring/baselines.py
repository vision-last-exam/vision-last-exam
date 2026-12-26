"""Classical single-image and summary-image matching controls."""
import cv2
import numpy as np
from scipy.fft import irfft, irfft2, rfft, rfft2
from scipy.ndimage import gaussian_filter1d

from reference_solver import R2, direction, unit, views
from extract import alternatives


def cosine(a):
    a = unit(a.reshape(len(a), -1))
    return a @ a[:48].T


def keypoints(images, detector, norm):
    matcher = cv2.BFMatcher(norm)
    mask = ((R2 < 139**2) * 255).astype(np.uint8)
    descriptors = [detector.detectAndCompute(image, mask)[1] for image in images]
    assert min(len(d) for d in descriptors) >= 2

    def similarity(x, y):
        # Soft 2-NN distance ratio, retaining evidence from partial matches.
        pairs = matcher.knnMatch(x, y, k=2)
        return np.mean([1 - a.distance / max(1e-5, b.distance) for a, b in pairs])

    return np.array([[similarity(x, y) for y in descriptors[:48]] for x in descriptors])


def translation_peak(a):
    taper = np.outer(np.hanning(a.shape[1]), np.hanning(a.shape[2])).astype(np.float32)
    spec = rfft2((a - a.mean((1, 2), keepdims=True)) * taper)
    spec /= np.maximum(np.abs(spec), 1e-6)
    ref = spec[:48].conj()
    return np.array([irfft2(row * ref).max((1, 2)) for row in spec])


def profile(frame):
    # Give the 1-D baseline the same orientation estimator as the reference.
    # Infer a profile solely from a single high-contrast frame of each view.
    blurred = cv2.GaussianBlur(frame, (5, 5), .85)
    detail = blurred - cv2.GaussianBlur(blurred, (25, 25), 4)
    angle = direction(np.stack([detail, detail], axis=-1))
    rect = cv2.warpAffine(frame, cv2.getRotationMatrix2D((159.5, 159.5), -angle, 1), (320, 320))
    values = np.median(rect[40:280, 70:250], axis=1)
    return unit(gaussian_filter1d(values, .75) - gaussian_filter1d(values, 5))


def profile_ccf(images):
    # Search magnification, both directions, contrast polarity and offset.
    matrix = np.stack([profile(im) for im in images])
    ref = rfft(matrix[:48], n=320).conj()
    ix = np.arange(240)
    grid = (ix - 119.5) * np.arange(.84, 1.19, .015)[:, None] + 119.5
    result = []
    for trace in matrix:
        hypotheses = [np.interp(grid, ix, a, left=0, right=0) for a in (trace, trace[::-1])]
        spec = rfft(unit(np.vstack(hypotheses)), n=320)
        corr = np.abs(irfft(spec[:, None] * ref[None], n=320))
        result.append(np.maximum(corr[..., :81].max((0, 2)), corr[..., -80:].max((0, 2))))
    return np.stack(result)


def controls(video):
    cv2.setNumThreads(1)
    cv2.setRNGSeed(813)
    means, spreads, strongest = [], [], []
    for stack in views(video):
        valid = stack[:, 60:260, 60:260]
        strongest.append(stack[valid.std(axis=(1, 2)).argmax()].astype(np.float32))
        means.append(valid.mean(axis=0, dtype=np.float32))
        spreads.append(stack.std(axis=0, dtype=np.float32))
    means = np.stack(means)
    spreads = np.stack(spreads)
    yield "mean_frame_zncc", cosine(means - means.mean((1, 2), keepdims=True))
    hist = np.stack([np.histogram(im, bins=64, range=(0, 256))[0] for im in means])
    yield "mean_histogram_hellinger", cosine(np.sqrt(hist))
    yield "temporal_std_fft2_phase", translation_peak(spreads[:, 60:260, 60:260])
    contrast = cv2.createCLAHE(clipLimit=3, tileGridSize=(8, 8))
    images = [contrast.apply(np.clip(x*2.2, 0, 255).astype(np.uint8)) for x in spreads]
    yield "sift_2nn", keypoints(images, cv2.SIFT_create(nfeatures=300), cv2.NORM_L2)
    yield "orb_2nn", keypoints(images, cv2.ORB_create(nfeatures=300), cv2.NORM_HAMMING)
    yield "single_frame_registered_profile_ccf", profile_ccf(strongest)
    yield from alternatives(video)
