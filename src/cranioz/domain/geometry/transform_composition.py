"""Transform composition — rigid transformation arithmetic.

Pure-domain utility for composing rigid transforms (rotation + translation)
without VTK or NumPy dependencies. The Scene uses domain ``Transform``
values; composition is a math-only operation and belongs here.

See ``scene.md`` §11-12 for the transform composition contract.
"""

from __future__ import annotations

from cranioz.domain.scene.transform import Quaternion, Transform, Vector3


def _quat_mul(q1: Quaternion, q2: Quaternion) -> Quaternion:
    """Multiply two quaternions: result = q1 * q2.

    Hamilton product. The rotation of q1 is applied first, then q2.
    """
    w1, x1, y1, z1 = q1.w, q1.x, q1.y, q1.z
    w2, x2, y2, z2 = q2.w, q2.x, q2.y, q2.z
    return Quaternion(
        w=w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
        x=w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        y=w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        z=w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
    )


def _rotate_vector(q: Quaternion, v: Vector3) -> Vector3:
    """Rotate vector ``v`` by quaternion ``q``.

    Computes q * (0, v) * conjugate(q) using pure quaternion arithmetic.
    """
    w, x, y, z = q.w, q.x, q.y, q.z
    vx, vy, vz = v.x, v.y, v.z

    # q * v (v as pure quaternion)
    qv_w = -x * vx - y * vy - z * vz
    qv_x = w * vx + y * vz - z * vy
    qv_y = w * vy + z * vx - x * vz
    qv_z = w * vz + x * vy - y * vx

    # (q * v) * conjugate(q)
    cw, cx, cy, cz = w, -x, -y, -z
    _ = qv_w * cw - qv_x * cx - qv_y * cy - qv_z * cz  # w component (~0 for unit quat)
    out_x = qv_w * cx + qv_x * cw + qv_y * cz - qv_z * cy
    out_y = qv_w * cy - qv_x * cz + qv_y * cw + qv_z * cx
    out_z = qv_w * cz + qv_x * cy - qv_y * cx + qv_z * cw

    # out_w should be ~0 for a unit quaternion; we return the vector part
    return Vector3(x=out_x, y=out_y, z=out_z)


def compose_transforms(parent: Transform, child: Transform) -> Transform:
    """Compose two rigid transforms: result = parent ∘ child.

    The parent transform is applied first, then the child transform in the
    parent's local frame. This matches the Scene hierarchy contract:

        T_world_child = T_world_parent · T_parent_child

    Mathematically:

        rotation  = q_parent * q_child
        translation = t_parent + rotate(q_parent, t_child)

    Args:
        parent: The outer (world-to-parent) transform.
        child: The inner (parent-to-child) transform.

    Returns:
        The composed world transform.
    """
    rotation = _quat_mul(parent.rotation, child.rotation)
    rotated_translation = _rotate_vector(parent.rotation, child.translation)
    translation = Vector3(
        x=parent.translation.x + rotated_translation.x,
        y=parent.translation.y + rotated_translation.y,
        z=parent.translation.z + rotated_translation.z,
    )
    return Transform(translation=translation, rotation=rotation)


def compose_transform_chain(transforms: list[Transform]) -> Transform:
    """Compose a list of transforms from root to leaf.

    The first element is applied first (root), the last element last (leaf).
    Returns the identity transform when the list is empty.

    Example::

        chain = [T_scene_mandible, T_mandible_segment]
        result = compose_transform_chain(chain)  # T_scene_segment

    Args:
        transforms: Transforms in root-to-leaf order.

    Returns:
        The composed world transform, or identity if empty.
    """
    result = Transform.identity()
    for t in transforms:
        result = compose_transforms(result, t)
    return result
