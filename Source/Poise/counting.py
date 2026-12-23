"""Keep stationary parts of Poise's counting hand pixel-identical between poses."""

from PIL import Image, ImageChops


def stabilize_hands(frames: list[Image.Image]) -> list[Image.Image]:
    """Use the same antialiasing for shared contours, retaining each moving joint."""
    fist, one, two, three, four, palm = frames
    size = palm.width

    def copy(target, source, left, top, right, bottom):
        # Round shared boundaries once in the 32-point coordinate system.
        box = tuple(round(point * size / 32) for point in (left, top, right, bottom))
        target.paste(source.crop(box), box[:2])

    result = [fist]
    # The left side of the raised index meets the folded thumb in pose two.
    # The next joints cross the index, middle and ring finger at x=13,16,19.
    for count, (pose, joint) in enumerate(zip((one, two, three, four), (13, 16, 19, 32)), 1):
        frame = fist.copy()
        copy(frame, two, 9, 0, 13, 32)
        if count > 1:
            copy(frame, palm, 13, 0, joint, 32)
        if count < 4:
            copy(frame, pose, joint, 0, joint + 2, 32)

        # The wrist under the thumb stays closed until the last step.
        copy(frame, fist, 0, 17, 14, 32)
        copy(frame, palm, 9, 0, 13, 13)
        if count >= 2:
            copy(frame, palm, 16, 0, 18, 6)
        if count >= 3:
            copy(frame, palm, 19, 0, 21, 8)
        if count == 1:
            copy(frame, palm, 13, 11, 15, 14.5)
        elif count == 2:
            copy(frame, palm, 16, 11.5, 18, 14.5)
        # Four raised fingers have no moving joint. The authored pose still
        # constrains the composite, including its folded thumb and wrist.
        delta = ImageChops.difference(pose.convert("RGBa"), frame.convert("RGBa"))
        if max(hi for _, hi in delta.getextrema()) > 20:
            raise ValueError(f"Counting pose {count} at {size} px differs from its stabilized silhouette")
        result.append(frame)
    return [*result, palm]
