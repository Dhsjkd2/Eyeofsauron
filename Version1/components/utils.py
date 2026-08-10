import cv2
import numpy as np

__all__ = ["get_mask", "scan_radial_mask", "filter_mask_by_area"]

def get_mask(hsv, lower, upper):
    lower = np.array(lower, dtype=np.uint8)
    upper = np.array(upper, dtype=np.uint8)
    if lower[1] > upper[1]: lower[1], upper[1] = upper[1], lower[1]
    if lower[2] > upper[2]: lower[2], upper[2] = upper[2], lower[2]

    if lower[0] > upper[0]:
        mask1 = cv2.inRange(hsv, lower, np.array([180, upper[1], upper[2]], dtype=np.uint8))
        mask2 = cv2.inRange(hsv, np.array([0, lower[1], lower[2]], dtype=np.uint8), upper)
        return cv2.bitwise_or(mask1, mask2)
    return cv2.inRange(hsv, lower, upper)

def filter_mask_by_area(mask, min_area):
    _, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    clean = np.zeros_like(mask)
    for i in range(1, stats.shape[0]):
        if stats[i, cv2.CC_STAT_AREA] >= min_area:
            clean[labels == i] = 255
    return clean


def scan_radial_mask(
    mask, center, max_radius, angle_bins, radius_bins,
    min_radius=0, require_consecutive=True,
    max_thickness_px=None,
    angle_tolerance_bins=1, radius_tolerance_px=None,
):
    polar = cv2.warpPolar(
        mask, (radius_bins, angle_bins), center, max_radius,
        cv2.WARP_POLAR_LINEAR | cv2.INTER_LINEAR,
    )
    polar = polar > 0

    min_col = int(min_radius / max_radius * radius_bins) if max_radius else 0
    sub = polar[:, min_col:]
    px_per_col = (max_radius - min_radius) / max(sub.shape[1], 1)

    if require_consecutive and sub.shape[1] > 1:
        hits = sub[:, :-1] & sub[:, 1:]
    else:
        hits = sub

    found = hits.any(axis=1)
    first_idx = np.argmax(hits, axis=1)
    radius_px = min_radius + first_idx * (max_radius - min_radius) / max(hits.shape[1], 1)

    if max_thickness_px is not None:
        max_thickness_cols = max(int(max_thickness_px / px_per_col), 1)
        for i in range(angle_bins):
            if not found[i]:
                continue
            col = int(first_idx[i])
            run = 0
            while col < sub.shape[1] and sub[i, col] and run <= max_thickness_cols:
                run += 1
                col += 1
            if run > max_thickness_cols:
                found[i] = False

    if radius_tolerance_px is not None and angle_tolerance_bins > 0:
        confirmed = np.zeros_like(found)
        for i in range(angle_bins):
            if not found[i]:
                continue
            for offset in range(1, angle_tolerance_bins + 1):
                for j in ((i - offset) % angle_bins, (i + offset) % angle_bins):
                    if found[j] and abs(radius_px[j] - radius_px[i]) <= radius_tolerance_px:
                        confirmed[i] = True
                        break
                if confirmed[i]:
                    break
        found = confirmed

    return found, radius_px